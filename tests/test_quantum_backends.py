"""Equivalencia entre los backends cuanticos Qiskit y Cirq de la capa hibrida."""
import os

import numpy as np
import pytest
import torch

pytest.importorskip("qiskit")
pytest.importorskip("qiskit_machine_learning")
cirq = pytest.importorskip("cirq")

from src import models  # noqa: E402
from src.models import HybridNet, backend_suffix, build_qnn, resolve_backend  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CKPT = os.path.join(ROOT, "results", "models", "CM1_k4_L2_s42_f0.pt")
CONFIGS = [(4, 2, True), (4, 1, True), (4, 2, False), (6, 1, True)]


def _rand(n_rows, n_qubits, n_weights, seed=0):
    rng = np.random.default_rng(seed)
    return rng.uniform(0, np.pi, (n_rows, n_qubits)), rng.normal(0, 1.0, n_weights)


# --------------------------------------------------------------------------- #
# Seleccion del backend
# --------------------------------------------------------------------------- #
def test_default_backend_is_qiskit(monkeypatch):
    monkeypatch.delenv("QUANTUM_BACKEND", raising=False)
    from qiskit_machine_learning.connectors import TorchConnector
    net = HybridNet(4, 2, True, seed=0)
    assert resolve_backend() == "qiskit"
    assert net.backend == "qiskit"
    assert isinstance(net.quantum, TorchConnector)


def test_env_var_selects_cirq(monkeypatch):
    monkeypatch.setenv("QUANTUM_BACKEND", "cirq")
    from src.qnn_cirq import CirqConnector
    net = HybridNet(4, 2, True, seed=0)
    assert resolve_backend() == "cirq"
    assert net.backend == "cirq"
    assert isinstance(net.quantum, CirqConnector)


def test_explicit_argument_overrides_env(monkeypatch):
    monkeypatch.setenv("QUANTUM_BACKEND", "cirq")
    assert HybridNet(4, 2, True, seed=0, backend="qiskit").backend == "qiskit"


def test_unknown_backend_raises():
    with pytest.raises(ValueError):
        resolve_backend("pennylane")


def test_backend_suffix_keeps_default_names():
    assert backend_suffix("qiskit") == ""
    assert backend_suffix("cirq") == "_cirq"


# --------------------------------------------------------------------------- #
# Equivalencia numerica (precision=0)
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("k, L, ent", CONFIGS)
def test_forward_equivalence(k, L, ent):
    q = build_qnn(k, L, ent, precision=0.0, backend="qiskit")
    c = build_qnn(k, L, ent, precision=0.0, backend="cirq")
    assert c.num_weights == q.num_weights and c.num_inputs == q.num_inputs
    X, w = _rand(20, k, q.num_weights)
    np.testing.assert_allclose(c.forward(X, w), q.forward(X, w), atol=1e-6)


@pytest.mark.parametrize("k, L, ent", CONFIGS)
def test_gradient_equivalence(k, L, ent):
    q = build_qnn(k, L, ent, precision=0.0, backend="qiskit")
    c = build_qnn(k, L, ent, precision=0.0, backend="cirq")
    X, w = _rand(10, k, q.num_weights, seed=1)
    gq_in, gq = q.backward(X, w)
    gc_in, gc = c.backward(X, w)
    assert gq_in is None and gc_in is None
    assert gc.shape == gq.shape
    np.testing.assert_allclose(gc, gq, atol=1e-6)


def test_batched_cirq_matches_cirq_simulator():
    c = build_qnn(4, 2, True, precision=0.0, backend="cirq")
    X, w = _rand(8, 4, c.num_weights, seed=2)
    ref = c.expectation_simulator(X, w)
    np.testing.assert_allclose(c.forward(X, w)[:, 0], ref, atol=1e-6)


def test_autograd_gradient_matches_qiskit():
    X = torch.tensor(_rand(16, 4, 12, seed=3)[0], dtype=torch.float32)
    y = torch.tensor([0.0, 1.0] * 8)
    grads = {}
    for b in ("qiskit", "cirq"):
        net = HybridNet(4, 2, True, seed=7, precision=0.0, backend=b)
        loss = torch.nn.functional.binary_cross_entropy_with_logits(net(X), y)
        loss.backward()
        grads[b] = (net.quantum.weight.grad.clone(), net.head.weight.grad.clone())
    for gq, gc in zip(grads["qiskit"], grads["cirq"]):
        assert gq.dtype == gc.dtype
        torch.testing.assert_close(gc, gq, atol=1e-5, rtol=1e-4)


# --------------------------------------------------------------------------- #
# Ruido de precision (solo hacia adelante) y semilla
# --------------------------------------------------------------------------- #
def test_cirq_noise_is_forward_only_and_gaussian():
    c = build_qnn(4, 2, True, precision=1 / 64, backend="cirq", seed=0)
    exact = build_qnn(4, 2, True, precision=0.0, backend="cirq")
    X = np.tile(_rand(1, 4, 12, seed=4)[0], (4000, 1))
    w = _rand(1, 4, 12, seed=4)[1]
    diff = c.forward(X, w)[:, 0] - exact.forward(X, w)[:, 0]
    assert abs(diff.mean()) < 3 / 64 / np.sqrt(len(diff)) * 2
    assert abs(diff.std() - 1 / 64) < 0.1 / 64
    np.testing.assert_array_equal(c.backward(X[:5], w)[1], exact.backward(X[:5], w)[1])


def test_seed_changes_cirq_noise_stream():
    X, w = _rand(32, 4, 12, seed=5)
    a1 = build_qnn(4, 2, True, backend="cirq", seed=1).forward(X, w)
    a2 = build_qnn(4, 2, True, backend="cirq", seed=1).forward(X, w)
    b = build_qnn(4, 2, True, backend="cirq", seed=2).forward(X, w)
    np.testing.assert_array_equal(a1, a2)
    assert not np.allclose(a1, b)


def test_hybridnet_seed_reaches_cirq_noise():
    X = torch.tensor(_rand(32, 4, 12, seed=6)[0], dtype=torch.float32)
    n1 = HybridNet(4, 2, True, seed=11, backend="cirq")
    n2 = HybridNet(4, 2, True, seed=11, backend="cirq")
    n3 = HybridNet(4, 2, True, seed=12, backend="cirq")
    n3.load_state_dict(n1.state_dict())            # mismos pesos, otra semilla de ruido
    with torch.no_grad():
        o1, o2, o3 = n1(X), n2(X), n3(X)
    torch.testing.assert_close(o1, o2, atol=0, rtol=0)
    assert not torch.allclose(o1, o3)


# --------------------------------------------------------------------------- #
# Checkpoints
# --------------------------------------------------------------------------- #
def test_cirq_state_dict_has_torchconnector_keys():
    q = HybridNet(4, 2, True, seed=0, backend="qiskit").state_dict()
    c = HybridNet(4, 2, True, seed=0, backend="cirq").state_dict()
    assert set(q) == set(c)
    # un checkpoint entrenado con Cirq carga tambien en Qiskit
    HybridNet(4, 2, True, seed=0, backend="qiskit").load_state_dict(c)


@pytest.mark.skipif(not os.path.exists(CKPT), reason="falta results/models/*.pt")
def test_qiskit_checkpoint_loads_in_both_backends():
    sd = torch.load(CKPT)
    X = torch.tensor(_rand(6, 4, 12, seed=8)[0], dtype=torch.float32)
    probs = {}
    for b in ("qiskit", "cirq"):
        net = HybridNet(4, 2, True, seed=0, precision=0.0, backend=b)
        net.load_state_dict(sd)
        torch.testing.assert_close(net.quantum.weight.detach(), sd["quantum.weight"])
        probs[b] = models.predict_proba_torch(net, X.numpy())
    np.testing.assert_allclose(probs["cirq"], probs["qiskit"], atol=1e-5)


# --------------------------------------------------------------------------- #
# Archivos de resultados separados por backend
# --------------------------------------------------------------------------- #
def test_evaluate_ignores_cirq_results(tmp_path, monkeypatch):
    import pandas as pd
    from src import evaluate
    (tmp_path / "raw").mkdir()
    pd.DataFrame({"a": [1]}).to_csv(tmp_path / "raw" / "main_CM1_k4_L2_s42.csv", index=False)
    pd.DataFrame({"a": [2]}).to_csv(tmp_path / "raw" / "main_CM1_k4_L2_s42_cirq.csv", index=False)
    monkeypatch.setattr(evaluate, "RES", str(tmp_path))
    assert evaluate.load_raw("main")["a"].tolist() == [1]


def test_sloc_skips_comments_docstrings_and_named_functions():
    from src.compare_frameworks import sloc
    src = ('"""doc\nmodulo"""\nimport os\n\n# comentario\n'
           'def f():\n    """doc"""\n    return 1  # fin\n\n'
           'def ref():\n    return 2\n')
    assert sloc(src) == 5
    assert sloc(src, skip=("ref",)) == 3
