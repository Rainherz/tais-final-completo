"""Backend Cirq de la capa cuantica (alternativa a EstimatorQNN + TorchConnector de Qiskit).

Adaptado del port a Cirq de Franks Vilca (github.com/FranksVilca/LA2_TAIS_HITO3,
src/models.py y proto_cirq.py). Cambios respecto a ese codigo:
  - la semilla del modelo llega al generador del ruido de precision;
  - el lote se evalua de una vez: unitaria del ansatz (cirq.unitary) aplicada a los estados
    producto de la codificacion, en lugar de un cirq.Simulator por muestra;
  - el ruido de precision replica a StatevectorEstimator: gaussiano, solo hacia adelante y sin
    recorte; el gradiente por parameter shift es exacto;
  - la capa registra el peso como `weight` y `_weights`, igual que TorchConnector, para que los
    checkpoints de results/models/*.pt carguen en ambos sentidos.

Se importa solo cuando QUANTUM_BACKEND=cirq (o backend="cirq"), asi Qiskit no necesita Cirq.
"""
from __future__ import annotations

import cirq
import numpy as np
import sympy
import torch
from torch import nn


def build_circuit(n_qubits: int, reps: int, entanglement: bool = True):
    """Devuelve (circuito, simbolos de entrada, simbolos entrenables, observable, ansatz)."""
    q = cirq.LineQubit.range(n_qubits)
    x = [sympy.Symbol(f"x_{i}") for i in range(n_qubits)]
    th = [sympy.Symbol(f"theta_{j}") for j in range(n_qubits * (reps + 1))]
    encoding = cirq.Circuit(cirq.Moment(cirq.ry(x[i])(q[i]) for i in range(n_qubits)))
    ansatz = cirq.Circuit()
    for r in range(reps + 1):             # equivale a real_amplitudes (reverse_linear)
        ansatz.append(cirq.Moment(cirq.ry(th[r * n_qubits + i])(q[i]) for i in range(n_qubits)))
        if entanglement and r < reps:
            ansatz.append(cirq.CNOT(q[i], q[i + 1]) for i in range(n_qubits - 2, -1, -1))
    obs = cirq.Z(q[0])                    # <Z> sobre el qubit 0
    return encoding + ansatz, x, th, obs, ansatz


class CirqQNN:
    """Equivalente a EstimatorQNN + ParamShiftEstimatorGradient (misma API forward/backward)."""

    def __init__(self, n_qubits: int, reps: int, entanglement: bool = True,
                 precision: float = 0.015625, seed: int | None = None):
        self.circuit, self.x, self.th, self.obs, self.ansatz = build_circuit(
            n_qubits, reps, entanglement)
        self.qubits = cirq.LineQubit.range(n_qubits)
        self.num_inputs, self.num_weights = n_qubits, len(self.th)
        self.precision = precision
        # flujo propio, distinto del que inicializa los pesos con la misma semilla
        self.rng = np.random.default_rng(None if seed is None else [seed, 1])
        self.obs_mat = cirq.PauliString(self.obs).matrix(self.qubits)

    def _unitary(self, w: np.ndarray) -> np.ndarray:
        res = cirq.resolve_parameters(self.ansatz, dict(zip(self.th, map(float, w))))
        return res.unitary(qubit_order=self.qubits)

    def _encode(self, X: np.ndarray) -> np.ndarray:
        """Estados producto RY(x_0)|0> (x) ... (x) RY(x_n-1)|0> (qubit 0 = bit mas alto)."""
        c, s = np.cos(X / 2), np.sin(X / 2)
        psi = np.ones((len(X), 1))
        for i in range(X.shape[1]):
            psi = np.einsum("bi,bj->bij", psi, np.stack([c[:, i], s[:, i]], 1)).reshape(len(X), -1)
        return psi

    def _exact(self, psi0: np.ndarray, w: np.ndarray) -> np.ndarray:
        psi = psi0 @ self._unitary(w).T
        return np.real(np.einsum("bi,ij,bj->b", psi.conj(), self.obs_mat, psi))

    def forward(self, X, weights) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, dtype=np.float64))
        ev = self._exact(self._encode(X), np.asarray(weights, dtype=np.float64))
        if self.precision != 0:           # como StatevectorEstimator: N(ev, precision)
            ev = self.rng.normal(ev, self.precision)
        return ev[:, None]

    def backward(self, X, weights):
        """Gradiente exacto por parameter shift (+-pi/2). Devuelve (None, (B, 1, n_pesos))."""
        X = np.atleast_2d(np.asarray(X, dtype=np.float64))
        w = np.asarray(weights, dtype=np.float64)
        psi0 = self._encode(X)
        grad = np.empty((len(X), 1, len(w)))
        for j in range(len(w)):
            e = np.zeros_like(w)
            e[j] = np.pi / 2
            grad[:, 0, j] = 0.5 * (self._exact(psi0, w + e) - self._exact(psi0, w - e))
        return None, grad

    def expectation_simulator(self, X, weights) -> np.ndarray:
        """Referencia lenta (cirq.Simulator por muestra, como el port original); para tests."""
        sim, base = cirq.Simulator(), dict(zip(self.th, map(float, weights)))
        return np.array([np.real(sim.simulate_expectation_values(
            self.circuit, [self.obs], cirq.ParamResolver({**base, **dict(zip(self.x, map(float, r)))}))[0])
            for r in np.atleast_2d(X)])


class _CirqFunction(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x, weights, qnn):
        ctx.qnn = qnn
        ctx.save_for_backward(x, weights)
        out = torch.as_tensor(qnn.forward(x.detach().cpu().numpy(), weights.detach().cpu().numpy()),
                              dtype=torch.float)
        return out[0] if x.dim() == 1 else out

    @staticmethod
    def backward(ctx, grad_out):
        x, weights = ctx.saved_tensors
        _, dw = ctx.qnn.backward(x.detach().cpu().numpy(), weights.detach().cpu().numpy())
        g = grad_out.reshape(-1, 1).to(torch.float64)
        grad_w = torch.einsum("bo,bow->w", g, torch.as_tensor(dw))
        return None, grad_w.to(weights.dtype), None


class CirqConnector(nn.Module):
    """Reemplazo de TorchConnector para CirqQNN (sin gradiente respecto a la entrada)."""

    def __init__(self, qnn: CirqQNN, initial_weights):
        super().__init__()
        self.neural_network = qnn
        self._weights = nn.Parameter(torch.as_tensor(initial_weights, dtype=torch.float))
        self.weight = self._weights        # alias, como TorchConnector

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return _CirqFunction.apply(x, self._weights, self.neural_network)
