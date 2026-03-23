"""PythaQ Language - Systeme d'erreurs avec position source.

Chaque erreur pointe exactement vers la ligne et colonne du probleme.
"""

from dataclasses import dataclass


@dataclass
class SourceLocation:
    """Position dans le code source."""
    line: int
    column: int
    filename: str = "<stdin>"

    def __repr__(self):
        return f"{self.filename}:{self.line}:{self.column}"


class PythaQError(Exception):
    """Erreur de base PythaQ."""

    def __init__(self, message: str, location: SourceLocation = None,
                 source_line: str = None):
        self.message = message
        self.location = location
        self.source_line = source_line
        super().__init__(self.format())

    def format(self) -> str:
        parts = []
        name = type(self).__name__

        if self.location:
            parts.append(f"{name} at line {self.location.line}, col {self.location.column}:")
        else:
            parts.append(f"{name}:")

        if self.source_line:
            parts.append(f"  | {self.source_line}")
            if self.location:
                pointer = " " * (self.location.column + 3) + "^"
                parts.append(f"  | {pointer}")

        parts.append(f"  | {self.message}")
        return "\n".join(parts)


class PythaQLexerError(PythaQError):
    """Erreur lors de la tokenisation."""
    pass


class PythaQSyntaxError(PythaQError):
    """Erreur de syntaxe lors du parsing."""
    pass


class PythaQTypeError(PythaQError):
    """Erreur de type (analyse semantique)."""
    pass


class PythaQNameError(PythaQError):
    """Variable non declaree."""
    pass


class PythaQRuntimeError(PythaQError):
    """Erreur a l'execution."""
    pass


class PythaQMemoryError(PythaQError):
    """Erreur memoire quantique."""
    pass
