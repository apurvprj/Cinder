
from llvmlite import ir

from ast_nodes import (
    VarDecl,
    Assign,
    IfStmt,
    WhileStmt,
    BinaryOp,
    CallExpr,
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
        self.string_count = 0

        # C printf declaration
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

        function_type = ir.FunctionType(
            return_type,
            []
        )

        if function.name in self.module.globals:
            raise CodeGenError(
                f"Function '{function.name}' already exists"
            )

        self.function = ir.Function(
            self.module,
            function_type,
            name=function.name
        )

        self.variables = {}

        entry = self.function.append_basic_block("entry")
        self.builder = ir.IRBuilder(entry)

        for statement in function.body:
            self.generate_statement(statement)

        if not self.builder.block.is_terminated:
            if is_main:
                self.builder.ret(
                    ir.Constant(ir.IntType(32), 0)
                )
            else:
                self.builder.ret_void()


    # =========================
    # Statements
    # =========================

    def generate_statement(self, statement):

        if isinstance(statement, VarDecl):
            self.generate_variable(statement)

        elif isinstance(statement, Assign):
            self.generate_assignment(statement)

        elif isinstance(statement, CallExpr):
            self.generate_call(statement)

        elif isinstance(statement, IfStmt):
            self.generate_if(statement)

        elif isinstance(statement, WhileStmt):
            self.generate_while(statement)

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

    def generate_assignment(self, statement):
        if statement.name not in self.variables:
            raise CodeGenError(
                f"Unknown variable '{statement.name}'"
            )

        pointer = self.variables[statement.name]
        value = self.generate_expression(statement.value)

        if pointer.type != value.type.as_pointer():
            raise CodeGenError(
                f"Type mismatch for variable '{statement.name}'"
            )

        self.builder.store(value, pointer)

    # =========================
    # Expressions
    # =========================

    def generate_expression(self, expression):

        # Literals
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

        # Variable references
        if isinstance(expression, VarRef):
            if expression.name not in self.variables:
                raise CodeGenError(
                    f"Unknown variable '{expression.name}'"
                )

            pointer = self.variables[expression.name]

            return self.builder.load(
                pointer,
                name=expression.name
            )

        # Binary operations
        if isinstance(expression, BinaryOp):
            return self.generate_binary(expression)

        raise CodeGenError(
            f"Unsupported expression: {type(expression).__name__}"
        )

    # =========================
    # Binary Operations
    # =========================

    def generate_binary(self, expression):
        left = self.generate_expression(expression.left)
        right = self.generate_expression(expression.right)

        operator = expression.operator

        if left.type != right.type:
            raise CodeGenError(
                "Binary operands must have matching types"
            )

        # Arithmetic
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

        # Comparisons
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
        encoded = bytearray(value.encode("utf8"))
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
            value = self.generate_expression(argument)

            if value.type == self.int_type:
                format_string = "%lld\n"

            elif value.type == self.float_type:
                format_string = "%f\n"

            elif value.type == self.bool_type:
                format_string = "%d\n"
                value = self.builder.zext(
                    value,
                    self.int_type
                )

            else:
                raise CodeGenError(
                    "Unsupported print type"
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
                self.generate_statement(child)

            if not self.builder.block.is_terminated:
                self.builder.branch(merge_block)

            self.builder.position_at_end(else_block)

            for child in statement.else_body:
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

        # Condition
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

        # Body
        self.builder.position_at_end(body_block)

        for child in statement.body:
            self.generate_statement(child)

        if not self.builder.block.is_terminated:
            self.builder.branch(condition_block)

        self.builder.position_at_end(end_block)
