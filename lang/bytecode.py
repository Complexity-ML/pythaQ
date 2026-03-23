"""PythaQ Language - Instructions bytecode.

Le compilateur transforme l'AST en sequence d'instructions bytecode.
La VM execute ces instructions.
"""

from enum import Enum, auto
from dataclasses import dataclass, field


class OpCode(Enum):
    """Tous les opcodes de la VM PythaQ."""

    # === Stack ===
    PUSH_INT = auto()
    PUSH_FLOAT = auto()
    PUSH_STRING = auto()
    PUSH_BOOL = auto()
    PUSH_KET = auto()
    PUSH_CONST = auto()     # pi, sqrt2, phi
    POP = auto()
    DUP = auto()

    # === Variables ===
    STORE = auto()          # Stocker dans variable
    LOAD = auto()           # Charger variable sur la pile

    # === Quantum ===
    ALLOC_QUBIT = auto()    # Allouer un qubit
    ALLOC_REG = auto()      # Allouer un registre
    APPLY_GATE = auto()     # Appliquer une porte
    MEASURE = auto()        # Mesurer un qubit
    VERIFY = auto()         # Verification Pythagore

    # === Arithmetique ===
    ADD = auto()
    SUB = auto()
    MUL = auto()
    DIV = auto()
    MOD = auto()
    NEG = auto()

    # === Comparaison ===
    CMP_EQ = auto()
    CMP_NEQ = auto()
    CMP_LT = auto()
    CMP_GT = auto()
    CMP_LE = auto()
    CMP_GE = auto()

    # === Logique ===
    AND = auto()
    OR = auto()
    NOT = auto()

    # === Controle ===
    JUMP = auto()           # Saut inconditionnel
    JUMP_IF_FALSE = auto()  # Saut si false
    CALL = auto()           # Appel de fonction
    RETURN = auto()         # Retour de fonction

    # === I/O ===
    PRINT = auto()          # n_args sur la pile
    MANDALA = auto()        # Afficher mandala

    # === Special ===
    HALT = auto()           # Fin du programme
    NOP = auto()            # No-op


@dataclass
class Instruction:
    """Une instruction bytecode."""
    opcode: OpCode
    operand: object = None  # Operande optionnel
    line: int = 0           # Ligne source pour debug

    def __repr__(self):
        if self.operand is not None:
            return f"{self.opcode.name:20s} {self.operand}"
        return f"{self.opcode.name}"


@dataclass
class CompiledFunction:
    """Fonction compilee (bytecode + metadonnees)."""
    name: str
    param_names: list
    instructions: list = field(default_factory=list)
    n_locals: int = 0


@dataclass
class CompiledProgram:
    """Programme compile complet."""
    instructions: list = field(default_factory=list)
    functions: dict = field(default_factory=dict)  # name -> CompiledFunction
    constants: list = field(default_factory=list)   # Pool de constantes

    def disassemble(self) -> str:
        """Affiche le bytecode de maniere lisible."""
        lines = ["=== PythaQ Bytecode ===", ""]
        lines.append("--- main ---")
        for i, instr in enumerate(self.instructions):
            lines.append(f"  {i:4d}  {instr}")
        for name, fn in self.functions.items():
            lines.append(f"\n--- fn {name}({', '.join(fn.param_names)}) ---")
            for i, instr in enumerate(fn.instructions):
                lines.append(f"  {i:4d}  {instr}")
        return "\n".join(lines)
