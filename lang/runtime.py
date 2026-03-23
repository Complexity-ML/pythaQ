"""PythaQ Language - Runtime.

Pipeline d'execution complet.
Charge la stdlib PythaQ (ecrite en PythaQ) avant le code utilisateur.
"""

import io
from .lexer import Lexer
from .parser import Parser
from .analyzer import Analyzer
from .compiler import Compiler
from .vm import VM
from .errors import PythaQError

# Cache de la stdlib compilee (une seule compilation)
_STDLIB_CACHE = None


def _compile_stdlib():
    """Compile la stdlib PythaQ. Mise en cache."""
    global _STDLIB_CACHE
    if _STDLIB_CACHE is not None:
        return _STDLIB_CACHE

    from .stdlib import STDLIB_SOURCE
    lexer = Lexer(STDLIB_SOURCE, "<stdlib>")
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    ast = parser.parse()
    compiler = Compiler()
    _STDLIB_CACHE = compiler.compile(ast)
    return _STDLIB_CACHE


class PythaQRuntime:
    """Runtime complet : source -> execution."""

    def __init__(self, output_stream=None):
        self.output = output_stream
        self.vm = None
        self.last_program = None
        self.last_ast = None

    def execute_source(self, source: str, filename: str = "<stdin>") -> bool:
        """Execute du code source PythaQ. Retourne True si succes."""
        try:
            # 1. Lexer
            lexer = Lexer(source, filename)
            tokens = lexer.tokenize()

            # 2. Parser
            parser = Parser(tokens)
            ast = parser.parse()
            self.last_ast = ast

            # 3. Analyse semantique
            analyzer = Analyzer()
            errors = analyzer.analyze(ast)
            if errors:
                for err in errors:
                    self._print_error(err)
                return False

            # 4. Compilation
            compiler = Compiler()
            program = compiler.compile(ast)

            # 5. Charger la stdlib PythaQ (mandala, etc.)
            stdlib = _compile_stdlib()
            for name, fn in stdlib.functions.items():
                if name not in program.functions:
                    program.functions[name] = fn

            self.last_program = program

            # 6. Execution (avec globales stdlib pre-initialisees)
            self.vm = VM(output_stream=self.output)
            self.vm.execute(program, initial_globals={
                'M_RAD': 11,
                'M_THEME': 0,
            })

            return True

        except PythaQError as e:
            self._print_error(e)
            return False

    def execute_file(self, filepath: str) -> bool:
        """Execute un fichier .pq."""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                source = f.read()
            return self.execute_source(source, filename=filepath)
        except FileNotFoundError:
            print(f"Fichier non trouve: {filepath}")
            return False
        except UnicodeDecodeError:
            # Retry with latin-1
            with open(filepath, "r", encoding="latin-1") as f:
                source = f.read()
            return self.execute_source(source, filename=filepath)

    def check_source(self, source: str, filename: str = "<stdin>") -> list:
        """Verifie la syntaxe et les types sans executer."""
        errors = []
        try:
            lexer = Lexer(source, filename)
            tokens = lexer.tokenize()
            parser = Parser(tokens)
            ast = parser.parse()
            analyzer = Analyzer()
            errors = analyzer.analyze(ast)
        except PythaQError as e:
            errors.append(e)
        return errors

    def disassemble(self, source: str, filename: str = "<stdin>") -> str:
        """Compile et affiche le bytecode."""
        lexer = Lexer(source, filename)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        ast = parser.parse()
        compiler = Compiler()
        program = compiler.compile(ast)
        return program.disassemble()

    def _print_error(self, error):
        if self.output:
            self.output.write(str(error) + "\n")
        else:
            print(str(error))
