from dataclasses import dataclass, field

@dataclass
class Node:
    line: int = 1; col: int = 1
@dataclass
class Program(Node): body: list = field(default_factory=list)
@dataclass
class Literal(Node): value: object = None
@dataclass
class Interpolated(Node): parts: list = field(default_factory=list)  # str | Node
@dataclass
class ListLit(Node): items: list = field(default_factory=list)
@dataclass
class MapLit(Node): pairs: list = field(default_factory=list)
@dataclass
class Var(Node): name: str = ""
@dataclass
class This(Node): pass
@dataclass
class Super(Node): pass
@dataclass
class Binary(Node): op: str = ""; left: object = None; right: object = None
@dataclass
class Logical(Node): op: str = ""; left: object = None; right: object = None
@dataclass
class Unary(Node): op: str = ""; operand: object = None
@dataclass
class Ternary(Node): cond: object = None; then: object = None; otherwise: object = None
@dataclass
class Call(Node): callee: object = None; args: list = field(default_factory=list)
@dataclass
class Index(Node): obj: object = None; index: object = None
@dataclass
class Member(Node): obj: object = None; name: str = ""
@dataclass
class Assign(Node): target: object = None; value: object = None; op: str = "="
@dataclass
class FnExpr(Node): params: list = field(default_factory=list); body: list = field(default_factory=list); name: str = ""; param_types: list = field(default_factory=list); return_type: str = ""
@dataclass
class Match(Node): subject: object = None; arms: list = field(default_factory=list)  # (pattern, expr)
@dataclass
class Pattern(Node): kind: str = "wild"; value: object = None  # lit|bind|wild
# statements
@dataclass
class Let(Node): name: str = ""; value: object = None; const: bool = False; type_ann: str = ""
@dataclass
class FnDecl(Node): name: str = ""; params: list = field(default_factory=list); body: list = field(default_factory=list); param_types: list = field(default_factory=list); return_type: str = ""
@dataclass
class ClassDecl(Node): name: str = ""; superclass: object = None; methods: list = field(default_factory=list)
@dataclass
class If(Node): cond: object = None; then: list = field(default_factory=list); otherwise: list = field(default_factory=list)
@dataclass
class While(Node): cond: object = None; body: list = field(default_factory=list)
@dataclass
class ForIn(Node): var: str = ""; iterable: object = None; body: list = field(default_factory=list)
@dataclass
class Return(Node): value: object = None
@dataclass
class Break(Node): pass
@dataclass
class Continue(Node): pass
@dataclass
class Try(Node): body: list = field(default_factory=list); catch_var: str = ""; catch_body: list = field(default_factory=list)
@dataclass
class Throw(Node): value: object = None
@dataclass
class Import(Node): path: str = ""; alias: str = ""
@dataclass
class ExprStmt(Node): expr: object = None
@dataclass
class Block(Node): body: list = field(default_factory=list)
