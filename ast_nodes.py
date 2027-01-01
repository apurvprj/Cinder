
from dataclasses import dataclass, field
from typing import Optional, Union


# =========================
# Program
# =========================

@dataclass
class Program:
    functions: list["FnDecl"] = field(default_factory=list)


# =========================
# Statements
# =========================

@dataclass
class FnDecl:
    name: str
    body: list
    params: list = field(default_factory=list)
    return_type: Optional[str] = None


@dataclass
class VarDecl:
    name: str
    value: object
    var_type: Optional[str] = None
    mutable: bool = True


@dataclass
class Assign:
    name: str
    value: object


@dataclass
class IfStmt:
    condition: object
    then_body: list
    else_body: Optional[list] = None


@dataclass
class WhileStmt:
    condition: object
    body: list


# =========================
# Expressions
# =========================

@dataclass
class BinaryOp:
    left: object
    operator: str
    right: object


@dataclass
class CallExpr:
    name: str
    arguments: list = field(default_factory=list)


@dataclass
class Literal:
    value: object
    literal_type: str


@dataclass
class VarRef:
    name: str
