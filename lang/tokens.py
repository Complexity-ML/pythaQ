"""PythaQ Language - Types de tokens.

Le lexer produit une sequence de tokens. Chaque token a un type,
une valeur, et une position dans le source.
"""

from enum import Enum, auto
from dataclasses import dataclass
from .errors import SourceLocation


class TokenType(Enum):
    """Tous les types de tokens du langage PythaQ."""

    # === Keywords ===
    QUBIT = auto()       # qubit
    REGISTER = auto()    # register
    LET = auto()         # let
    CONST = auto()       # const
    APPLY = auto()       # apply
    MEASURE = auto()     # measure
    IF = auto()          # if
    ELSE = auto()        # else
    FOR = auto()         # for
    IN = auto()          # in
    FN = auto()          # fn
    RETURN = auto()      # return
    VERIFY = auto()      # verify
    MANDALA = auto()     # mandala
    PRINT = auto()       # print
    TRUE = auto()        # true
    FALSE = auto()       # false

    # === Gate names ===
    GATE_H = auto()
    GATE_X = auto()
    GATE_Y = auto()
    GATE_Z = auto()
    GATE_S = auto()
    GATE_T = auto()
    GATE_CNOT = auto()
    GATE_CZ = auto()
    GATE_SWAP = auto()
    GATE_TOFFOLI = auto()
    GATE_RX = auto()
    GATE_RY = auto()
    GATE_RZ = auto()

    # === Literals ===
    INT = auto()         # 42
    FLOAT = auto()       # 3.14
    STRING = auto()      # "hello"
    KET = auto()         # |0⟩, |1⟩, |+⟩, |-⟩, |0110⟩

    # === Constants ===
    PI = auto()          # π ou pi
    SQRT2 = auto()       # √2 ou sqrt2
    PHI_CONST = auto()   # φ ou phi

    # === Operators ===
    ARROW = auto()       # → ou ->
    EQUALS = auto()      # =
    PLUS = auto()        # +
    MINUS = auto()       # -
    STAR = auto()        # *
    SLASH = auto()       # /
    PERCENT = auto()     # %

    # === Comparison ===
    EQ = auto()          # ==
    NEQ = auto()         # !=
    LT = auto()          # <
    GT = auto()          # >
    LE = auto()          # <=
    GE = auto()          # >=

    # === Logical ===
    AND = auto()         # and
    OR = auto()          # or
    NOT = auto()         # not

    # === Delimiters ===
    LPAREN = auto()      # (
    RPAREN = auto()      # )
    LBRACE = auto()      # {
    RBRACE = auto()      # }
    LBRACKET = auto()    # [
    RBRACKET = auto()    # ]
    COMMA = auto()       # ,
    DOT = auto()         # .
    DOTDOT = auto()      # ..

    # === Special ===
    IDENTIFIER = auto()  # noms de variables/fonctions
    NEWLINE = auto()     # fin de ligne
    EOF = auto()         # fin du fichier
    COMMENT = auto()     # // commentaire


@dataclass
class Token:
    """Un token avec type, valeur et position."""
    type: TokenType
    value: str
    location: SourceLocation

    def __repr__(self):
        if self.type in (TokenType.NEWLINE, TokenType.EOF):
            return f"Token({self.type.name})"
        return f"Token({self.type.name}, {self.value!r})"


# === Mapping des mots-cles ===

KEYWORDS = {
    "qubit": TokenType.QUBIT,
    "register": TokenType.REGISTER,
    "let": TokenType.LET,
    "const": TokenType.CONST,
    "apply": TokenType.APPLY,
    "measure": TokenType.MEASURE,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "fn": TokenType.FN,
    "return": TokenType.RETURN,
    "verify": TokenType.VERIFY,
    "mandala": TokenType.MANDALA,
    "print": TokenType.PRINT,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
    # Constants
    "pi": TokenType.PI,
    "sqrt2": TokenType.SQRT2,
    "phi": TokenType.PHI_CONST,
}

# === Mapping des noms de portes ===

GATE_NAMES = {
    "H": TokenType.GATE_H,
    "X": TokenType.GATE_X,
    "Y": TokenType.GATE_Y,
    "Z": TokenType.GATE_Z,
    "S": TokenType.GATE_S,
    "T": TokenType.GATE_T,
    "CNOT": TokenType.GATE_CNOT,
    "CZ": TokenType.GATE_CZ,
    "SWAP": TokenType.GATE_SWAP,
    "TOFFOLI": TokenType.GATE_TOFFOLI,
    "RX": TokenType.GATE_RX,
    "RY": TokenType.GATE_RY,
    "RZ": TokenType.GATE_RZ,
}

# Unicode -> TokenType pour les constantes
UNICODE_CONSTANTS = {
    "\u03C0": TokenType.PI,       # π
    "\u03C6": TokenType.PHI_CONST, # φ
}

# Portes parametriques (acceptent des arguments)
PARAMETERIZED_GATES = {
    TokenType.GATE_RX, TokenType.GATE_RY, TokenType.GATE_RZ,
}

# Toutes les portes
ALL_GATES = set(GATE_NAMES.values())
