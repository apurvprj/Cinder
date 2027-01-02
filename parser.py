
import sys
from pathlib import Path

from tokens import TokenType
from lexer import Lexer, LexerError
from checker import Checker, SemanticError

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


class ParserError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.position = 0

    def current(self):
        return self.tokens[self.position]

    def peek(self):
        if self.position + 1 < len(self.tokens):
            return self.tokens[self.position + 1]

        return self.tokens[-1]

    def advance(self):
        token = self.current()

        if token.type != TokenType.EOF:
            self.position += 1

        return token

    def match(self, *types):
        if self.current().type in types:
            return self.advance()

        return None

    def error(self, message, token=None):
        if token is None:
            token = self.current()

        raise ParserError(
            f"{message} at line {token.line}, "
            f"column {token.column}"
        )

    def expect(self, token_type, message):
        token = self.current()

        if token.type != token_type:
            self.error(message, token)

        return self.advance()

    def skip_newlines(self):
        while self.match(TokenType.NEWLINE):
            pass

    # Program

    def parse(self):
        functions = []

        self.skip_newlines()

        while self.current().type != TokenType.EOF:
            functions.append(self.parse_function())
            self.skip_newlines()

        return Program(functions=functions)

    # Functions

    def parse_function(self):
        self.expect(TokenType.FN, "Expected 'fn'")

        name = self.expect(
            TokenType.IDENT,
            "Expected function name"
        ).value

        self.expect(TokenType.LPAREN, "Expected '('")
        self.expect(TokenType.RPAREN, "Expected ')'")

        self.skip_newlines()
        self.expect(TokenType.LBRACE, "Expected '{'")

        body = self.parse_block()

        return FnDecl(name=name, body=body)

    # Blocks

    def parse_block(self):
        statements = []

        self.skip_newlines()

        while self.current().type not in (
            TokenType.RBRACE,
            TokenType.EOF
        ):
            statements.append(self.parse_statement())

            if self.current().type not in (
                TokenType.NEWLINE,
                TokenType.RBRACE,
                TokenType.EOF
            ):
                self.error("Expected a new line")

            self.skip_newlines()

        self.expect(TokenType.RBRACE, "Expected '}'")

        return statements

    # Statements

    def parse_statement(self):
        token = self.current()

        if token.type in (TokenType.LET, TokenType.IM):
            return self.parse_variable()

        if token.type == TokenType.IF:
            return self.parse_if()

        if token.type == TokenType.WHILE:
            return self.parse_while()

        if token.type == TokenType.FOR:
            return self.parse_for()

        if token.type == TokenType.BREAK:
            self.advance()
            return BreakStmt()

        if token.type == TokenType.CONTINUE:
            self.advance()
            return ContinueStmt()

        if token.type == TokenType.IDENT:
            if self.peek().type == TokenType.EQ:
                return self.parse_assignment()

            if self.peek().type == TokenType.LBRACKET:
                return self.parse_index_assignment()

            if self.peek().type == TokenType.LPAREN:
                return self.parse_call()

            if self.peek().type == TokenType.DOT:
                self.advance()
                value = VarRef(token.value)
                return self.parse_method_call(value)

        self.error(f"Unexpected token '{token.value}'", token)

    # Types

    def parse_type(self):
        types = {
            TokenType.INT_TYPE: "int",
            TokenType.FLOAT_TYPE: "float",
            TokenType.BOOL_TYPE: "bool",
            TokenType.STR_TYPE: "str",
            TokenType.NONE_TYPE: "none",
        }

        token = self.current()

        if token.type in types:
            return types[self.advance().type]

        if self.match(TokenType.LIST_TYPE):
            self.expect(TokenType.LBRACKET, "Expected '[' after list")

            element_type = self.parse_type()

            self.expect(TokenType.RBRACKET, "Expected ']' after list type")

            return f"list[{element_type}]"

        self.error("Expected a valid type", token)

    # Variables

    def parse_variable(self):
        declaration = self.advance()
        mutable = declaration.type == TokenType.LET

        name = self.expect(
            TokenType.IDENT,
            "Expected variable name"
        ).value

        var_type = None

        if self.match(TokenType.COLON):
            var_type = self.parse_type()

        self.expect(TokenType.EQ, "Expected '='")
        value = self.parse_expression()

        return VarDecl(
            name=name,
            value=value,
            var_type=var_type,
            mutable=mutable
        )

    # Assignment

    def parse_assignment(self):
        name = self.advance().value
        self.expect(TokenType.EQ, "Expected '='")
        value = self.parse_expression()

        return Assign(name=name, value=value)

    def parse_index_assignment(self):
        name = self.advance().value

        self.expect(TokenType.LBRACKET, "Expected '['")
        index = self.parse_expression()
        self.expect(TokenType.RBRACKET, "Expected ']'")

        self.expect(TokenType.EQ, "Expected '='")
        value = self.parse_expression()

        return IndexAssign(
            name=name,
            index=index,
            value=value
        )

    # Function calls

    def parse_call(self):
        name = self.advance().value
        self.expect(TokenType.LPAREN, "Expected '('")

        arguments = []

        if self.current().type != TokenType.RPAREN:
            arguments.append(self.parse_expression())

            while self.match(TokenType.COMMA):
                arguments.append(self.parse_expression())

        self.expect(TokenType.RPAREN, "Expected ')'")

        return CallExpr(name=name, arguments=arguments)

    def parse_method_call(self, value):
        self.expect(TokenType.DOT, "Expected '.'")

        method = self.expect(
            TokenType.IDENT,
            "Expected method name"
        ).value

        self.expect(TokenType.LPAREN, "Expected '('")

        arguments = []

        if self.current().type != TokenType.RPAREN:
            arguments.append(self.parse_expression())

            while self.match(TokenType.COMMA):
                arguments.append(self.parse_expression())

        self.expect(TokenType.RPAREN, "Expected ')'")

        return MethodCall(
            value=value,
            method=method,
            arguments=arguments
        )

    # If / elif / else

    def parse_if(self):
        self.expect(TokenType.IF, "Expected 'if'")
        return self.parse_conditional()

    def parse_conditional(self):
        condition = self.parse_expression()

        self.skip_newlines()
        self.expect(TokenType.LBRACE, "Expected '{'")
        then_body = self.parse_block()

        position = self.position
        self.skip_newlines()

        else_body = None

        if self.match(TokenType.ELIF):
            else_body = [self.parse_conditional()]

        elif self.match(TokenType.ELSE):
            self.skip_newlines()
            self.expect(TokenType.LBRACE, "Expected '{'")
            else_body = self.parse_block()

        else:
            self.position = position

        return IfStmt(
            condition=condition,
            then_body=then_body,
            else_body=else_body
        )

    # While

    def parse_while(self):
        self.expect(TokenType.WHILE, "Expected 'while'")

        condition = self.parse_expression()

        self.skip_newlines()
        self.expect(TokenType.LBRACE, "Expected '{'")
        body = self.parse_block()

        return WhileStmt(condition=condition, body=body)

    # For

    def parse_for(self):
        self.expect(TokenType.FOR, "Expected 'for'")

        variable = self.expect(
            TokenType.IDENT,
            "Expected loop variable"
        ).value

        self.expect(TokenType.IN, "Expected 'in'")

        start = self.parse_expression()

        self.expect(
            TokenType.RANGE,
            "Expected '..' in for loop range"
        )

        end = self.parse_expression()

        self.skip_newlines()
        self.expect(TokenType.LBRACE, "Expected '{'")
        body = self.parse_block()

        return ForStmt(
            variable=variable,
            start=start,
            end=end,
            body=body
        )

    # Expressions

    def parse_expression(self):
        left = self.parse_additive()

        comparison_ops = (
            TokenType.EQEQ,
            TokenType.NE,
            TokenType.LT,
            TokenType.LTE,
            TokenType.GT,
            TokenType.GTE,
        )

        if self.current().type in comparison_ops:
            operator = self.advance().value
            right = self.parse_additive()

            left = BinaryOp(
                left=left,
                operator=operator,
                right=right
            )

            if self.current().type in comparison_ops:
                self.error("Chained comparisons are not supported")

        return left

    def parse_additive(self):
        left = self.parse_term()

        while self.current().type in (
            TokenType.PLUS,
            TokenType.MINUS
        ):
            operator = self.advance().value
            right = self.parse_term()

            left = BinaryOp(
                left=left,
                operator=operator,
                right=right
            )

        return left

    def parse_term(self):
        left = self.parse_factor()

        while self.current().type in (
            TokenType.STAR,
            TokenType.SLASH
        ):
            operator = self.advance().value
            right = self.parse_factor()

            left = BinaryOp(
                left=left,
                operator=operator,
                right=right
            )

        return left

    def parse_factor(self):
        token = self.current()

        if self.match(TokenType.MINUS):
            right = self.parse_factor()

            return BinaryOp(
                left=Literal(0, "int"),
                operator="-",
                right=right
            )

        if token.type == TokenType.NUMBER:
            self.advance()

            if "." in token.value:
                value = Literal(float(token.value), "float")
            else:
                value = Literal(int(token.value), "int")

            return self.parse_postfix(value)

        if token.type == TokenType.STRING:
            self.advance()
            return self.parse_postfix(Literal(token.value, "str"))

        if token.type == TokenType.NONE:
            self.advance()
            return Literal(None, "none")

        if token.type == TokenType.TRUE:
            self.advance()
            return Literal(True, "bool")

        if token.type == TokenType.FALSE:
            self.advance()
            return Literal(False, "bool")

        if token.type == TokenType.LBRACKET:
            self.advance()

            elements = []

            if self.current().type != TokenType.RBRACKET:
                elements.append(self.parse_expression())

                while self.match(TokenType.COMMA):
                    if self.current().type == TokenType.RBRACKET:
                        break
                    elements.append(self.parse_expression())

            self.expect(TokenType.RBRACKET, "Expected ']'")

            return self.parse_postfix(ListLiteral(elements))

        if token.type == TokenType.IDENT:
            if self.peek().type == TokenType.LPAREN:
                value = self.parse_call()
            else:
                self.advance()
                value = VarRef(name=token.value)

            return self.parse_postfix(value)

        if self.match(TokenType.LPAREN):
            expression = self.parse_expression()
            self.expect(TokenType.RPAREN, "Expected ')'")
            return self.parse_postfix(expression)

        self.error("Expected an expression", token)

    def parse_postfix(self, value):
        while True:
            if self.match(TokenType.LBRACKET):
                index = self.parse_expression()
                self.expect(TokenType.RBRACKET, "Expected ']'")

                value = IndexExpr(
                    value=value,
                    index=index
                )

            elif self.current().type == TokenType.DOT:
                value = self.parse_method_call(value)

            else:
                break

        return value


def main():
    if len(sys.argv) != 2:
        print("Usage: python parser.py <file.cin>")
        sys.exit(1)

    file_path = Path(sys.argv[1])

    if not file_path.is_file():
        print(f"File not found: {file_path}")
        sys.exit(1)

    try:
        source = file_path.read_text(encoding="utf-8")

        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse()

        checker = Checker()
        checker.check(program)

        print("Cinder: Semantic checks passed!")
        print(program)

    except (LexerError, ParserError, SemanticError) as error:
        print(f"Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
