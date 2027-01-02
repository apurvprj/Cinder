
import sys
from pathlib import Path

from tokens import Token, TokenType


KEYWORDS = {
    "fn": TokenType.FN,
    "let": TokenType.LET,
    "im": TokenType.IM,

    "int": TokenType.INT_TYPE,
    "float": TokenType.FLOAT_TYPE,
    "bool": TokenType.BOOL_TYPE,
    "str": TokenType.STR_TYPE,
    "none": TokenType.NONE_TYPE,
    "list": TokenType.LIST_TYPE,

    "if": TokenType.IF,
    "elif": TokenType.ELIF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,

    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "None": TokenType.NONE,
}


class LexerError(Exception):
    pass


class Lexer:
    def __init__(self, source):
        self.source = source
        self.tokens = []
        self.position = 0
        self.line = 1
        self.column = 1

    def current(self):
        if self.position >= len(self.source):
            return None
        return self.source[self.position]

    def peek(self):
        if self.position + 1 >= len(self.source):
            return None
        return self.source[self.position + 1]

    def advance(self):
        char = self.current()

        if char is None:
            return None

        self.position += 1

        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return char

    def add_token(self, token_type, value, line, column):
        self.tokens.append(Token(token_type, value, line, column))

    def skip_comment(self):
        while self.current() is not None:
            if self.current() == "\n":
                break
            self.advance()

    def read_number(self):
        start = self.position
        line = self.line
        column = self.column
        has_dot = False

        while self.current() is not None:
            char = self.current()

            if char.isdigit():
                self.advance()

            elif char == "." and not has_dot:
                if self.peek() is not None and self.peek().isdigit():
                    has_dot = True
                    self.advance()
                else:
                    break

            else:
                break

        self.add_token(
            TokenType.NUMBER,
            self.source[start:self.position],
            line,
            column
        )

    def read_identifier(self):
        start = self.position
        line = self.line
        column = self.column

        while self.current() is not None:
            char = self.current()

            if char.isalnum() or char == "_":
                self.advance()
            else:
                break

        value = self.source[start:self.position]

        self.add_token(
            KEYWORDS.get(value, TokenType.IDENT),
            value,
            line,
            column
        )

    def read_string(self):
        line = self.line
        column = self.column

        self.advance()
        start = self.position

        while self.current() is not None:
            if self.current() == '"':
                value = self.source[start:self.position]
                self.advance()

                self.add_token(
                    TokenType.STRING,
                    value,
                    line,
                    column
                )
                return

            if self.current() == "\n":
                raise LexerError(
                    f"Unterminated string at line {line}, "
                    f"column {column}"
                )

            self.advance()

        raise LexerError(
            f"Unterminated string at line {line}, column {column}"
        )

    def tokenize(self):
        symbols = {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            "/": TokenType.SLASH,
            "=": TokenType.EQ,
            ":": TokenType.COLON,
            ";": TokenType.SEMI,
            ",": TokenType.COMMA,
            ".": TokenType.DOT,
            "(": TokenType.LPAREN,
            ")": TokenType.RPAREN,
            "{": TokenType.LBRACE,
            "}": TokenType.RBRACE,
            "[": TokenType.LBRACKET,
            "]": TokenType.RBRACKET,
        }

        two_char_symbols = {
            "..": TokenType.RANGE,
            "==": TokenType.EQEQ,
            "!=": TokenType.NE,
            "<=": TokenType.LTE,
            ">=": TokenType.GTE,
        }

        while self.current() is not None:
            char = self.current()
            line = self.line
            column = self.column

            if char in " \t\r":
                self.advance()
                continue

            if char == "\n":
                self.advance()
                self.add_token(
                    TokenType.NEWLINE,
                    "\\n",
                    line,
                    column
                )
                continue

            if char == "/" and self.peek() == "/":
                self.skip_comment()
                continue

            if char == '"':
                self.read_string()
                continue

            two_char = char + (self.peek() or "")

            if two_char in two_char_symbols:
                self.advance()
                self.advance()

                self.add_token(
                    two_char_symbols[two_char],
                    two_char,
                    line,
                    column
                )
                continue

            if char.isdigit():
                self.read_number()
                continue

            if char.isalpha() or char == "_":
                self.read_identifier()
                continue

            if char == "<":
                self.advance()
                self.add_token(TokenType.LT, char, line, column)
                continue

            if char == ">":
                self.advance()
                self.add_token(TokenType.GT, char, line, column)
                continue

            if char in symbols:
                self.advance()

                self.add_token(
                    symbols[char],
                    char,
                    line,
                    column
                )
                continue

            raise LexerError(
                f"Unexpected character '{char}' "
                f"at line {line}, column {column}"
            )

        self.add_token(
            TokenType.EOF,
            "",
            self.line,
            self.column
        )

        return self.tokens


def main():
    if len(sys.argv) != 2:
        print("Usage: python lexer.py <file.cin>")
        sys.exit(1)

    file_path = Path(sys.argv[1])

    if not file_path.is_file():
        print(f"Error: File '{file_path}' not found.")
        sys.exit(1)

    try:
        source = file_path.read_text(encoding="utf-8")
        tokens = Lexer(source).tokenize()

        for token in tokens:
            print(token)

    except LexerError as error:
        print(f"Lexer Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
