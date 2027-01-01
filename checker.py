
from ast_nodes import (
    Program,
    FnDecl,
    VarDecl,
    Assign,
    IfStmt,
    WhileStmt,
    BinaryOp,
    CallExpr,
    Literal,
    VarRef,
)


class SemanticError(Exception):
    pass


class Checker:
    def __init__(self):
        self.scopes = [{}]

    def check(self, program):
        for function in program.functions:
            self.check_function(function)

    def check_function(self, function):
        self.scopes = [{}]

        for statement in function.body:
            self.check_statement(statement)
