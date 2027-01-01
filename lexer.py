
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

    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,

    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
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
        self.tokens.append(
            Token(token_type, value, line, column)
        )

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

        value = self.source[start:self.position]

        self.add_token(
            TokenType.NUMBER,
            value,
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

        token_type = KEYWORDS.get(value, TokenType.IDENT)

        self.add_token(
            token_type,
            value,
            line,
            column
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

            "(": TokenType.LPAREN,
            ")": TokenType.RPAREN,

            "{": TokenType.LBRACE,
            "}": TokenType.RBRACE,
        }

        two_char_symbols = {
            "==": TokenType.EQEQ,
            "!=": TokenType.NE,
            "<=": TokenType.LTE,
            ">=": TokenType.GTE,
        }

        while self.current() is not None:
            char = self.current()
            line = self.line
            column = self.column

            # Spaces and tabs
            if char in " \t\r":
                self.advance()
                continue

            # Newlines
            if char == "\n":
                self.advance()
                self.add_token(
                    TokenType.NEWLINE,
                    "\\n",
                    line,
                    column
                )
                continue

            # Comments
            if char == "/" and self.peek() == "/":
                self.skip_comment()
                continue

            # Numbers
            if char.isdigit():
                self.read_number()
                continue

            # Identifiers and keywords
            if char.isalpha() or char == "_":
                self.read_identifier()
                continue

            # Two-character operators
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

            # Single-character comparison operators
            if char == "<":
                self.advance()
                self.add_token(
                    TokenType.LT,
                    char,
                    line,
                    column
                )
                continue

            if char == ">":
                self.advance()
                self.add_token(
                    TokenType.GT,
                    char,
                    line,
                    column
                )
                continue

            # Other symbols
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

        lexer = Lexer(source)
        tokens = lexer.tokenize()

        for token in tokens:
            print(token)

    except LexerError as error:
        print(f"Lexer Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
