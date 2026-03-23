"""PythaQ Language - Gestionnaire memoire quantique.

Moteur quantique self-contained. Zero dependance externe.
Gere l'allocation, la simulation statevector, l'intrication,
le reference counting et le garbage collection.

Seule dependance : numpy.
"""

import numpy as np
from .errors import PythaQMemoryError, PythaQRuntimeError


# ============================================================
# CONSTANTES
# ============================================================

_SQRT2_INV = 1.0 / np.sqrt(2)
_PI = np.pi

# ============================================================
# MATRICES DE PORTES (le coeur de la simulation)
# ============================================================

_GATES = {
    "I": np.eye(2, dtype=np.complex128),
    "X": np.array([[0, 1], [1, 0]], dtype=np.complex128),
    "Y": np.array([[0, -1j], [1j, 0]], dtype=np.complex128),
    "Z": np.array([[1, 0], [0, -1]], dtype=np.complex128),
    "H": _SQRT2_INV * np.array([[1, 1], [1, -1]], dtype=np.complex128),
    "S": np.array([[1, 0], [0, 1j]], dtype=np.complex128),
    "T": np.array([[1, 0], [0, np.exp(1j * _PI / 4)]], dtype=np.complex128),
}

_GATES_2Q = {
    "CNOT": np.array([
        [1, 0, 0, 0], [0, 1, 0, 0],
        [0, 0, 0, 1], [0, 0, 1, 0]
    ], dtype=np.complex128),
    "CZ": np.diag([1.0 + 0j, 1, 1, -1]).astype(np.complex128),
    "SWAP": np.array([
        [1, 0, 0, 0], [0, 0, 1, 0],
        [0, 1, 0, 0], [0, 0, 0, 1]
    ], dtype=np.complex128),
}

_GATES_3Q = {
    "TOFFOLI": None,  # Construit a la demande
}


def _make_rx(theta: float) -> np.ndarray:
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return np.array([[c, -1j * s], [-1j * s, c]], dtype=np.complex128)

def _make_ry(theta: float) -> np.ndarray:
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return np.array([[c, -s], [s, c]], dtype=np.complex128)

def _make_rz(theta: float) -> np.ndarray:
    return np.array([
        [np.exp(-1j * theta / 2), 0],
        [0, np.exp(1j * theta / 2)]
    ], dtype=np.complex128)

def _make_toffoli() -> np.ndarray:
    m = np.eye(8, dtype=np.complex128)
    m[6, 6], m[6, 7] = 0, 1
    m[7, 6], m[7, 7] = 1, 0
    return m

_PARAM_GATES = {"RX": _make_rx, "RY": _make_ry, "RZ": _make_rz}


# ============================================================
# SIMULATION STATEVECTOR (moteur quantique inline)
# ============================================================

class Statevector:
    """Vecteur d'etat quantique de n qubits.

    Representation : numpy array complex128 de dimension 2^n.
    Toutes les operations preservent la norme (|alpha|^2 + |beta|^2 = 1).
    """

    def __init__(self, n_qubits: int):
        self.n_qubits = n_qubits
        self.dim = 2 ** n_qubits
        self.data = np.zeros(self.dim, dtype=np.complex128)
        self.data[0] = 1.0  # |00...0>

    def apply_1q(self, matrix: np.ndarray, qubit: int):
        """Applique une porte 1-qubit via tensor reshape. O(2^n)."""
        state = self.data.reshape([2] * self.n_qubits)
        state = np.tensordot(matrix, state, axes=([1], [qubit]))
        state = np.moveaxis(state, 0, qubit)
        self.data = state.reshape(self.dim)

    def apply_2q(self, matrix: np.ndarray, q0: int, q1: int):
        """Applique une porte 2-qubits via tensor reshape."""
        n = self.n_qubits
        state = self.data.reshape([2] * n)
        gate_tensor = matrix.reshape(2, 2, 2, 2)
        state = np.tensordot(gate_tensor, state, axes=([2, 3], [q0, q1]))

        other_axes = [i for i in range(n) if i != q0 and i != q1]
        perm = [0] * n
        perm[q0] = 0
        perm[q1] = 1
        for idx, ax in enumerate(other_axes):
            perm[ax] = idx + 2
        inv_perm = [0] * n
        for i, p in enumerate(perm):
            inv_perm[p] = i

        state = np.transpose(state, inv_perm)
        self.data = state.reshape(self.dim)

    def apply_general(self, matrix: np.ndarray, target_qubits: list):
        """Applique une porte k-qubits generale."""
        n = self.n_qubits
        k = len(target_qubits)
        dim = self.dim
        full_op = np.zeros((dim, dim), dtype=np.complex128)

        for i in range(dim):
            for j in range(dim):
                non_target_match = True
                for q in range(n):
                    if q not in target_qubits:
                        if (i >> (n - 1 - q)) & 1 != (j >> (n - 1 - q)) & 1:
                            non_target_match = False
                            break
                if non_target_match:
                    ti, tj = 0, 0
                    for idx, q in enumerate(target_qubits):
                        ti |= ((i >> (n - 1 - q)) & 1) << (k - 1 - idx)
                        tj |= ((j >> (n - 1 - q)) & 1) << (k - 1 - idx)
                    full_op[i, j] = matrix[ti, tj]

        self.data = full_op @ self.data

    def apply_gate(self, matrix: np.ndarray, targets: list):
        """Dispatch : choisit la methode optimale selon le nombre de qubits."""
        if len(targets) == 1:
            self.apply_1q(matrix, targets[0])
        elif len(targets) == 2:
            self.apply_2q(matrix, targets[0], targets[1])
        else:
            self.apply_general(matrix, targets)

    def measure_all(self) -> list:
        """Mesure tous les qubits (regle de Born). Collapse l'etat."""
        probs = np.abs(self.data) ** 2
        outcome = int(np.random.choice(self.dim, p=probs))
        self.data = np.zeros(self.dim, dtype=np.complex128)
        self.data[outcome] = 1.0
        return [(outcome >> (self.n_qubits - 1 - i)) & 1 for i in range(self.n_qubits)]

    def measure_qubit(self, qubit: int) -> int:
        """Mesure un seul qubit. Collapse partiellement."""
        n = self.n_qubits
        prob_0 = 0.0
        for i in range(self.dim):
            if (i >> (n - 1 - qubit)) & 1 == 0:
                prob_0 += np.abs(self.data[i]) ** 2

        result = 0 if np.random.random() < prob_0 else 1

        for i in range(self.dim):
            if (i >> (n - 1 - qubit)) & 1 != result:
                self.data[i] = 0.0

        norm = np.linalg.norm(self.data)
        if norm > 1e-15:
            self.data /= norm

        return result

    def get_probabilities(self) -> np.ndarray:
        return np.abs(self.data) ** 2

    def norm_squared(self) -> float:
        return float(np.sum(np.abs(self.data) ** 2))

    def verify_pythagoras(self) -> bool:
        return abs(self.norm_squared() - 1.0) < 1e-10

    def copy(self) -> 'Statevector':
        sv = Statevector(self.n_qubits)
        sv.data = self.data.copy()
        return sv


# ============================================================
# INTRINSICS D'ACCES A L'ETAT (utilises par la stdlib PythaQ)
# ============================================================

def get_amplitude(sv: Statevector, index: int) -> float:
    """Retourne |alpha_i| pour l'etat de base i."""
    if index < 0 or index >= sv.dim:
        return 0.0
    return float(np.abs(sv.data[index]))


def get_probability(sv: Statevector, index: int) -> float:
    """Retourne |alpha_i|^2 pour l'etat de base i."""
    if index < 0 or index >= sv.dim:
        return 0.0
    return float(np.abs(sv.data[index]) ** 2)


def get_phase(sv: Statevector, index: int) -> float:
    """Retourne la phase de alpha_i en radians."""
    if index < 0 or index >= sv.dim:
        return 0.0
    return float(np.angle(sv.data[index]))


# ============================================================
# GESTIONNAIRE MEMOIRE QUANTIQUE
# ============================================================

class QubitHandle:
    """Poignee vers un qubit dans la memoire quantique."""

    __slots__ = ('name', 'register_id', 'qubit_index', 'ref_count',
                 'measured', 'measurement_result')

    def __init__(self, name: str, register_id: int, qubit_index: int):
        self.name = name
        self.register_id = register_id
        self.qubit_index = qubit_index
        self.ref_count = 1
        self.measured = False
        self.measurement_result = None


class RegisterHandle:
    """Poignee vers un registre quantique."""

    __slots__ = ('register_id', 'sv', 'qubit_names')

    def __init__(self, register_id: int, sv: Statevector, qubit_names: list):
        self.register_id = register_id
        self.sv = sv
        self.qubit_names = list(qubit_names)


class QuantumMemoryManager:
    """Gestionnaire memoire quantique avec entanglement tracking et GC.

    Chaque qubit vit dans un Statevector. Quand deux qubits interagissent
    (porte 2+ qubits), leurs registres sont fusionnes automatiquement.
    """

    def __init__(self):
        self._qubits = {}           # name -> QubitHandle
        self._registers = {}        # register_id -> RegisterHandle
        self._next_reg_id = 0
        self._named_registers = {}  # name -> RegisterHandle (registres nommes)

    # === Allocation ===

    def alloc_qubit(self, name: str, initial_ket: str = "0") -> QubitHandle:
        """Alloue un nouveau qubit."""
        if name in self._qubits:
            raise PythaQMemoryError(f"Qubit '{name}' deja alloue")

        sv = Statevector(1)

        if initial_ket == "0":
            pass
        elif initial_ket == "1":
            sv.apply_1q(_GATES["X"], 0)
        elif initial_ket == "+":
            sv.apply_1q(_GATES["H"], 0)
        elif initial_ket == "-":
            sv.apply_1q(_GATES["H"], 0)
            sv.apply_1q(_GATES["Z"], 0)
        else:
            raise PythaQMemoryError(f"Etat de qubit invalide: |{initial_ket}\u27E9")

        reg_id = self._next_reg_id
        self._next_reg_id += 1

        handle = QubitHandle(name, reg_id, 0)
        self._qubits[name] = handle
        self._registers[reg_id] = RegisterHandle(reg_id, sv, [name])

        return handle

    def alloc_register(self, name: str, size: int, initial_ket: str = None) -> list:
        """Alloue un registre multi-qubits."""
        sv = Statevector(size)

        if initial_ket and initial_ket not in ("+", "-"):
            for i, bit in enumerate(initial_ket):
                if bit == "1":
                    sv.apply_1q(_GATES["X"], i)
        if initial_ket == "+":
            for i in range(size):
                sv.apply_1q(_GATES["H"], i)

        reg_id = self._next_reg_id
        self._next_reg_id += 1

        qubit_names = [f"{name}_{i}" for i in range(size)]
        handles = []
        for i, qname in enumerate(qubit_names):
            h = QubitHandle(qname, reg_id, i)
            self._qubits[qname] = h
            handles.append(h)

        rh = RegisterHandle(reg_id, sv, qubit_names)
        self._registers[reg_id] = rh
        self._named_registers[name] = rh

        return handles

    # === Application de portes ===

    def apply_gate(self, gate_name: str, target_names: list, params: list = None):
        """Applique une porte. Fusionne les registres si necessaire."""
        handles = self._resolve_handles(target_names)

        for h in handles:
            if h.measured:
                raise PythaQMemoryError(
                    f"Qubit '{h.name}' deja mesure. "
                    f"Impossible d'appliquer {gate_name}."
                )

        # Fusionner les registres si necessaire
        reg_ids = list(dict.fromkeys(h.register_id for h in handles))
        if len(reg_ids) > 1:
            self._merge_registers(reg_ids)

        rh = self._registers[handles[0].register_id]
        target_indices = [h.qubit_index for h in handles]

        # Construire la matrice
        matrix = self._get_gate_matrix(gate_name, params)

        # Appliquer
        rh.sv.apply_gate(matrix, target_indices)

    def _get_gate_matrix(self, name: str, params: list = None) -> np.ndarray:
        """Retourne la matrice de la porte."""
        if name in _GATES:
            return _GATES[name]
        if name in _GATES_2Q:
            return _GATES_2Q[name]
        if name == "TOFFOLI":
            return _make_toffoli()
        if name in _PARAM_GATES:
            if not params:
                raise PythaQRuntimeError(f"Porte {name} necessite un parametre")
            return _PARAM_GATES[name](float(params[0]))
        raise PythaQRuntimeError(f"Porte inconnue: {name}")

    def _resolve_handles(self, target_names: list) -> list:
        """Resout les noms en QubitHandle."""
        handles = []
        for name in target_names:
            if name in self._qubits:
                handles.append(self._qubits[name])
            elif name in self._named_registers:
                rh = self._named_registers[name]
                for qname in rh.qubit_names:
                    handles.append(self._qubits[qname])
            else:
                raise PythaQRuntimeError(f"Qubit/registre '{name}' non trouve en memoire")
        return handles

    def _merge_registers(self, reg_ids: list):
        """Fusionne plusieurs registres en un seul (intrication)."""
        all_qubit_names = []
        total_qubits = 0
        reg_handles = [self._registers[rid] for rid in reg_ids]

        for rh in reg_handles:
            all_qubit_names.extend(rh.qubit_names)
            total_qubits += rh.sv.n_qubits

        # Produit tensoriel des etats
        new_sv = Statevector(total_qubits)
        combined = reg_handles[0].sv.data
        for rh in reg_handles[1:]:
            combined = np.kron(combined, rh.sv.data)
        new_sv.data = combined

        new_reg_id = self._next_reg_id
        self._next_reg_id += 1
        new_rh = RegisterHandle(new_reg_id, new_sv, all_qubit_names)

        # Mettre a jour les indices
        idx = 0
        for rh in reg_handles:
            for qname in rh.qubit_names:
                self._qubits[qname].register_id = new_reg_id
                self._qubits[qname].qubit_index = idx
                idx += 1

        self._registers[new_reg_id] = new_rh
        for rid in reg_ids:
            del self._registers[rid]

        for name, rh in self._named_registers.items():
            if rh.register_id in reg_ids:
                self._named_registers[name] = new_rh

    # === Mesure ===

    def measure(self, qubit_name: str) -> int:
        """Mesure un qubit (regle de Born)."""
        if qubit_name in self._named_registers:
            rh = self._named_registers[qubit_name]
            bits = rh.sv.measure_all()
            for i, qname in enumerate(rh.qubit_names):
                self._qubits[qname].measured = True
                self._qubits[qname].measurement_result = bits[i]
            return int("".join(str(b) for b in bits), 2)

        handle = self._get_handle(qubit_name)
        if handle.measured:
            return handle.measurement_result

        rh = self._registers[handle.register_id]
        outcome = rh.sv.measure_qubit(handle.qubit_index)
        handle.measured = True
        handle.measurement_result = outcome
        return outcome

    # === Verification Pythagore ===

    def verify(self, qubit_name: str) -> bool:
        """sum(|alpha_i|^2) = 1 ?"""
        rh = self._get_register_for(qubit_name)
        return rh.sv.verify_pythagoras()

    # === Intrinsics (utilises par la stdlib PythaQ) ===

    def get_amplitude(self, qubit_name: str, index: int) -> float:
        """Retourne |alpha_i| pour le registre contenant qubit_name."""
        rh = self._get_register_for(qubit_name)
        return get_amplitude(rh.sv, index)

    def get_probability(self, qubit_name: str, index: int) -> float:
        """Retourne |alpha_i|^2."""
        rh = self._get_register_for(qubit_name)
        return get_probability(rh.sv, index)

    def get_n_states(self, qubit_name: str) -> int:
        """Retourne 2^n (nombre d'etats de base)."""
        rh = self._get_register_for(qubit_name)
        return rh.sv.dim

    def get_n_qubits(self, qubit_name: str) -> int:
        """Retourne le nombre de qubits dans le registre."""
        rh = self._get_register_for(qubit_name)
        return rh.sv.n_qubits

    # === Reference counting & GC ===

    def incref(self, name: str):
        if name in self._qubits:
            self._qubits[name].ref_count += 1

    def decref(self, name: str):
        if name in self._qubits:
            self._qubits[name].ref_count -= 1
            if self._qubits[name].ref_count <= 0:
                self._try_free(name)

    def _try_free(self, name: str):
        handle = self._qubits.get(name)
        if not handle:
            return
        rh = self._registers.get(handle.register_id)
        if rh and len(rh.qubit_names) == 1:
            del self._registers[handle.register_id]
            del self._qubits[name]

    def gc_collect(self) -> int:
        freed = 0
        to_free = [n for n, h in self._qubits.items() if h.ref_count <= 0]
        for name in to_free:
            self._try_free(name)
            freed += 1
        return freed

    # === Helpers ===

    def _get_handle(self, name: str) -> QubitHandle:
        if name not in self._qubits:
            raise PythaQMemoryError(f"Qubit '{name}' non alloue")
        return self._qubits[name]

    def _get_register_for(self, qubit_name: str) -> RegisterHandle:
        if qubit_name in self._named_registers:
            return self._named_registers[qubit_name]
        handle = self._get_handle(qubit_name)
        return self._registers[handle.register_id]

    def get_state_summary(self) -> str:
        lines = ["=== Memoire Quantique ==="]
        lines.append(f"  Qubits alloues: {len(self._qubits)}")
        lines.append(f"  Registres: {len(self._registers)}")
        for name, h in self._qubits.items():
            status = f"mesure={h.measurement_result}" if h.measured else "vivant"
            lines.append(f"  {name}: reg={h.register_id} idx={h.qubit_index} "
                         f"refs={h.ref_count} [{status}]")
        return "\n".join(lines)
