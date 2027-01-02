
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Program:
    functions: list["FnDecl"] = field(default_factory=list)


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
class IndexAssign:
    name: str
    index: object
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


@dataclass
class ForStmt:
    variable: str
    start: object
    end: object
    body: list


@dataclass
class BreakStmt:
    pass


@dataclass
class ContinueStmt:
    pass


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
class ListLiteral:
    elements: list = field(default_factory=list)


@dataclass
class IndexExpr:
    value: object
    index: object


@dataclass
class MethodCall:
    value: object
    method: str
    arguments: list = field(default_factory=list)


@dataclass
class Literal:
    value: object
    literal_type: str


@dataclass
class VarRef:
    name: str
