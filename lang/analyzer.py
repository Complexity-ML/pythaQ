"""PythaQ Language - Analyse semantique.

Verifie les types, les scopes, et les regles du langage.
"""

from .ast_nodes import *
from .errors import PythaQTypeError, PythaQNameError


# Types du langage
QUBIT_TYPE = "qubit"
REGISTER_TYPE = "register"
INT_TYPE = "int"
FLOAT_TYPE = "float"
STRING_TYPE = "string"
BOOL_TYPE = "bool"
VOID_TYPE = "void"
TUPLE_TYPE = "tuple"


class Scope:
    """Portee de variables avec chainage parent."""

    def __init__(self, parent=None):
        self.parent = parent
        self.symbols = {}  # name -> type_info

    def define(self, name: str, type_name: str, is_const: bool = False):
        self.symbols[name] = {"type": type_name, "const": is_const}

    def lookup(self, name: str) -> dict:
        if name in self.symbols:
            return self.symbols[name]
        if self.parent:
            return self.parent.lookup(name)
        return None

    def is_defined(self, name: str) -> bool:
        return self.lookup(name) is not None


class Analyzer:
    """Analyseur semantique pour PythaQ."""

    def __init__(self):
        self.global_scope = Scope()
        self.current_scope = self.global_scope
        self.functions = {}  # name -> FnDecl
        self.errors = []

    def analyze(self, program: Program) -> list:
        """Analyse le programme. Retourne la liste d'erreurs (vide = OK)."""
        self.errors = []
        for stmt in program.statements:
            self._analyze_statement(stmt)
        return self.errors

    def _analyze_statement(self, stmt):
        if isinstance(stmt, QubitDecl):
            self._analyze_qubit_decl(stmt)
        elif isinstance(stmt, RegisterDecl):
            self._analyze_register_decl(stmt)
        elif isinstance(stmt, LetDecl):
            self._analyze_let_decl(stmt)
        elif isinstance(stmt, ApplyGate):
            self._analyze_apply(stmt)
        elif isinstance(stmt, MeasureStmt):
            self._analyze_measure(stmt)
        elif isinstance(stmt, IfStmt):
            self._analyze_if(stmt)
        elif isinstance(stmt, ForLoop):
            self._analyze_for(stmt)
        elif isinstance(stmt, FnDecl):
            self._analyze_fn_decl(stmt)
        elif isinstance(stmt, ReturnStmt):
            if stmt.value:
                self._analyze_expr(stmt.value)
        elif isinstance(stmt, VerifyStmt):
            self._check_qubit_var(stmt.target, stmt.location)
        elif isinstance(stmt, MandalaStmt):
            self._check_qubit_var(stmt.target, stmt.location)
        elif isinstance(stmt, PrintStmt):
            for expr in stmt.expressions:
                self._analyze_expr(expr)
        elif isinstance(stmt, AssignStmt):
            self._analyze_assignment(stmt)
        elif isinstance(stmt, ExprStmt):
            self._analyze_expr(stmt.expression)

    def _analyze_qubit_decl(self, stmt: QubitDecl):
        if self.current_scope.lookup(stmt.name):
            self._error(f"Variable '{stmt.name}' deja declaree", stmt.location)
        self.current_scope.define(stmt.name, QUBIT_TYPE)

    def _analyze_register_decl(self, stmt: RegisterDecl):
        if self.current_scope.lookup(stmt.name):
            self._error(f"Variable '{stmt.name}' deja declaree", stmt.location)
        if stmt.initial_state and isinstance(stmt.initial_state, KetLiteral):
            bits = stmt.initial_state.bits
            if bits not in ("+", "-") and len(bits) != stmt.size:
                self._error(
                    f"Taille du ket ({len(bits)}) ne correspond pas "
                    f"a la taille du registre ({stmt.size})",
                    stmt.location
                )
        self.current_scope.define(stmt.name, REGISTER_TYPE)

    def _analyze_let_decl(self, stmt: LetDecl):
        if self.current_scope.lookup(stmt.name):
            self._error(f"Variable '{stmt.name}' deja declaree", stmt.location)
        expr_type = self._analyze_expr(stmt.value)
        self.current_scope.define(stmt.name, expr_type, is_const=stmt.is_const)

    def _analyze_apply(self, stmt: ApplyGate):
        for target in stmt.targets:
            info = self.current_scope.lookup(target)
            if not info:
                self._error(f"Variable '{target}' non declaree", stmt.location)
            elif info["type"] not in (QUBIT_TYPE, REGISTER_TYPE):
                self._error(
                    f"Impossible d'appliquer une porte a '{target}' "
                    f"(type '{info['type']}', attendu qubit/register)",
                    stmt.location
                )
        for param in stmt.gate_params:
            self._analyze_expr(param)

    def _analyze_measure(self, stmt: MeasureStmt):
        self._check_qubit_var(stmt.target, stmt.location)
        # Le resultat est un int classique
        self.current_scope.define(stmt.result_name, INT_TYPE)

    def _analyze_if(self, stmt: IfStmt):
        self._analyze_expr(stmt.condition)
        self._push_scope()
        for s in stmt.body:
            self._analyze_statement(s)
        self._pop_scope()
        if stmt.else_body:
            self._push_scope()
            for s in stmt.else_body:
                self._analyze_statement(s)
            self._pop_scope()

    def _analyze_for(self, stmt: ForLoop):
        self._analyze_expr(stmt.start)
        self._analyze_expr(stmt.end)
        self._push_scope()
        self.current_scope.define(stmt.var_name, INT_TYPE)
        for s in stmt.body:
            self._analyze_statement(s)
        self._pop_scope()

    def _analyze_fn_decl(self, stmt: FnDecl):
        self.functions[stmt.name] = stmt
        self.current_scope.define(stmt.name, "function")
        self._push_scope()
        for param in stmt.params:
            self.current_scope.define(param.name, param.type_name or "any")
        for s in stmt.body:
            self._analyze_statement(s)
        self._pop_scope()

    def _analyze_assignment(self, stmt: AssignStmt):
        info = self.current_scope.lookup(stmt.name)
        if not info:
            self._error(f"Variable '{stmt.name}' non declaree", stmt.location)
        elif info.get("const"):
            self._error(f"Impossible de modifier la constante '{stmt.name}'", stmt.location)
        self._analyze_expr(stmt.value)

    def _analyze_expr(self, expr) -> str:
        """Analyse une expression et retourne son type."""
        if isinstance(expr, IntLiteral):
            return INT_TYPE
        if isinstance(expr, FloatLiteral):
            return FLOAT_TYPE
        if isinstance(expr, StringLiteral):
            return STRING_TYPE
        if isinstance(expr, BoolLiteral):
            return BOOL_TYPE
        if isinstance(expr, KetLiteral):
            return QUBIT_TYPE
        if isinstance(expr, ConstantRef):
            return FLOAT_TYPE
        if isinstance(expr, Identifier):
            info = self.current_scope.lookup(expr.name)
            if not info:
                self._error(f"Variable '{expr.name}' non declaree", expr.location)
                return "unknown"
            return info["type"]
        if isinstance(expr, BinaryOp):
            self._analyze_expr(expr.left)
            self._analyze_expr(expr.right)
            if expr.op in ("==", "!=", "<", ">", "<=", ">=", "and", "or"):
                return BOOL_TYPE
            return FLOAT_TYPE
        if isinstance(expr, UnaryOp):
            return self._analyze_expr(expr.operand)
        if isinstance(expr, FnCall):
            for arg in expr.args:
                self._analyze_expr(arg)
            return "any"
        if isinstance(expr, TupleLiteral):
            for el in expr.elements:
                self._analyze_expr(el)
            return TUPLE_TYPE
        return "unknown"

    def _check_qubit_var(self, name: str, location):
        info = self.current_scope.lookup(name)
        if not info:
            self._error(f"Variable '{name}' non declaree", location)
        elif info["type"] not in (QUBIT_TYPE, REGISTER_TYPE):
            self._error(
                f"'{name}' est de type '{info['type']}', attendu qubit/register",
                location
            )

    def _push_scope(self):
        self.current_scope = Scope(parent=self.current_scope)

    def _pop_scope(self):
        self.current_scope = self.current_scope.parent

    def _error(self, message: str, location=None):
        self.errors.append(PythaQTypeError(message, location))
