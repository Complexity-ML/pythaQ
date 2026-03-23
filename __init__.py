"""
PythaQ - Langage Quantique Pythagoricien
=========================================

Vrai langage compile avec lexer, parser, compilateur et VM.
Chaque etat quantique vit sur le cercle unitaire : |alpha|^2 + |beta|^2 = 1.

Usage:
    python -m pythaq run program.pq
    python -m pythaq repl
"""

from .lang.runtime import PythaQRuntime

__version__ = "2.0.0"
__all__ = ["PythaQRuntime"]
