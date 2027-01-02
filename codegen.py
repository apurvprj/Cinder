

from llvmlite import ir

from ast_nodes import (
    VarDecl,
    Assign,
    IndexAssign,
    IfStmt,
    WhileStmt,
    ForStmt,
    BreakStmt,
    ContinueStmt,
    BinaryOp,
    CallExpr,
    ListLiteral,
    IndexExpr,
    MethodCall,
    Literal,
    VarRef,
)


class CodeGenError(Exception):
    pass


class CodeGen:
    def __init__(self):
        self.module = ir.Module(name="cinder_module")

        self.int_type = ir.IntType(64)
        self.float_type = ir.DoubleType()
        self.bool_type = ir.IntType(1)
        self.void_type = ir.VoidType()
        self.char_type = ir.IntType(8)
        self.pointer_type = ir.PointerType()

        self.builder = None
        self.function = None

        self.variables = {}
        self.variable_types = {}

        self.string_count = 0
        self.loop_blocks = []

        self.list_struct = ir.LiteralStructType([
            self.int_type,
            self.int_type,
            self.pointer_type,
        ])

        self.malloc = ir.Function(
            self.module,
            ir.FunctionType(
                self.pointer_type,
                [self.int_type]
            ),
            name="malloc"
        )

        self.realloc = ir.Function(
            self.module,
            ir.FunctionType(
                self.pointer_type,
                [self.pointer_type, self.int_type]
            ),
            name="realloc"
        )

        self.printf = ir.Function(
            self.module,
            ir.FunctionType(
                ir.IntType(32),
                [self.pointer_type],
                var_arg=True
            ),
            name="printf"
        )

    # =========================
    # Program
    # =========================

    def generate(self, program):
        for function in program.functions:
            self.generate_function(function)

        return str(self.module)

    # =========================
    # Functions
    # =========================

    def generate_function(self, function):
        is_main = function.name == "main"

        return_type = (
            ir.IntType(32) if is_main else self.void_type
        )

        if function.name in self.module.globals:
            raise CodeGenError(
                f"Function '{function.name}' already exists"
            )

        self.function = ir.Function(
            self.module,
            ir.FunctionType(return_type, []),
            name=function.name
        )

        self.variables = {}
        self.variable_types = {}
        self.loop_blocks = []

        entry = self.function.append_basic_block("entry")
        self.builder = ir.IRBuilder(entry)

        for statement in function.body:
            if self.builder.block.is_terminated:
                break

            self.generate_statement(statement)

        if not self.builder.block.is_terminated:
            if is_main:
                self.builder.ret(
                    ir.Constant(ir.IntType(32), 0)
                )
            else:
                self.builder.ret_void()

    # =========================
    # Typed loads
    # =========================

    def get_llvm_type(self, type_name):
        types = {
            "int": self.int_type,
            "float": self.float_type,
            "bool": self.bool_type,
            "str": self.pointer_type,
            "none": self.pointer_type,
        }

        if type_name.startswith("list["):
            return self.pointer_type

        if type_name not in types:
            raise CodeGenError(
                f"Unknown type: {type_name}"
            )

        return types[type_name]

    def load_value(self, pointer, value_type, name=""):
        return self.builder.load(
            pointer,
            typ=value_type,
            name=name
        )

    # =========================
    # Statements
    # =========================

    def generate_statement(self, statement):
        if isinstance(statement, VarDecl):
            self.generate_variable(statement)

        elif isinstance(statement, Assign):
            self.generate_assignment(statement)

        elif isinstance(statement, IndexAssign):
            self.generate_index_assignment(statement)

        elif isinstance(statement, CallExpr):
            self.generate_call(statement)

        elif isinstance(statement, MethodCall):
            self.generate_expression(statement)

        elif isinstance(statement, IfStmt):
            self.generate_if(statement)

        elif isinstance(statement, WhileStmt):
            self.generate_while(statement)

        elif isinstance(statement, ForStmt):
            self.generate_for(statement)

        elif isinstance(statement, BreakStmt):
            if not self.loop_blocks:
                raise CodeGenError("'break' outside a loop")

            self.builder.branch(self.loop_blocks[-1][1])

        elif isinstance(statement, ContinueStmt):
            if not self.loop_blocks:
                raise CodeGenError("'continue' outside a loop")

            self.builder.branch(self.loop_blocks[-1][0])

        else:
            raise CodeGenError(
                f"Unsupported statement: {type(statement).__name__}"
            )

    # =========================
    # Variables
    # =========================

    def generate_variable(self, statement):
        if statement.name in self.variables:
            raise CodeGenError(
                f"Variable '{statement.name}' already exists"
            )

        value = self.generate_expression(statement.value)

        pointer = self.builder.alloca(
            value.type,
            name=statement.name
        )

        self.builder.store(value, pointer)

        self.variables[statement.name] = pointer

        self.variable_types[statement.name] = (
            statement.var_type
            or self.get_expression_type(statement.value)
        )

    def generate_assignment(self, statement):
        if statement.name not in self.variables:
            raise CodeGenError(
                f"Unknown variable '{statement.name}'"
            )

        pointer = self.variables[statement.name]
        value = self.generate_expression(statement.value)

        expected_type = self.get_llvm_type(
            self.variable_types[statement.name]
        )

        if expected_type != value.type:
            raise CodeGenError(
                f"Type mismatch for variable '{statement.name}'"
            )

        self.builder.store(value, pointer)

    # =========================
    # List helpers
    # =========================

    def get_element_type(self, list_type):
        if not list_type.startswith("list["):
            raise CodeGenError("Expected a list type")

        element_name = list_type[5:-1]

        types = {
            "int": self.int_type,
            "float": self.float_type,
            "bool": self.bool_type,
            "str": self.pointer_type,
            "unknown": self.int_type,
        }

        if element_name not in types:
            raise CodeGenError(
                f"Unsupported list element type: {element_name}"
            )

        return types[element_name]

    def get_element_size(self, element_type):
        if element_type == self.bool_type:
            return 1

        return 8

    def get_list_field(self, list_pointer, index):
        return self.builder.gep(
            list_pointer,
            [
                ir.Constant(ir.IntType(32), 0),
                ir.Constant(ir.IntType(32), index),
            ],
            source_etype=self.list_struct
        )

    def get_list_data(self, list_pointer):
        field = self.get_list_field(list_pointer, 2)
        return self.load_value(field, self.pointer_type)

    def get_list_length(self, list_pointer):
        field = self.get_list_field(list_pointer, 0)
        return self.load_value(field, self.int_type)

    def create_list(self, elements, element_type):
        element_size = self.get_element_size(element_type)
        capacity = max(4, len(elements))

        list_pointer = self.builder.call(
            self.malloc,
            [ir.Constant(self.int_type, 24)]
        )

        data_pointer = self.builder.call(
            self.malloc,
            [
                ir.Constant(
                    self.int_type,
                    capacity * element_size
                )
            ]
        )

        length_field = self.get_list_field(list_pointer, 0)
        capacity_field = self.get_list_field(list_pointer, 1)
        data_field = self.get_list_field(list_pointer, 2)

        self.builder.store(
            ir.Constant(self.int_type, len(elements)),
            length_field
        )

        self.builder.store(
            ir.Constant(self.int_type, capacity),
            capacity_field
        )

        self.builder.store(data_pointer, data_field)

        for index, element in enumerate(elements):
            value = self.generate_expression(element)

            item_pointer = self.builder.gep(
                data_pointer,
                [ir.Constant(self.int_type, index)],
                source_etype=element_type
            )

            self.builder.store(value, item_pointer)

        return list_pointer

    def generate_index(self, expression):
        list_type = self.get_expression_type(expression.value)
        element_type = self.get_element_type(list_type)

        list_pointer = self.generate_expression(expression.value)
        index = self.generate_expression(expression.index)

        data_pointer = self.get_list_data(list_pointer)

        item_pointer = self.builder.gep(
            data_pointer,
            [index],
            source_etype=element_type
        )

        return self.load_value(item_pointer, element_type)

    def generate_index_assignment(self, statement):
        list_type = self.variable_types[statement.name]
        element_type = self.get_element_type(list_type)

        list_pointer = self.load_value(
            self.variables[statement.name],
            self.pointer_type
        )

        index = self.generate_expression(statement.index)
        value = self.generate_expression(statement.value)

        data_pointer = self.get_list_data(list_pointer)

        item_pointer = self.builder.gep(
            data_pointer,
            [index],
            source_etype=element_type
        )

        self.builder.store(value, item_pointer)

    def generate_append(self, expression):
        list_type = self.get_expression_type(expression.value)
        element_type = self.get_element_type(list_type)

        list_pointer = self.generate_expression(expression.value)
        value = self.generate_expression(expression.arguments[0])

        length_field = self.get_list_field(list_pointer, 0)
        capacity_field = self.get_list_field(list_pointer, 1)
        data_field = self.get_list_field(list_pointer, 2)

        length = self.load_value(length_field, self.int_type)
        capacity = self.load_value(capacity_field, self.int_type)

        full = self.builder.icmp_signed(
            ">=",
            length,
            capacity
        )

        grow_block = self.function.append_basic_block("list.grow")
        done_block = self.function.append_basic_block("list.append")

        self.builder.cbranch(full, grow_block, done_block)

        self.builder.position_at_end(grow_block)

        new_capacity = self.builder.mul(
            capacity,
            ir.Constant(self.int_type, 2)
        )

        old_data = self.load_value(
            data_field,
            self.pointer_type
        )

        new_data = self.builder.call(
            self.realloc,
            [
                old_data,
                self.builder.mul(
                    new_capacity,
                    ir.Constant(
                        self.int_type,
                        self.get_element_size(element_type)
                    )
                )
            ]
        )

        self.builder.store(new_data, data_field)
        self.builder.store(new_capacity, capacity_field)

        self.builder.branch(done_block)

        self.builder.position_at_end(done_block)

        data_pointer = self.load_value(
            data_field,
            self.pointer_type
        )

        item_pointer = self.builder.gep(
            data_pointer,
            [length],
            source_etype=element_type
        )

        self.builder.store(value, item_pointer)

        new_length = self.builder.add(
            length,
            ir.Constant(self.int_type, 1)
        )

        self.builder.store(new_length, length_field)

        return ir.Constant(self.int_type, 0)

    # =========================
    # Expression types
    # =========================

    def get_expression_type(self, expression):
        if isinstance(expression, Literal):
            return expression.literal_type

        if isinstance(expression, VarRef):
            if expression.name not in self.variable_types:
                raise CodeGenError(
                    f"Unknown variable '{expression.name}'"
                )

            return self.variable_types[expression.name]

        if isinstance(expression, ListLiteral):
            if not expression.elements:
                return "list[unknown]"

            element_type = self.get_expression_type(
                expression.elements[0]
            )

            return f"list[{element_type}]"

        if isinstance(expression, IndexExpr):
            list_type = self.get_expression_type(expression.value)

            if not list_type.startswith("list["):
                raise CodeGenError("Cannot index a non-list value")

            return list_type[5:-1]

        if isinstance(expression, MethodCall):
            if expression.method == "length":
                return "int"

            if expression.method == "append":
                return "none"

        if isinstance(expression, BinaryOp):
            if expression.operator in (
                "==", "!=", "<", "<=", ">", ">="
            ):
                return "bool"

            return self.get_expression_type(expression.left)

        if isinstance(expression, CallExpr):
            if expression.name == "print":
                return "none"

        raise CodeGenError(
            "Unable to determine expression type"
        )

    # =========================
    # Expressions
    # =========================

    def generate_expression(self, expression):

        if isinstance(expression, Literal):

            if expression.literal_type == "int":
                return ir.Constant(
                    self.int_type,
                    expression.value
                )

            if expression.literal_type == "float":
                return ir.Constant(
                    self.float_type,
                    expression.value
                )

            if expression.literal_type == "bool":
                return ir.Constant(
                    self.bool_type,
                    int(expression.value)
                )

            if expression.literal_type == "str":
                return self.create_string(expression.value)

            if expression.literal_type == "none":
                return ir.Constant(
                    self.pointer_type,
                    None
                )

        if isinstance(expression, VarRef):
            if expression.name not in self.variables:
                raise CodeGenError(
                    f"Unknown variable '{expression.name}'"
                )

            value_type = self.get_llvm_type(
                self.variable_types[expression.name]
            )

            return self.load_value(
                self.variables[expression.name],
                value_type,
                name=expression.name
            )

        if isinstance(expression, BinaryOp):
            return self.generate_binary(expression)

        if isinstance(expression, ListLiteral):
            if expression.elements:
                element_type = self.get_element_type(
                    self.get_expression_type(expression)
                )
            else:
                element_type = self.int_type

            return self.create_list(
                expression.elements,
                element_type
            )

        if isinstance(expression, IndexExpr):
            return self.generate_index(expression)

        if isinstance(expression, MethodCall):
            if expression.method == "length":
                list_pointer = self.generate_expression(
                    expression.value
                )

                return self.get_list_length(list_pointer)

            if expression.method == "append":
                return self.generate_append(expression)

            raise CodeGenError(
                f"Unknown list method '{expression.method}'"
            )

        if isinstance(expression, CallExpr):
            self.generate_call(expression)
            return ir.Constant(self.int_type, 0)

        raise CodeGenError(
            f"Unsupported expression: {type(expression).__name__}"
        )

    # =========================
    # Binary operations
    # =========================

    def generate_binary(self, expression):
        left = self.generate_expression(expression.left)
        right = self.generate_expression(expression.right)

        operator = expression.operator

        if left.type != right.type:
            raise CodeGenError(
                "Binary operands must have matching types"
            )

        if operator == "+":
            if left.type == self.float_type:
                return self.builder.fadd(left, right)

            return self.builder.add(left, right)

        if operator == "-":
            if left.type == self.float_type:
                return self.builder.fsub(left, right)

            return self.builder.sub(left, right)

        if operator == "*":
            if left.type == self.float_type:
                return self.builder.fmul(left, right)

            return self.builder.mul(left, right)

        if operator == "/":
            if left.type == self.float_type:
                return self.builder.fdiv(left, right)

            return self.builder.sdiv(left, right)

        if operator in ("==", "!=", "<", "<=", ">", ">="):

            if left.type == self.float_type:
                return self.builder.fcmp_ordered(
                    operator,
                    left,
                    right
                )

            if left.type == self.bool_type:
                if operator not in ("==", "!="):
                    raise CodeGenError(
                        "Boolean values only support == and !="
                    )

            if left.type == self.pointer_type:
                if operator not in ("==", "!="):
                    raise CodeGenError(
                        "Pointer values only support == and !="
                    )

                return self.builder.icmp_unsigned(
                    operator,
                    left,
                    right
                )

            return self.builder.icmp_signed(
                operator,
                left,
                right
            )

        raise CodeGenError(
            f"Unknown operator '{operator}'"
        )

    # =========================
    # Strings
    # =========================

    def create_string(self, value):
        encoded = bytearray(value.encode("utf-8"))
        encoded.append(0)

        name = f".str.{self.string_count}"
        self.string_count += 1

        global_string = ir.GlobalVariable(
            self.module,
            ir.ArrayType(self.char_type, len(encoded)),
            name=name
        )

        global_string.global_constant = True
        global_string.linkage = "private"
        global_string.unnamed_addr = True

        global_string.initializer = ir.Constant(
            global_string.type.pointee,
            encoded
        )

        zero = ir.Constant(self.int_type, 0)

        return self.builder.gep(
            global_string,
            [zero, zero],
            inbounds=True
        )

    # =========================
    # Print
    # =========================

    def generate_call(self, expression):
        if expression.name != "print":
            raise CodeGenError(
                f"Unknown function '{expression.name}'"
            )

        for argument in expression.arguments:
            argument_type = self.get_expression_type(argument)

            if argument_type == "none":
                pointer = self.create_string("None\n")

                self.builder.call(
                    self.printf,
                    [pointer]
                )

                continue

            value = self.generate_expression(argument)

            if argument_type == "int":
                format_string = "%lld\n"

            elif argument_type == "float":
                format_string = "%f\n"

            elif argument_type == "bool":
                format_string = "%d\n"

                value = self.builder.zext(
                    value,
                    ir.IntType(32)
                )

            elif argument_type == "str":
                format_string = "%s\n"

            else:
                raise CodeGenError(
                    f"Unsupported print type: {argument_type}"
                )

            pointer = self.create_string(format_string)

            self.builder.call(
                self.printf,
                [pointer, value]
            )

    # =========================
    # If / Else
    # =========================

    def generate_if(self, statement):
        condition = self.generate_expression(
            statement.condition
        )

        if condition.type != self.bool_type:
            raise CodeGenError(
                "If condition must be boolean"
            )

        then_block = self.function.append_basic_block("if.then")
        merge_block = self.function.append_basic_block("if.end")

        if statement.else_body is not None:
            else_block = self.function.append_basic_block("if.else")

            self.builder.cbranch(
                condition,
                then_block,
                else_block
            )

            self.builder.position_at_end(then_block)

            for child in statement.then_body:
                if self.builder.block.is_terminated:
                    break

                self.generate_statement(child)

            if not self.builder.block.is_terminated:
                self.builder.branch(merge_block)

            self.builder.position_at_end(else_block)

            for child in statement.else_body:
                if self.builder.block.is_terminated:
                    break

                self.generate_statement(child)

            if not self.builder.block.is_terminated:
                self.builder.branch(merge_block)

        else:
            self.builder.cbranch(
                condition,
                then_block,
                merge_block
            )

            self.builder.position_at_end(then_block)

            for child in statement.then_body:
                if self.builder.block.is_terminated:
                    break

                self.generate_statement(child)

            if not self.builder.block.is_terminated:
                self.builder.branch(merge_block)

        self.builder.position_at_end(merge_block)

    # =========================
    # While
    # =========================

    def generate_while(self, statement):
        condition_block = self.function.append_basic_block(
            "while.condition"
        )

        body_block = self.function.append_basic_block(
            "while.body"
        )

        end_block = self.function.append_basic_block(
            "while.end"
        )

        self.builder.branch(condition_block)
        self.builder.position_at_end(condition_block)

        condition = self.generate_expression(
            statement.condition
        )

        if condition.type != self.bool_type:
            raise CodeGenError(
                "While condition must be boolean"
            )

        self.builder.cbranch(
            condition,
            body_block,
            end_block
        )

        self.builder.position_at_end(body_block)

        self.loop_blocks.append(
            (condition_block, end_block)
        )

        try:
            for child in statement.body:
                if self.builder.block.is_terminated:
                    break

                self.generate_statement(child)

        finally:
            self.loop_blocks.pop()

        if not self.builder.block.is_terminated:
            self.builder.branch(condition_block)

        self.builder.position_at_end(end_block)

    # =========================
    # For
    # =========================

    def generate_for(self, statement):
        start_value = self.generate_expression(statement.start)
        end_value = self.generate_expression(statement.end)

        previous_variables = self.variables.copy()
        previous_types = self.variable_types.copy()

        loop_variable = self.builder.alloca(
            self.int_type,
            name=statement.variable
        )

        self.builder.store(start_value, loop_variable)

        self.variables[statement.variable] = loop_variable
        self.variable_types[statement.variable] = "int"

        condition_block = self.function.append_basic_block(
            "for.condition"
        )

        body_block = self.function.append_basic_block(
            "for.body"
        )

        increment_block = self.function.append_basic_block(
            "for.increment"
        )

        end_block = self.function.append_basic_block(
            "for.end"
        )

        self.builder.branch(condition_block)
        self.builder.position_at_end(condition_block)

        current_value = self.load_value(
            loop_variable,
            self.int_type
        )

        condition = self.builder.icmp_signed(
            "<",
            current_value,
            end_value
        )

        self.builder.cbranch(
            condition,
            body_block,
            end_block
        )

        self.builder.position_at_end(body_block)

        self.loop_blocks.append(
            (increment_block, end_block)
        )

        try:
            for child in statement.body:
                if self.builder.block.is_terminated:
                    break

                self.generate_statement(child)

        finally:
            self.loop_blocks.pop()

        if not self.builder.block.is_terminated:
            self.builder.branch(increment_block)

        self.builder.position_at_end(increment_block)

        current_value = self.load_value(
            loop_variable,
            self.int_type
        )

        next_value = self.builder.add(
            current_value,
            ir.Constant(self.int_type, 1)
        )

        self.builder.store(next_value, loop_variable)
        self.builder.branch(condition_block)

        self.builder.position_at_end(end_block)

        self.variables = previous_variables
        self.variable_types = previous_types