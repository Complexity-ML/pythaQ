"""PythaQ Language - Noeuds de l'Arbre Syntaxique Abstrait (AST).

Chaque construction du langage est representee par un noeud AST.
"""

from dataclasses import dataclass, field
from typing import Optional
from .errors import SourceLocation


# === Base ===

@dataclass
class ASTNode:
    """Noeud de base de l'AST."""
    location: SourceLocation = None


# === Programme ===

@dataclass
class Program(ASTNode):
    """Racine de l'AST : un programme est une liste de statements."""
    statements: list = field(default_factory=list)


# === Declarations ===

@dataclass
class QubitDecl(ASTNode):
    """qubit q = |0⟩"""
    name: str = ""
    initial_state: 'ASTNode' = None  # KetLiteral


@dataclass
class RegisterDecl(ASTNode):
    """register reg[4] = |0000⟩"""
    name: str = ""
    size: int = 0
    initial_state: 'ASTNode' = None  # KetLiteral


@dataclass
class LetDecl(ASTNode):
    """let x = expression"""
    name: str = ""
    value: 'ASTNode' = None
    is_const: bool = False


# === Statements quantiques ===

@dataclass
class ApplyGate(ASTNode):
    """apply H → q  /  apply CNOT → (q, r)  /  apply RY(π/4) → q"""
    gate_name: str = ""
    gate_params: list = field(default_factory=list)  # Expressions pour les params
    targets: list = field(default_factory=list)        # Noms de qubits cibles


@dataclass
class MeasureStmt(ASTNode):
    """measure q → result"""
    target: str = ""
    result_name: str = ""


@dataclass
class VerifyStmt(ASTNode):
    """verify q"""
    target: str = ""


@dataclass
class MandalaStmt(ASTNode):
    """mandala q"""
    target: str = ""


# === Controle de flux ===

@dataclass
class IfStmt(ASTNode):
    """if condition { body } else { else_body }"""
    condition: 'ASTNode' = None
    body: list = field(default_factory=list)
    else_body: list = field(default_factory=list)


@dataclass
class ForLoop(ASTNode):
    """for i in start..end { body }"""
    var_name: str = ""
    start: 'ASTNode' = None
    end: 'ASTNode' = None
    body: list = field(default_factory=list)


@dataclass
class ReturnStmt(ASTNode):
    """return expression"""
    value: 'ASTNode' = None


# === Fonctions ===

@dataclass
class FnParam(ASTNode):
    """Parametre de fonction avec type optionnel."""
    name: str = ""
    type_name: str = ""  # "qubit", "int", "float", etc.


@dataclass
class FnDecl(ASTNode):
    """fn name(params) → return_type { body }"""
    name: str = ""
    params: list = field(default_factory=list)   # list[FnParam]
    return_type: str = ""                         # Type de retour
    body: list = field(default_factory=list)      # Statements


@dataclass
class FnCall(ASTNode):
    """name(args)"""
    name: str = ""
    args: list = field(default_factory=list)  # Expressions


# === I/O ===

@dataclass
class PrintStmt(ASTNode):
    """print expr1, expr2, ..."""
    expressions: list = field(default_factory=list)


# === Expressions ===

@dataclass
class BinaryOp(ASTNode):
    """a + b, a * b, a == b, etc."""
    left: 'ASTNode' = None
    op: str = ""
    right: 'ASTNode' = None


@dataclass
class UnaryOp(ASTNode):
    """-x, not x"""
    op: str = ""
    operand: 'ASTNode' = None


@dataclass
class Identifier(ASTNode):
    """Nom de variable."""
    name: str = ""


@dataclass
class IntLiteral(ASTNode):
    """42"""
    value: int = 0


@dataclass
class FloatLiteral(ASTNode):
    """3.14"""
    value: float = 0.0


@dataclass
class StringLiteral(ASTNode):
    '''"hello"'''
    value: str = ""


@dataclass
class BoolLiteral(ASTNode):
    """true / false"""
    value: bool = False


@dataclass
class KetLiteral(ASTNode):
    """|0⟩, |1⟩, |+⟩, |-⟩, |0110⟩"""
    bits: str = ""  # "0", "1", "+", "-", "0110", etc.


@dataclass
class ConstantRef(ASTNode):
    """π, √2, φ"""
    name: str = ""  # "pi", "sqrt2", "phi"


@dataclass
class TupleLiteral(ASTNode):
    """(a, b, c)"""
    elements: list = field(default_factory=list)


@dataclass
class AssignStmt(ASTNode):
    """name = expression (reassignment)"""
    name: str = ""
    value: 'ASTNode' = None


@dataclass
class ExprStmt(ASTNode):
    """Expression utilisee comme statement (appel de fonction)."""
    expression: 'ASTNode' = None
