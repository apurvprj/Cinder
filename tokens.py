
from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # Keywords
    FN = auto()
    LET = auto()
    IM = auto()

    INT_TYPE = auto()
    FLOAT_TYPE = auto()
    BOOL_TYPE = auto()

    IF = auto()
    ELSE = auto()
    WHILE = auto()

    TRUE = auto()
    FALSE = auto()

    # Identifiers and values
    IDENT = auto()
    NUMBER = auto()

    # Arithmetic operators
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()

    # Assignment and comparison
    EQ = auto()
    EQEQ = auto()
    NE = auto()
    LT = auto()
    LTE = auto()
    GT = auto()
    GTE = auto()

    # Symbols
    COLON = auto()
    SEMI = auto()
    COMMA = auto()

    LPAREN = auto()
    RPAREN = auto()

    LBRACE = auto()
    RBRACE = auto()

    NEWLINE = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: str
    line: int
    column: int

    def __repr__(self):
        return (
            f"Token({self.type.name}, {self.value!r}, "
            f"line={self.line}, column={self.column})"
        )
