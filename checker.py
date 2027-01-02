
from ast_nodes import (
    Program,
    FnDecl,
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


class SemanticError(Exception):
    pass


class Checker:
    def __init__(self):
        self.scopes = [{}]
        self.loop_depth = 0

    def check(self, program):
        for function in program.functions:
            self.check_function(function)

    def check_function(self, function):
        self.scopes = [{}]
        self.loop_depth = 0

        for statement in function.body:
            self.check_statement(statement)

    # Scope helpers

    def declare_variable(self, name, var_type, mutable):
        scope = self.scopes[-1]

        if name in scope:
            raise SemanticError(
                f"Variable '{name}' is already declared"
            )

        scope[name] = {
            "type": var_type,
            "mutable": mutable,
        }

    def find_variable(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

        raise SemanticError(
            f"Undefined variable '{name}'"
        )

    # Statements

    def check_statement(self, statement):

        if isinstance(statement, VarDecl):
            value_type = self.check_expression(statement.value)

            if statement.var_type is not None:
                if statement.var_type.startswith("list["):
                    if not value_type.startswith("list["):
                        raise SemanticError(
                            f"Type mismatch for '{statement.name}': "
                            f"expected {statement.var_type}, got {value_type}"
                        )

                    if value_type == "list[unknown]":
                        value_type = statement.var_type

                if statement.var_type != value_type:
                    raise SemanticError(
                        f"Type mismatch for '{statement.name}': "
                        f"expected {statement.var_type}, "
                        f"got {value_type}"
                    )

                var_type = statement.var_type
            else:
                var_type = value_type

            self.declare_variable(
                statement.name,
                var_type,
                statement.mutable
            )

        elif isinstance(statement, Assign):
            variable = self.find_variable(statement.name)

            if not variable["mutable"]:
                raise SemanticError(
                    f"Cannot assign to immutable variable "
                    f"'{statement.name}'"
                )

            value_type = self.check_expression(statement.value)

            if value_type != variable["type"]:
                raise SemanticError(
                    f"Type mismatch assigning to '{statement.name}': "
                    f"expected {variable['type']}, got {value_type}"
                )

        elif isinstance(statement, IndexAssign):
            variable = self.find_variable(statement.name)

            if not variable["mutable"]:
                raise SemanticError(
                    f"Cannot modify immutable variable "
                    f"'{statement.name}'"
                )

            if not variable["type"].startswith("list["):
                raise SemanticError(
                    f"'{statement.name}' is not a list"
                )

            index_type = self.check_expression(statement.index)

            if index_type != "int":
                raise SemanticError("List index must be int")

            element_type = variable["type"][5:-1]
            value_type = self.check_expression(statement.value)

            if element_type != value_type:
                raise SemanticError(
                    f"List element type mismatch: expected "
                    f"{element_type}, got {value_type}"
                )

        elif isinstance(statement, IfStmt):
            condition_type = self.check_expression(
                statement.condition
            )

            if condition_type != "bool":
                raise SemanticError("If condition must be bool")

            self.check_block(statement.then_body)

            if statement.else_body is not None:
                self.check_block(statement.else_body)

        elif isinstance(statement, WhileStmt):
            condition_type = self.check_expression(
                statement.condition
            )

            if condition_type != "bool":
                raise SemanticError("While condition must be bool")

            self.loop_depth += 1

            try:
                self.check_block(statement.body)
            finally:
                self.loop_depth -= 1

        elif isinstance(statement, ForStmt):
            start_type = self.check_expression(statement.start)
            end_type = self.check_expression(statement.end)

            if start_type != "int" or end_type != "int":
                raise SemanticError(
                    "For loop range boundaries must be int"
                )

            self.scopes.append({})
            self.loop_depth += 1

            try:
                self.declare_variable(
                    statement.variable,
                    "int",
                    False
                )

                for body_statement in statement.body:
                    self.check_statement(body_statement)

            finally:
                self.loop_depth -= 1
                self.scopes.pop()

        elif isinstance(statement, BreakStmt):
            if self.loop_depth == 0:
                raise SemanticError("'break' outside a loop")

        elif isinstance(statement, ContinueStmt):
            if self.loop_depth == 0:
                raise SemanticError("'continue' outside a loop")

        elif isinstance(statement, CallExpr):
            self.check_call(statement)

        elif isinstance(statement, MethodCall):
            self.check_expression(statement)

        else:
            raise SemanticError(
                f"Unsupported statement: {type(statement).__name__}"
            )

    def check_block(self, statements):
        self.scopes.append({})

        try:
            for statement in statements:
                self.check_statement(statement)
        finally:
            self.scopes.pop()

    # Expressions

    def check_expression(self, expression):

        if isinstance(expression, Literal):
            return expression.literal_type

        if isinstance(expression, VarRef):
            variable = self.find_variable(expression.name)
            return variable["type"]

        if isinstance(expression, ListLiteral):
            if not expression.elements:
                return "list[unknown]"

            element_type = self.check_expression(
                expression.elements[0]
            )

            for element in expression.elements[1:]:
                current_type = self.check_expression(element)

                if current_type != element_type:
                    raise SemanticError(
                        "List elements must all have the same type"
                    )

            return f"list[{element_type}]"

        if isinstance(expression, IndexExpr):
            list_type = self.check_expression(expression.value)
            index_type = self.check_expression(expression.index)

            if not list_type.startswith("list["):
                raise SemanticError("Cannot index a non-list value")

            if index_type != "int":
                raise SemanticError("List index must be int")

            return list_type[5:-1]

        if isinstance(expression, MethodCall):
            list_type = self.check_expression(expression.value)

            if not list_type.startswith("list["):
                raise SemanticError("List method used on non-list value")

            if expression.method == "length":
                if expression.arguments:
                    raise SemanticError("length() expects no arguments")

                return "int"

            if expression.method == "append":
                if len(expression.arguments) != 1:
                    raise SemanticError("append() expects one argument")

                element_type = list_type[5:-1]
                argument_type = self.check_expression(
                    expression.arguments[0]
                )

                if element_type == "unknown":
                    raise SemanticError(
                        "Cannot append to an untyped empty list"
                    )

                if argument_type != element_type:
                    raise SemanticError(
                        f"append() expects {element_type}, "
                        f"got {argument_type}"
                    )

                return "none"

            raise SemanticError(
                f"Unknown list method '{expression.method}'"
            )

        if isinstance(expression, BinaryOp):
            left_type = self.check_expression(expression.left)
            right_type = self.check_expression(expression.right)

            operator = expression.operator

            if operator in ("+", "-", "*", "/"):
                if left_type != right_type:
                    raise SemanticError(
                        "Arithmetic operands must have the same type"
                    )

                if left_type not in ("int", "float"):
                    raise SemanticError(
                        "Arithmetic requires int or float operands"
                    )

                return left_type

            if operator in ("==", "!="):
                if left_type != right_type:
                    raise SemanticError(
                        "Comparison operands must have the same type"
                    )

                return "bool"

            if operator in ("<", "<=", ">", ">="):
                if left_type != right_type:
                    raise SemanticError(
                        "Comparison operands must have the same type"
                    )

                if left_type not in ("int", "float"):
                    raise SemanticError(
                        "Ordered comparison requires numeric operands"
                    )

                return "bool"

            raise SemanticError(
                f"Unknown operator '{operator}'"
            )

        if isinstance(expression, CallExpr):
            return self.check_call(expression)

        raise SemanticError(
            f"Unsupported expression: {type(expression).__name__}"
        )

    # Function calls

    def check_call(self, call):
        if call.name == "print":
            if len(call.arguments) != 1:
                raise SemanticError(
                    "print() expects exactly one argument"
                )

            self.check_expression(call.arguments[0])
            return "none"

        raise SemanticError(
            f"Unknown function '{call.name}'"
        )
