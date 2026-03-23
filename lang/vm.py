"""PythaQ Language - Machine Virtuelle.

Execute le bytecode PythaQ. Gere la pile, les frames,
et delegue les operations quantiques au memory manager.

Les fonctions built-in (amplitude, probability, fmt, etc.)
sont des intrinsics de la VM, appeles par le code PythaQ
de la stdlib (voir stdlib.py).
"""

import sys
import numpy as np
from .bytecode import OpCode, CompiledProgram, CompiledFunction
from .memory import QuantumMemoryManager
from .errors import PythaQRuntimeError, SourceLocation


class CallFrame:
    """Frame d'appel de fonction."""

    def __init__(self, function: CompiledFunction, return_addr: int):
        self.function = function
        self.return_addr = return_addr
        self.locals = {}
        self.ip = 0  # Instruction pointer dans la fonction


class VM:
    """Machine virtuelle PythaQ.

    Architecture :
    - Data stack : pile de valeurs (int, float, string, bool, ket)
    - Call stack : pile de frames (fonctions)
    - Quantum heap : gere par QuantumMemoryManager
    - Built-in functions : intrinsics pour la stdlib PythaQ
    """

    def __init__(self, output_stream=None):
        self.stack = []           # Data stack
        self.call_stack = []      # Call frames
        self.globals = {}         # Variables globales
        self.memory = QuantumMemoryManager()  # Heap quantique
        self.output = output_stream or sys.stdout
        self.program = None
        self._halted = False

        # Built-in functions (intrinsics)
        # Appelees depuis le code PythaQ de la stdlib
        self._builtins = {
            # Introspection quantique
            "amplitude": self._bi_amplitude,
            "probability": self._bi_probability,
            "n_states": self._bi_n_states,
            "basis_label": self._bi_basis_label,
            # Math
            "sqrt": self._bi_sqrt,
            "abs": self._bi_abs,
            "floor": self._bi_floor,
            "ceil": self._bi_ceil,
            "cos": self._bi_cos,
            "sin": self._bi_sin,
            "acos": self._bi_acos,
            "atan2": self._bi_atan2,
            # String
            "fmt": self._bi_fmt,
            "repeat": self._bi_repeat,
            "str": self._bi_str,
            "len": self._bi_len,
        }

    def execute(self, program: CompiledProgram, initial_globals=None):
        """Execute un programme compile."""
        self.program = program
        self.stack = []
        self.call_stack = []
        self.globals = dict(initial_globals) if initial_globals else {}
        self._halted = False

        ip = 0  # Instruction pointer
        instructions = program.instructions

        while ip < len(instructions) and not self._halted:
            instr = instructions[ip]
            ip = self._execute_instruction(instr, ip, instructions)

    def _execute_instruction(self, instr, ip: int, instructions: list) -> int:
        """Execute une instruction. Retourne le prochain IP."""
        op = instr.opcode

        # === Stack ===
        if op == OpCode.PUSH_INT:
            self.stack.append(int(instr.operand))
        elif op == OpCode.PUSH_FLOAT:
            self.stack.append(float(instr.operand))
        elif op == OpCode.PUSH_STRING:
            self.stack.append(str(instr.operand))
        elif op == OpCode.PUSH_BOOL:
            self.stack.append(bool(instr.operand))
        elif op == OpCode.PUSH_KET:
            self.stack.append(("ket", str(instr.operand)))
        elif op == OpCode.PUSH_CONST:
            self.stack.append(self._resolve_constant(instr.operand))
        elif op == OpCode.POP:
            if self.stack:
                self.stack.pop()
        elif op == OpCode.DUP:
            self.stack.append(self.stack[-1])

        # === Variables ===
        elif op == OpCode.STORE:
            name = instr.operand
            value = self.stack.pop()
            self._current_locals()[name] = value
        elif op == OpCode.LOAD:
            name = instr.operand
            value = self._resolve_variable(name)
            self.stack.append(value)

        # === Quantum ===
        elif op == OpCode.ALLOC_QUBIT:
            name = instr.operand
            ket_data = self.stack.pop()  # ("ket", "0")
            ket_bits = ket_data[1] if isinstance(ket_data, tuple) else str(ket_data)
            self.memory.alloc_qubit(name, ket_bits)
            self._current_locals()[name] = ("qubit_ref", name)

        elif op == OpCode.ALLOC_REG:
            name, size = instr.operand
            ket_data = self.stack.pop()
            ket_bits = ket_data[1] if isinstance(ket_data, tuple) else str(ket_data)
            self.memory.alloc_register(name, size, ket_bits)
            self._current_locals()[name] = ("register_ref", name)

        elif op == OpCode.APPLY_GATE:
            gate_info = instr.operand
            gate_name = gate_info["gate"]
            n_params = gate_info["n_params"]
            targets = gate_info["targets"]

            # Recuperer les parametres de la pile
            params = []
            for _ in range(n_params):
                params.insert(0, self.stack.pop())

            # Resoudre les noms de cibles
            resolved_targets = []
            for t in targets:
                val = self._resolve_variable(t)
                if isinstance(val, tuple) and val[0] in ("qubit_ref", "register_ref"):
                    resolved_targets.append(val[1])
                else:
                    resolved_targets.append(t)

            self.memory.apply_gate(gate_name, resolved_targets, params)

        elif op == OpCode.MEASURE:
            target_name, result_name = instr.operand
            # Resoudre le nom de la cible
            val = self._resolve_variable(target_name)
            if isinstance(val, tuple) and val[0] in ("qubit_ref", "register_ref"):
                actual_name = val[1]
            else:
                actual_name = target_name
            result = self.memory.measure(actual_name)
            self._current_locals()[result_name] = result

        elif op == OpCode.VERIFY:
            name = instr.operand
            val = self._resolve_variable(name)
            if isinstance(val, tuple) and val[0] in ("qubit_ref", "register_ref"):
                actual_name = val[1]
            else:
                actual_name = name
            ok = self.memory.verify(actual_name)
            norm = "1.0000" if ok else "???"
            check = "V" if ok else "X"
            self._print(f"  Sum|ai|^2 = {norm} [{check}]")

        elif op == OpCode.MANDALA:
            # Le mandala est genere par du code PythaQ (stdlib)
            # On appelle la fonction __mandala ecrite en PythaQ
            name = instr.operand
            val = self._resolve_variable(name)
            if isinstance(val, tuple) and val[0] in ("qubit_ref", "register_ref"):
                actual_name = val[1]
            else:
                actual_name = name
            self.stack.append(("qubit_ref", actual_name))
            return self._call_function("__mandala", 1, ip)

        # === Arithmetique (avec support string) ===
        elif op == OpCode.ADD:
            b, a = self.stack.pop(), self.stack.pop()
            if isinstance(a, str) or isinstance(b, str):
                # String concatenation
                self.stack.append(self._format_value(a) + self._format_value(b))
            else:
                self.stack.append(self._numeric(a) + self._numeric(b))
        elif op == OpCode.SUB:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(self._numeric(a) - self._numeric(b))
        elif op == OpCode.MUL:
            b, a = self.stack.pop(), self.stack.pop()
            if isinstance(a, str) and isinstance(b, (int, float)):
                self.stack.append(a * max(0, int(b)))
            elif isinstance(b, str) and isinstance(a, (int, float)):
                self.stack.append(b * max(0, int(a)))
            else:
                self.stack.append(self._numeric(a) * self._numeric(b))
        elif op == OpCode.DIV:
            b, a = self.stack.pop(), self.stack.pop()
            if self._numeric(b) == 0:
                raise PythaQRuntimeError("Division par zero", SourceLocation(instr.line, 0))
            self.stack.append(self._numeric(a) / self._numeric(b))
        elif op == OpCode.MOD:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(self._numeric(a) % self._numeric(b))
        elif op == OpCode.NEG:
            a = self.stack.pop()
            self.stack.append(-self._numeric(a))

        # === Comparaison ===
        elif op == OpCode.CMP_EQ:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(a == b)
        elif op == OpCode.CMP_NEQ:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(a != b)
        elif op == OpCode.CMP_LT:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(self._numeric(a) < self._numeric(b))
        elif op == OpCode.CMP_GT:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(self._numeric(a) > self._numeric(b))
        elif op == OpCode.CMP_LE:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(self._numeric(a) <= self._numeric(b))
        elif op == OpCode.CMP_GE:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(self._numeric(a) >= self._numeric(b))

        # === Logique ===
        elif op == OpCode.AND:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(bool(a) and bool(b))
        elif op == OpCode.OR:
            b, a = self.stack.pop(), self.stack.pop()
            self.stack.append(bool(a) or bool(b))
        elif op == OpCode.NOT:
            a = self.stack.pop()
            self.stack.append(not bool(a))

        # === Controle ===
        elif op == OpCode.JUMP:
            return instr.operand  # Saut direct
        elif op == OpCode.JUMP_IF_FALSE:
            condition = self.stack.pop()
            if not condition:
                return instr.operand
        elif op == OpCode.CALL:
            fn_name, n_args = instr.operand
            return self._call_function(fn_name, n_args, ip)
        elif op == OpCode.RETURN:
            return self._return_from_function()

        # === I/O ===
        elif op == OpCode.PRINT:
            n_args = instr.operand
            values = []
            for _ in range(n_args):
                values.insert(0, self.stack.pop())
            self._print(" ".join(self._format_value(v) for v in values))

        # === Special ===
        elif op == OpCode.HALT:
            self._halted = True
            return ip
        elif op == OpCode.NOP:
            pass

        return ip + 1

    # === Fonctions ===

    def _call_function(self, fn_name: str, n_args: int, return_ip: int) -> int:
        """Appelle une fonction (user/stdlib ou built-in)."""
        # 1. Fonctions utilisateur et stdlib
        if fn_name in self.program.functions:
            fn = self.program.functions[fn_name]

            # Recuperer les arguments
            args = []
            for _ in range(n_args):
                args.insert(0, self.stack.pop())

            # Creer le frame
            frame = CallFrame(fn, return_ip + 1)

            # Binder les parametres
            for i, param_name in enumerate(fn.param_names):
                if i < len(args):
                    frame.locals[param_name] = args[i]

            self.call_stack.append(frame)

            # Executer la fonction
            ip = 0
            while ip < len(fn.instructions):
                instr = fn.instructions[ip]
                if instr.opcode == OpCode.RETURN:
                    return self._return_from_function()
                ip = self._execute_instruction(instr, ip, fn.instructions)

            # Retour implicite
            return self._return_from_function()

        # 2. Built-in functions (intrinsics)
        if fn_name in self._builtins:
            args = []
            for _ in range(n_args):
                args.insert(0, self.stack.pop())
            result = self._builtins[fn_name](args)
            if result is not None:
                self.stack.append(result)
            return return_ip + 1

        raise PythaQRuntimeError(f"Fonction '{fn_name}' non definie")

    def _return_from_function(self) -> int:
        """Retourne de la fonction courante."""
        if not self.call_stack:
            self._halted = True
            return 0
        frame = self.call_stack.pop()
        return frame.return_addr

    # ================================================================
    # BUILT-IN FUNCTIONS (intrinsics)
    # Appelees par le code PythaQ de la stdlib
    # ================================================================

    # --- Introspection quantique ---

    def _bi_amplitude(self, args):
        """amplitude(q, i) -> |alpha_i|"""
        qref, idx = args[0], int(args[1])
        name = qref[1] if isinstance(qref, tuple) else str(qref)
        return self.memory.get_amplitude(name, idx)

    def _bi_probability(self, args):
        """probability(q, i) -> |alpha_i|^2"""
        qref, idx = args[0], int(args[1])
        name = qref[1] if isinstance(qref, tuple) else str(qref)
        return self.memory.get_probability(name, idx)

    def _bi_n_states(self, args):
        """n_states(q) -> 2^n_qubits"""
        qref = args[0]
        name = qref[1] if isinstance(qref, tuple) else str(qref)
        return self.memory.get_n_states(name)

    def _bi_basis_label(self, args):
        """basis_label(q, i) -> "|bits>" """
        qref, idx = args[0], int(args[1])
        name = qref[1] if isinstance(qref, tuple) else str(qref)
        n = self.memory.get_n_qubits(name)
        bits = format(idx, f'0{n}b')
        return f"|{bits}>"

    # --- Math ---

    def _bi_sqrt(self, args):
        return float(np.sqrt(float(args[0])))

    def _bi_abs(self, args):
        return float(abs(float(args[0])))

    def _bi_floor(self, args):
        return int(np.floor(float(args[0])))

    def _bi_ceil(self, args):
        return int(np.ceil(float(args[0])))

    def _bi_cos(self, args):
        return float(np.cos(float(args[0])))

    def _bi_sin(self, args):
        return float(np.sin(float(args[0])))

    def _bi_acos(self, args):
        val = float(args[0])
        val = max(-1.0, min(1.0, val))  # clamp pour eviter NaN
        return float(np.arccos(val))

    def _bi_atan2(self, args):
        return float(np.arctan2(float(args[0]), float(args[1])))

    # --- String ---

    def _bi_fmt(self, args):
        """fmt(value, decimals) -> string formattee"""
        value, decimals = float(args[0]), int(args[1])
        return f"{value:.{decimals}f}"

    def _bi_repeat(self, args):
        """repeat(string, count) -> string repetee"""
        s, n = str(args[0]), max(0, int(args[1]))
        return s * n

    def _bi_str(self, args):
        """str(value) -> string"""
        return self._format_value(args[0])

    def _bi_len(self, args):
        """len(string) -> int"""
        return len(str(args[0]))

    # ================================================================
    # HELPERS
    # ================================================================

    def _current_locals(self) -> dict:
        """Retourne les variables locales courantes."""
        if self.call_stack:
            return self.call_stack[-1].locals
        return self.globals

    def _resolve_variable(self, name: str):
        """Resout une variable (locales puis globales)."""
        # Chercher dans les locales de la frame courante
        if self.call_stack:
            frame = self.call_stack[-1]
            if name in frame.locals:
                return frame.locals[name]

        # Chercher dans les globales
        if name in self.globals:
            return self.globals[name]

        raise PythaQRuntimeError(f"Variable '{name}' non definie")

    def _resolve_constant(self, name: str):
        """Resout une constante (pi, sqrt2, phi)."""
        if name == "pi":
            return np.pi
        elif name == "sqrt2":
            return np.sqrt(2)
        elif name == "phi":
            return (1 + np.sqrt(5)) / 2
        raise PythaQRuntimeError(f"Constante inconnue: {name}")

    def _numeric(self, value) -> float:
        """Convertit en nombre."""
        if isinstance(value, (int, float, np.integer, np.floating)):
            return float(value)
        if isinstance(value, bool):
            return float(value)
        raise PythaQRuntimeError(f"Valeur non numerique: {value}")

    def _format_value(self, value) -> str:
        """Formate une valeur pour l'affichage."""
        if isinstance(value, float):
            if value == int(value):
                return str(int(value))
            return f"{value:.6g}"
        if isinstance(value, tuple) and len(value) == 2 and value[0] == "qubit_ref":
            return f"<qubit:{value[1]}>"
        if isinstance(value, tuple) and len(value) == 2 and value[0] == "register_ref":
            return f"<register:{value[1]}>"
        if isinstance(value, tuple) and len(value) == 2 and value[0] == "ket":
            return f"|{value[1]}>"
        return str(value)

    def _print(self, text: str):
        """Ecrit dans le flux de sortie."""
        self.output.write(text + "\n")
        self.output.flush()
