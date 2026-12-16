"""Modelos del experimento.

H  : hibrido Qiskit -> codificacion por angulos (RY) + ansatz real_amplitudes
     + <Z> del qubit 0 (EstimatorQNN) -> TorchConnector -> Linear(1,1) -> sigmoide
     (con QUANTUM_BACKEND=cirq la capa cuantica usa Cirq, ver src/qnn_cirq.py)
M  : MLP clasico en PyTorch con la MISMA perdida ponderada y optimizador
LR : regresion logistica (class_weight="balanced") sobre PCA-k
RF : Random Forest (300 arboles, class_weight="balanced") con todas las metricas
H-noEnt : hibrido sin entrelazamiento (solo capas de RY), para la ablacion
"""
from __future__ import annotations

import os
import time
import warnings

import numpy as np
import torch
from torch import nn
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression

warnings.filterwarnings("ignore")
torch.set_num_threads(1)   # varios procesos en paralelo; cada uno usa 1 hilo


# --------------------------------------------------------------------------- #
# Backend cuantico: qiskit (por defecto) o cirq. Los imports son perezosos para que
# cada backend funcione sin tener instalado el otro.
# --------------------------------------------------------------------------- #
BACKENDS = ("qiskit", "cirq")


def resolve_backend(backend: str | None = None) -> str:
    """Argumento explicito > variable de entorno QUANTUM_BACKEND > "qiskit"."""
    b = (backend or os.environ.get("QUANTUM_BACKEND") or "qiskit").strip().lower()
    if b not in BACKENDS:
        raise ValueError(f"backend cuantico desconocido: {b!r} (opciones: {BACKENDS})")
    return b


def backend_suffix(backend: str | None = None) -> str:
    """Sufijo de archivos de resultados: vacio para qiskit (nombres originales), "_cirq"."""
    b = resolve_backend(backend)
    return "" if b == "qiskit" else f"_{b}"


# --------------------------------------------------------------------------- #
# Circuito cuantico (Qiskit)
# --------------------------------------------------------------------------- #
def build_circuit(n_qubits: int, reps: int, entanglement: bool = True):
    """Devuelve (circuito, parametros de entrada, parametros entrenables, observable)."""
    from qiskit import QuantumCircuit
    from qiskit.circuit import ParameterVector
    from qiskit.circuit.library import real_amplitudes
    from qiskit.quantum_info import SparsePauliOp
    x = ParameterVector("x", n_qubits)
    qc = QuantumCircuit(n_qubits)
    for i in range(n_qubits):          # codificacion por angulos: una RY por caracteristica
        qc.ry(x[i], i)
    if entanglement:
        ansatz = real_amplitudes(n_qubits, reps=reps)     # RY + CNOT (reverse_linear)
        qc.compose(ansatz, inplace=True)
        weights = list(ansatz.parameters)
    else:                               # misma cantidad de parametros, sin CNOT
        th = ParameterVector("θ", n_qubits * (reps + 1))
        for r in range(reps + 1):
            qc.barrier()
            for i in range(n_qubits):
                qc.ry(th[r * n_qubits + i], i)
        weights = list(th)
    # <Z> sobre el qubit 0 (Qiskit es little-endian: el qubit 0 es el ultimo caracter)
    obs = SparsePauliOp("I" * (n_qubits - 1) + "Z")
    return qc, list(x), weights, obs


# Valor por defecto de EstimatorQNN (qiskit-machine-learning 0.9): con un estimador V2 pasa
# precision=1/64 en la pasada hacia adelante, y StatevectorEstimator agrega entonces ruido
# gaussiano de esa desviacion al valor esperado (equivale a ~4096 shots). El gradiente por
# parameter shift NO recibe esa precision y es exacto. Los experimentos se corrieron con este
# valor por defecto; se deja explicito aqui. Para una salida exacta usar precision=0.
TRAIN_PRECISION = 0.015625


def build_qnn(n_qubits: int, reps: int, entanglement: bool = True,
              precision: float = TRAIN_PRECISION, backend: str | None = None,
              seed: int | None = None):
    """EstimatorQNN (qiskit) o CirqQNN (cirq). `seed` solo fija el ruido de Cirq; el de
    StatevectorEstimator queda sin semilla, como en los experimentos originales."""
    if resolve_backend(backend) == "cirq":
        from .qnn_cirq import CirqQNN
        return CirqQNN(n_qubits, reps, entanglement, precision=precision, seed=seed)
    return build_qnn_qiskit(n_qubits, reps, entanglement, precision)


def build_qnn_qiskit(n_qubits: int, reps: int, entanglement: bool = True,
                     precision: float = TRAIN_PRECISION):
    from qiskit.primitives import StatevectorEstimator
    from qiskit_machine_learning.gradients import ParamShiftEstimatorGradient
    from qiskit_machine_learning.neural_networks import EstimatorQNN
    qc, xin, w, obs = build_circuit(n_qubits, reps, entanglement)
    est = StatevectorEstimator()                       # simulacion de vector de estado
    return EstimatorQNN(circuit=qc, estimator=est, observables=obs,
                        input_params=xin, weight_params=w, default_precision=precision,
                        gradient=ParamShiftEstimatorGradient(est))


class HybridNet(nn.Module):
    """Capa cuantica (TorchConnector o CirqConnector) seguida de una capa lineal 1->1."""

    def __init__(self, n_qubits: int, reps: int, entanglement: bool, seed: int,
                 precision: float = TRAIN_PRECISION, backend: str | None = None):
        super().__init__()
        self.backend = resolve_backend(backend)
        rng = np.random.default_rng(seed)
        self.qnn = build_qnn(n_qubits, reps, entanglement, precision, self.backend, seed)
        init = rng.normal(0.0, 0.1, self.qnn.num_weights)   # pesos cuanticos pequenos
        if self.backend == "cirq":
            from .qnn_cirq import CirqConnector as Connector
        else:
            from qiskit_machine_learning.connectors import TorchConnector as Connector
        self.quantum = Connector(self.qnn, initial_weights=init)
        self.head = nn.Linear(1, 1)
        with torch.no_grad():
            self.head.weight.fill_(1.0)
            self.head.bias.fill_(0.0)

    def expectation(self, x: torch.Tensor) -> torch.Tensor:
        return self.quantum(x)                       # <Z> en [-1, 1]

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # devuelve logits
        return self.head(self.quantum(x)).squeeze(-1)

    def quantum_params(self):
        return [self.quantum.weight]


class MLP(nn.Module):
    """MLP pequeno k -> h -> 1 (tanh), con cantidad de parametros similar al hibrido."""

    def __init__(self, n_in: int, hidden: int, seed: int):
        super().__init__()
        torch.manual_seed(seed)
        self.net = nn.Sequential(nn.Linear(n_in, hidden), nn.Tanh(), nn.Linear(hidden, 1))

    def forward(self, x):
        return self.net(x).squeeze(-1)

    def quantum_params(self):
        return []


def mlp_hidden_for(n_qubits: int, reps: int) -> int:
    """Elige h para que el MLP tenga un numero de parametros parecido al hibrido."""
    target = n_qubits * (reps + 1) + 2
    best = min(range(1, 16), key=lambda h: abs(h * (n_qubits + 2) + 1 - target))
    return best


def n_params(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


# --------------------------------------------------------------------------- #
# Entrenamiento comun para H y M (misma perdida, mismo optimizador)
# --------------------------------------------------------------------------- #
def train_torch(model: nn.Module, X: np.ndarray, y: np.ndarray, *, epochs: int, lr: float,
                batch: int, seed: int, log=None):
    """Adam + BCE ponderada (pos_weight = n_neg / n_pos). Devuelve historial por epoca."""
    gen = torch.Generator().manual_seed(seed)
    Xt = torch.tensor(X, dtype=torch.float32)
    yt = torch.tensor(y, dtype=torch.float32)
    pos_w = torch.tensor((y == 0).sum() / max((y == 1).sum(), 1), dtype=torch.float32)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_w)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    history = []
    for ep in range(epochs):
        t0 = time.time()
        perm = torch.randperm(len(yt), generator=gen)
        losses, qgrads = [], []
        model.train()
        for i in range(0, len(perm), batch):
            idx = perm[i:i + batch]
            opt.zero_grad()
            loss = loss_fn(model(Xt[idx]), yt[idx])
            loss.backward()
            qp = model.quantum_params()
            if qp and qp[0].grad is not None:
                qgrads.append(qp[0].grad.abs().mean().item())
            opt.step()
            losses.append(loss.item() * len(idx))
        rec = dict(epoch=ep + 1, loss=sum(losses) / len(yt), secs=time.time() - t0,
                   qgrad_mean_abs=float(np.mean(qgrads)) if qgrads else np.nan)
        history.append(rec)
        if log:
            log(f"    epoca {ep + 1:2d}/{epochs}  perdida={rec['loss']:.4f}  "
                f"|grad_q|={rec['qgrad_mean_abs']:.2e}  ({rec['secs']:.1f}s)")
    return history


@torch.no_grad()
def predict_proba_torch(model: nn.Module, X: np.ndarray) -> np.ndarray:
    model.eval()
    return torch.sigmoid(model(torch.tensor(X, dtype=torch.float32))).numpy()


# --------------------------------------------------------------------------- #
# Modelos de scikit-learn
# --------------------------------------------------------------------------- #
def make_logreg(seed: int):
    return LogisticRegression(class_weight="balanced", max_iter=1000, random_state=seed)


def make_rf(seed: int):
    return RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                  random_state=seed, n_jobs=1)


def sklearn_n_params(model) -> int:
    if isinstance(model, LogisticRegression):
        return int(model.coef_.size + model.intercept_.size)
    if isinstance(model, RandomForestClassifier):   # nodos de todos los arboles
        return int(sum(t.tree_.node_count for t in model.estimators_))
    return -1
