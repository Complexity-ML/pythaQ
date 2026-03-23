"""PythaQ Language - Compilateur AST → Bytecode.

Transforme l'AST en instructions bytecode pour la VM.
"""

from .ast_nodes import *
from .bytecode import OpCode, Instruction, CompiledFunction, CompiledProgram


class Compiler:
    """Compile un AST PythaQ en bytecode."""

    def __init__(self):
        self.instructions = []
        self.functions = {}
        self.constants = []
        self._compiling_function = False
        self._current_fn_instructions = None

    def compile(self, program: Program) -> CompiledProgram:
        """Compile le programme complet."""
        self.instructions = []
        self.functions = {}

        for stmt in program.statements:
            self._compile_statement(stmt)

        self._emit(OpCode.HALT)

        return CompiledProgram(
            instructions=self.instructions,
            functions=self.functions,
            constants=self.constants
        )

    def _compile_statement(self, stmt):
        line = stmt.location.line if stmt.location else 0

        if isinstance(stmt, QubitDecl):
            self._compile_qubit_decl(stmt, line)
        elif isinstance(stmt, RegisterDecl):
            self._compile_register_decl(stmt, line)
        elif isinstance(stmt, LetDecl):
            self._compile_let_decl(stmt, line)
        elif isinstance(stmt, ApplyGate):
            self._compile_apply(stmt, line)
        elif isinstance(stmt, MeasureStmt):
            self._compile_measure(stmt, line)
        elif isinstance(stmt, IfStmt):
            self._compile_if(stmt, line)
        elif isinstance(stmt, ForLoop):
            self._compile_for(stmt, line)
        elif isinstance(stmt, FnDecl):
            self._compile_fn_decl(stmt, line)
        elif isinstance(stmt, ReturnStmt):
            self._compile_return(stmt, line)
        elif isinstance(stmt, VerifyStmt):
            self._emit(OpCode.VERIFY, stmt.target, line)
        elif isinstance(stmt, MandalaStmt):
            self._emit(OpCode.MANDALA, stmt.target, line)
        elif isinstance(stmt, PrintStmt):
            self._compile_print(stmt, line)
        elif isinstance(stmt, AssignStmt):
            self._compile_expr(stmt.value, line)
            self._emit(OpCode.STORE, stmt.name, line)
        elif isinstance(stmt, ExprStmt):
            self._compile_expr(stmt.expression, line)
            self._emit(OpCode.POP, None, line)

    def _compile_qubit_decl(self, stmt: QubitDecl, line: int):
        """qubit q = |0⟩ → PUSH_KET "0", ALLOC_QUBIT "q" """
        if stmt.initial_state:
            self._emit(OpCode.PUSH_KET, stmt.initial_state.bits, line)
        else:
            self._emit(OpCode.PUSH_KET, "0", line)
        self._emit(OpCode.ALLOC_QUBIT, stmt.name, line)

    def _compile_register_decl(self, stmt: RegisterDecl, line: int):
        """register reg[4] = |0000⟩ → PUSH_KET "0000", ALLOC_REG ("reg", 4)"""
        if stmt.initial_state:
            self._emit(OpCode.PUSH_KET, stmt.initial_state.bits, line)
        else:
            self._emit(OpCode.PUSH_KET, "0" * stmt.size, line)
        self._emit(OpCode.ALLOC_REG, (stmt.name, stmt.size), line)

    def _compile_let_decl(self, stmt: LetDecl, line: int):
        self._compile_expr(stmt.value, line)
        self._emit(OpCode.STORE, stmt.name, line)

    def _compile_apply(self, stmt: ApplyGate, line: int):
        """apply H → q → APPLY_GATE (gate_name, params, targets)"""
        # Compiler les parametres de la porte
        for param in stmt.gate_params:
            self._compile_expr(param, line)

        operand = {
            "gate": stmt.gate_name,
            "n_params": len(stmt.gate_params),
            "targets": stmt.targets,
        }
        self._emit(OpCode.APPLY_GATE, operand, line)

    def _compile_measure(self, stmt: MeasureStmt, line: int):
        self._emit(OpCode.MEASURE, (stmt.target, stmt.result_name), line)

    def _compile_if(self, stmt: IfStmt, line: int):
        self._compile_expr(stmt.condition, line)

        # JUMP_IF_FALSE → else/end
        jump_else = self._emit(OpCode.JUMP_IF_FALSE, 0, line)

        # Body
        for s in stmt.body:
            self._compile_statement(s)

        if stmt.else_body:
            # JUMP → end (skip else)
            jump_end = self._emit(OpCode.JUMP, 0, line)
            # Patch jump_else
            self._patch_jump(jump_else)
            # Else body
            for s in stmt.else_body:
                self._compile_statement(s)
            self._patch_jump(jump_end)
        else:
            self._patch_jump(jump_else)

    def _compile_for(self, stmt: ForLoop, line: int):
        # Compiler start et stocker dans la variable du loop
        self._compile_expr(stmt.start, line)
        self._emit(OpCode.STORE, stmt.var_name, line)

        # Debut du loop
        loop_start = self._current_pos()

        # Condition: var < end
        self._emit(OpCode.LOAD, stmt.var_name, line)
        self._compile_expr(stmt.end, line)
        self._emit(OpCode.CMP_LT, None, line)

        # JUMP_IF_FALSE → end
        jump_end = self._emit(OpCode.JUMP_IF_FALSE, 0, line)

        # Body
        for s in stmt.body:
            self._compile_statement(s)

        # Increment: var = var + 1
        self._emit(OpCode.LOAD, stmt.var_name, line)
        self._emit(OpCode.PUSH_INT, 1, line)
        self._emit(OpCode.ADD, None, line)
        self._emit(OpCode.STORE, stmt.var_name, line)

        # JUMP → loop_start
        self._emit(OpCode.JUMP, loop_start, line)

        # Patch jump_end
        self._patch_jump(jump_end)

    def _compile_fn_decl(self, stmt: FnDecl, line: int):
        """Compile une fonction dans un bloc separe."""
        fn = CompiledFunction(
            name=stmt.name,
            param_names=[p.name for p in stmt.params],
        )

        # Sauvegarder le contexte
        prev_instructions = self.instructions
        prev_compiling = self._compiling_function

        self.instructions = []
        self._compiling_function = True

        for s in stmt.body:
            self._compile_statement(s)

        # Ajouter RETURN implicite si absent
        if not self.instructions or self.instructions[-1].opcode != OpCode.RETURN:
            self._emit(OpCode.PUSH_INT, 0, line)
            self._emit(OpCode.RETURN, None, line)

        fn.instructions = self.instructions
        fn.n_locals = len(stmt.params)

        # Restaurer le contexte
        self.instructions = prev_instructions
        self._compiling_function = prev_compiling

        self.functions[stmt.name] = fn

    def _compile_return(self, stmt: ReturnStmt, line: int):
        if stmt.value:
            self._compile_expr(stmt.value, line)
        else:
            self._emit(OpCode.PUSH_INT, 0, line)
        self._emit(OpCode.RETURN, None, line)

    def _compile_print(self, stmt: PrintStmt, line: int):
        for expr in stmt.expressions:
            self._compile_expr(expr, line)
        self._emit(OpCode.PRINT, len(stmt.expressions), line)

    # === Expressions ===

    def _compile_expr(self, expr, line: int):
        if isinstance(expr, IntLiteral):
            self._emit(OpCode.PUSH_INT, expr.value, line)
        elif isinstance(expr, FloatLiteral):
            self._emit(OpCode.PUSH_FLOAT, expr.value, line)
        elif isinstance(expr, StringLiteral):
            self._emit(OpCode.PUSH_STRING, expr.value, line)
        elif isinstance(expr, BoolLiteral):
            self._emit(OpCode.PUSH_BOOL, expr.value, line)
        elif isinstance(expr, KetLiteral):
            self._emit(OpCode.PUSH_KET, expr.bits, line)
        elif isinstance(expr, ConstantRef):
            self._emit(OpCode.PUSH_CONST, expr.name, line)
        elif isinstance(expr, Identifier):
            self._emit(OpCode.LOAD, expr.name, line)
        elif isinstance(expr, BinaryOp):
            self._compile_expr(expr.left, line)
            self._compile_expr(expr.right, line)
            op_map = {
                "+": OpCode.ADD, "-": OpCode.SUB,
                "*": OpCode.MUL, "/": OpCode.DIV, "%": OpCode.MOD,
                "==": OpCode.CMP_EQ, "!=": OpCode.CMP_NEQ,
                "<": OpCode.CMP_LT, ">": OpCode.CMP_GT,
                "<=": OpCode.CMP_LE, ">=": OpCode.CMP_GE,
                "and": OpCode.AND, "or": OpCode.OR,
            }
            self._emit(op_map[expr.op], None, line)
        elif isinstance(expr, UnaryOp):
            self._compile_expr(expr.operand, line)
            if expr.op == "-":
                self._emit(OpCode.NEG, None, line)
            elif expr.op == "not":
                self._emit(OpCode.NOT, None, line)
        elif isinstance(expr, FnCall):
            for arg in expr.args:
                self._compile_expr(arg, line)
            self._emit(OpCode.CALL, (expr.name, len(expr.args)), line)
        elif isinstance(expr, TupleLiteral):
            for el in expr.elements:
                self._compile_expr(el, line)
            self._emit(OpCode.PUSH_INT, len(expr.elements), line)

    # === Helpers ===

    def _emit(self, opcode: OpCode, operand=None, line: int = 0) -> int:
        """Emettre une instruction. Retourne son index."""
        instr = Instruction(opcode=opcode, operand=operand, line=line)
        self.instructions.append(instr)
        return len(self.instructions) - 1

    def _current_pos(self) -> int:
        return len(self.instructions)

    def _patch_jump(self, instr_index: int):
        """Patch un jump pour pointer vers la position courante."""
        self.instructions[instr_index].operand = self._current_pos()
