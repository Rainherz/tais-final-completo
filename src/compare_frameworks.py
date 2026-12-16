"""Comparacion de frameworks Qiskit (+PyTorch) vs Cirq para la capa hibrida.

Sigue la idea del capitulo 15 de "Quantum Software Engineering" (Springer, 2022): mismo
modelo implementado en dos frameworks, comparando equivalencia numerica, costo, tamano del
codigo y las piezas que hay que escribir a mano. El esfuerzo en horas va en
annex/esfuerzo_frameworks.md.

  python -m src.compare_frameworks           # 200 entradas, 20 repeticiones por medicion
  python -m src.compare_frameworks --quick   # version corta para verificar

Escribe results/tables/framework_comparison.csv y results/tables/framework_comparison.md.
"""
from __future__ import annotations

import argparse
import ast
import inspect
import os
import time
from importlib.metadata import PackageNotFoundError, version

import numpy as np
import pandas as pd
import torch

from . import models
from .data import ROOT

TABS = os.path.join(ROOT, "results", "tables")
RAW = os.path.join(ROOT, "results", "raw")
CONFIGS = [(4, 2, True), (4, 1, True), (6, 2, True), (6, 1, True), (4, 2, False)]
DATASETS = ["CM1", "PC1", "KC1"]
PENDING = "pendiente: correr run_all con QUANTUM_BACKEND=cirq"

QUALITATIVE = [
    ("Circuito y ansatz", "real_amplitudes de la biblioteca (reverse_linear)",
     "ansatz RY + CNOT escrito a mano (Moment / CNOT) con simbolos sympy"),
    ("QNN y gradiente", "EstimatorQNN + ParamShiftEstimatorGradient (incluidos)",
     "CirqQNN propio: lote por cirq.unitary y parameter shift escrito a mano"),
    ("Integracion con PyTorch", "TorchConnector (incluido)",
     "puente autograd propio (torch.autograd.Function + CirqConnector)"),
    ("Ruido de precision", "precision de StatevectorEstimator (1/64 por defecto)",
     "ruido gaussiano reproducido a mano, con semilla"),
    ("Ruido calibrado / hardware", "FakeFez (qiskit-ibm-runtime) e ibm_fez via IBM Runtime",
     "sin backend falso calibrado equivalente; hardware Google de acceso restringido"),
    ("Checkpoints", "state_dict nativo (weight y _weights)",
     "mismas claves para cargar los .pt de Qiskit"),
]


def _ver(pkg: str) -> str:
    try:
        return version(pkg)
    except PackageNotFoundError:
        return "-"


# --------------------------------------------------------------------------- #
# Equivalencia numerica
# --------------------------------------------------------------------------- #
def equivalence(n: int, seed: int = 0) -> list[dict]:
    rng = np.random.default_rng(seed)
    rows = []
    for k, L, ent in CONFIGS:
        q = models.build_qnn(k, L, ent, precision=0.0, backend="qiskit")
        c = models.build_qnn(k, L, ent, precision=0.0, backend="cirq")
        X = rng.uniform(0, np.pi, (n, k))
        w = rng.normal(0, 1.0, q.num_weights)
        d_ev = np.abs(q.forward(X, w) - c.forward(X, w)).max()
        d_gr = np.abs(q.backward(X, w)[1] - c.backward(X, w)[1]).max()
        rows.append(dict(config=f"k={k} L={L}" + ("" if ent else " sin entrelaz."),
                         n=n, max_abs_diff_expectation=d_ev, max_abs_diff_gradient=d_gr))
    return rows


# --------------------------------------------------------------------------- #
# Costo por paso de entrenamiento (forward + backward, lote 32)
# --------------------------------------------------------------------------- #
def _step_ms(step, repeats: int) -> float:
    step()                                   # calentamiento
    t = []
    for _ in range(repeats):
        t0 = time.perf_counter(); step(); t.append((time.perf_counter() - t0) * 1000)
    return float(np.median(t))


def timing(repeats: int, ref_repeats: int, batch: int = 32) -> dict:
    rng = np.random.default_rng(1)
    X = torch.tensor(rng.uniform(0, np.pi, (batch, 4)), dtype=torch.float32)
    y = torch.tensor(rng.integers(0, 2, batch), dtype=torch.float32)
    out = {}
    for b in models.BACKENDS:
        net = models.HybridNet(4, 2, True, seed=0, backend=b)    # precision de entrenamiento

        def step(net=net):
            net.zero_grad()
            torch.nn.functional.binary_cross_entropy_with_logits(net(X), y).backward()
        out[b] = _step_ms(step, repeats)
    # referencia: port original (un cirq.Simulator por muestra y por desplazamiento)
    qnn = models.build_qnn(4, 2, True, backend="cirq", seed=0)
    w, Xn = rng.normal(0, 0.1, qnn.num_weights), X.numpy()

    def ref_step():
        qnn.expectation_simulator(Xn, w)
        for j in range(len(w)):
            e = np.zeros_like(w); e[j] = np.pi / 2
            qnn.expectation_simulator(Xn, w + e); qnn.expectation_simulator(Xn, w - e)
    out["cirq_por_muestra"] = _step_ms(ref_step, ref_repeats) if ref_repeats else np.nan
    return out


# --------------------------------------------------------------------------- #
# Lineas de codigo (sin comentarios, docstrings ni lineas en blanco)
# --------------------------------------------------------------------------- #
def sloc(src: str, skip: tuple[str, ...] = ()) -> int:
    lines = src.splitlines()
    drop = set()
    for node in ast.walk(ast.parse(src)):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in skip:
            drop.update(range(node.lineno, node.end_lineno + 1))
        elif (isinstance(body, list) and body and isinstance(body[0], ast.Expr)
              and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str)):
            drop.update(range(body[0].lineno, body[0].end_lineno + 1))
    return sum(1 for i, ln in enumerate(lines, 1)
               if ln.strip() and not ln.strip().startswith("#") and i not in drop)


def loc() -> dict:
    from . import qnn_cirq
    q = sum(sloc(inspect.getsource(f)) for f in (models.build_circuit, models.build_qnn_qiskit))
    c = sloc(inspect.getsource(qnn_cirq), skip=("expectation_simulator",))
    return dict(qiskit=q, cirq=c)


# --------------------------------------------------------------------------- #
# Resultados de la validacion cruzada (si existen ambas corridas)
# --------------------------------------------------------------------------- #
def cv_results() -> list[dict] | None:
    rows = []
    for ds in DATASETS:
        files = {b: os.path.join(RAW, f"main_{ds}_k4_L2_s42{models.backend_suffix(b)}.csv")
                 for b in models.BACKENDS}
        if not all(os.path.exists(f) for f in files.values()):
            return None
        rec = dict(dataset=ds)
        for b, f in files.items():
            h = pd.read_csv(f).query("model == 'H'")
            for m in ("MCC", "F1"):
                rec[f"{m}_{b}"] = f"{h[m].mean():.3f} ± {h[m].std(ddof=1):.3f}"
            rec[f"folds_{b}"] = len(h)
        rows.append(rec)
    return rows


def _md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200, help="entradas aleatorias para equivalencia")
    ap.add_argument("--repeats", type=int, default=20, help="repeticiones por medicion de tiempo")
    ap.add_argument("--quick", action="store_true", help="n=30, 5 repeticiones, 1 de referencia")
    a = ap.parse_args()
    n, reps, ref_reps = (30, 5, 1) if a.quick else (a.n, a.repeats, 3)

    eq = pd.DataFrame(equivalence(n))
    tm = timing(reps, ref_reps)
    lc = loc()
    cv = cv_results()

    rows = [dict(seccion="equivalencia", metrica=f"max_abs_diff_{m} ({r['config']}, n={n})",
                 qiskit="ref", cirq=f"{r[f'max_abs_diff_{m}']:.2e}")
            for r in eq.to_dict("records") for m in ("expectation", "gradient")]
    rows.append(dict(seccion="costo", metrica="ms_mediana_forward_backward_lote32 (k=4 L=2)",
                     qiskit=f"{tm['qiskit']:.1f}", cirq=f"{tm['cirq']:.1f}"))
    rows.append(dict(seccion="costo", metrica="ms_mediana cirq por muestra (port original)",
                     qiskit="-", cirq=f"{tm['cirq_por_muestra']:.1f}"))
    rows.append(dict(seccion="codigo", metrica="LOC capa cuantica (sin comentarios/docstrings)",
                     qiskit=lc["qiskit"], cirq=lc["cirq"]))
    for r in cv or [dict(dataset=ds) for ds in DATASETS]:
        for m in ("MCC", "F1"):
            rows.append(dict(seccion="validacion cruzada H", metrica=f"{m} {r['dataset']}",
                             qiskit=r.get(f"{m}_qiskit", PENDING), cirq=r.get(f"{m}_cirq", PENDING)))
    for asp, q, c in QUALITATIVE:
        rows.append(dict(seccion="cualitativo", metrica=asp, qiskit=q, cirq=c))
    os.makedirs(TABS, exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(TABS, "framework_comparison.csv"), index=False)

    eq_md = eq.assign(max_abs_diff_expectation=eq.max_abs_diff_expectation.map("{:.1e}".format),
                      max_abs_diff_gradient=eq.max_abs_diff_gradient.map("{:.1e}".format))
    speed = tm["cirq_por_muestra"] / tm["cirq"]
    md = [
        "# Comparacion de frameworks: Qiskit + PyTorch vs Cirq",
        "",
        f"Versiones: qiskit {_ver('qiskit')}, qiskit-machine-learning "
        f"{_ver('qiskit-machine-learning')}, cirq-core {_ver('cirq-core')}, torch {_ver('torch')}."
        + (" Modo `--quick`." if a.quick else ""),
        "",
        "## Equivalencia numerica (precision = 0)",
        "",
        f"Maximo |Δ| entre backends sobre {n} entradas aleatorias en [0, π] y pesos N(0, 1).",
        "",
        _md_table(eq_md.drop(columns="n")),
        "",
        "## Costo por paso de entrenamiento",
        "",
        "Mediana de forward + backward (BCE) con lote 32, k=4, L=2, precision 1/64, 1 hilo.",
        "",
        _md_table(pd.DataFrame([
            dict(backend="Qiskit (EstimatorQNN + TorchConnector)", ms=f"{tm['qiskit']:.1f}"),
            dict(backend="Cirq (lote con cirq.unitary)", ms=f"{tm['cirq']:.1f}"),
            dict(backend="Cirq por muestra (port original, cirq.Simulator)",
                 ms=f"{tm['cirq_por_muestra']:.1f}"),
        ])),
        "",
        f"Evaluar el lote con la unitaria del ansatz es {speed:.0f}x mas rapido que el port "
        "original por muestra. La diferencia con Qiskit viene de esa estrategia (una unitaria "
        "compartida por todo el lote), no del simulador: EstimatorQNN enlaza y simula un "
        "circuito por muestra y por desplazamiento.",
        "",
        "## Tamano del codigo de la capa cuantica",
        "",
        "Lineas sin comentarios, docstrings ni blancos. Qiskit: `build_circuit` + "
        "`build_qnn_qiskit` (src/models.py). Cirq: src/qnn_cirq.py sin la referencia de tests "
        "`expectation_simulator`.",
        "",
        _md_table(pd.DataFrame([lc])),
        "",
        "## Validacion cruzada del hibrido (main, k=4, L=2, semilla 42)",
        "",
        _md_table(pd.DataFrame(cv)) if cv else f"_{PENDING}_",
        "",
        "## Piezas escritas a mano",
        "",
        _md_table(pd.DataFrame(QUALITATIVE, columns=["aspecto", "Qiskit + PyTorch", "Cirq"])),
        "",
        "El esfuerzo en horas por tarea se registra en annex/esfuerzo_frameworks.md.",
        "",
    ]
    with open(os.path.join(TABS, "framework_comparison.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    print("\n".join(md))
    print("->", os.path.join(TABS, "framework_comparison.csv"))


if __name__ == "__main__":
    main()
