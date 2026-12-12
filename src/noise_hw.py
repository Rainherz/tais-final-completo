"""RQ3: efecto de shots finitos, ruido y hardware real sobre un modelo YA entrenado.

No se vuelve a entrenar: se cargan los pesos del hibrido (k=4, L=2) de un fold y se
evalua el mismo conjunto de prueba en cuatro condiciones:
  exact    : StatevectorEstimator con precision 0 (valor esperado exacto)
  shots    : AerSimulator ideal con N shots (sin ruido)
  noisy    : AerSimulator con el modelo de ruido de un procesador IBM (fake backend)
  hardware : procesador real de IBM Quantum (qiskit-ibm-runtime, EstimatorV2)

La cuenta de IBM Quantum se lee de ~/.qiskit/qiskit-ibm.json (save_account) o de
las variables de entorno de qiskit-ibm-runtime. La API key NUNCA se escribe aqui.

  python -m src.noise_hw                         # exact + shots + noisy
  python -m src.noise_hw --hardware              # agrega la ejecucion en hardware real
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pickle
import time

import numpy as np
import pandas as pd
import torch
from qiskit.primitives import BackendEstimatorV2
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import EstimatorV2 as RuntimeEstimator
from qiskit_ibm_runtime import fake_provider

from .data import ROOT, load_dataset, log_transform
from .evaluate import compute_metrics
from .models import HybridNet, build_circuit

OUT = os.path.join(ROOT, "results", "noise_hw")


def load_trained(dataset: str, fold: int, k=4, L=2, seed=42):
    tag = f"{dataset}_k{k}_L{L}_s{seed}_f{fold}"
    mdir = os.path.join(ROOT, "results", "models")
    with open(os.path.join(mdir, f"{tag}_prep.pkl"), "rb") as fh:
        prep = pickle.load(fh)
    net = HybridNet(k, L, True, seed=0, precision=0.0)   # referencia exacta
    net.load_state_dict(torch.load(os.path.join(mdir, f"{tag}.pt")))
    X, y, _ = load_dataset(dataset)
    te = prep["test_idx"]
    Z = prep["pca"].transform(prep["scaler"].transform(log_transform(X[te])))
    Q = np.clip(prep["minmax"].transform(Z), 0, np.pi)
    theta = net.quantum.weight.detach().numpy().astype(float)
    a, b = float(net.head.weight.item()), float(net.head.bias.item())
    return net, Q, y[te], theta, a, b, tag


def select_subset(y, n, seed=0):
    """Submuestra estratificada para hardware: conserva la proporcion de defectuosos (min. 1/3)."""
    rng = np.random.default_rng(seed)
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    n_pos = min(len(pos), max(int(round(n * max(y.mean(), 1 / 3))), 1))
    idx = np.concatenate([rng.choice(pos, n_pos, replace=False),
                          rng.choice(neg, n - n_pos, replace=False)])
    return np.sort(idx)


def param_matrix(circuit, Q, theta, k):
    """Matriz (n, n_parametros) en el orden de circuit.parameters (los nombres se buscan)."""
    values = {f"x[{i}]": Q[:, i] for i in range(k)}
    values.update({f"θ[{j}]": np.full(len(Q), theta[j]) for j in range(len(theta))})
    return np.column_stack([values[p.name] for p in circuit.parameters])


def _transpile(qc, obs, backend):
    pm = generate_preset_pass_manager(optimization_level=1, backend=backend, seed_transpiler=42)
    isa = pm.run(qc)
    return isa, obs.apply_layout(isa.layout)


def run_estimator(backend, Q, theta, k, L, shots, label, log, runtime=False):
    """runtime=False: BackendEstimatorV2 de Qiskit sobre Aer (muestrea `shots` por circuito).
    runtime=True : EstimatorV2 de qiskit-ibm-runtime (hardware real o su modo local)."""
    qc, _, _, obs = build_circuit(k, L, True)
    isa, isa_obs = _transpile(qc, obs, backend)
    if runtime:
        est = RuntimeEstimator(mode=backend)
        est.options.default_shots = shots
    else:
        est = BackendEstimatorV2(backend=backend, options={"default_precision": 1 / np.sqrt(shots),
                                                           "seed_simulator": 42})
    t0 = time.time()
    job = est.run([(isa, isa_obs, param_matrix(isa, Q, theta, k))])
    log(f"  [{label}] job enviado: {job.job_id()}")
    res = job.result()
    secs = time.time() - t0
    ev = np.asarray(res[0].data.evs).ravel()
    info = dict(job_id=job.job_id(), secs=secs, depth=isa.depth(),
                ops={k_: int(v) for k_, v in isa.count_ops().items()})
    return ev, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="KC1")
    ap.add_argument("--fold", type=int, default=0)
    ap.add_argument("--shots", type=int, default=1024)
    ap.add_argument("--n-hw", type=int, default=50, help="muestras para hardware real")
    ap.add_argument("--fake", default="FakeFez", help="fake backend para el ruido (mismo dispositivo que el hardware)")
    ap.add_argument("--reuse-hw", action="store_true",
                    help="reutiliza el resultado de hardware ya guardado (no gasta cuota)")
    ap.add_argument("--hardware", action="store_true")
    ap.add_argument("--backend", default=None, help="nombre del backend real (por defecto el menos ocupado)")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    logf = open(os.path.join(OUT, "noise_hw.log"), "a", encoding="utf-8")

    def log(m):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {m}"
        print(line, flush=True); logf.write(line + "\n"); logf.flush()

    net, Q, y, theta, A, B, tag = load_trained(a.dataset, a.fold)
    k, L = 4, 2
    sub = select_subset(y, a.n_hw)
    log(f"Modelo {tag}: {len(y)} muestras de prueba ({y.sum()} defectuosas); "
        f"subconjunto para hardware: {len(sub)} ({y[sub].sum()} defectuosas)")

    with torch.no_grad():
        ev_exact = net.expectation(torch.tensor(Q, dtype=torch.float32)).numpy().ravel()
    evs = {"exact": ev_exact}
    meta = {"exact": dict(backend="StatevectorEstimator (exacto, precision 0)", shots=None)}

    ev, info = run_estimator(AerSimulator(seed_simulator=42), Q, theta, k, L, a.shots, "shots", log)
    evs["shots"] = ev
    meta["shots"] = dict(backend="AerSimulator ideal", shots=a.shots, **info)

    fake = getattr(fake_provider, a.fake)()
    noisy_sim = AerSimulator.from_backend(fake, seed_simulator=42)
    ev, info = run_estimator(noisy_sim, Q, theta, k, L, a.shots, "noisy", log)
    evs["noisy"] = ev
    meta["noisy"] = dict(backend=f"AerSimulator + modelo de ruido de {fake.name}", shots=a.shots, **info)

    if a.reuse_hw and not a.hardware:
        prev = pd.read_csv(os.path.join(OUT, f"per_sample_{tag}.csv"))
        old_meta = json.load(open(os.path.join(OUT, f"meta_{tag}.json"), encoding="utf-8"))
        evs["hardware"] = prev["ev_hardware"].values
        meta["hardware"] = old_meta["hardware"]
        assert np.array_equal(np.where(prev.en_subconjunto)[0], sub), "el subconjunto no coincide"
        log(f"  [hardware] reutilizado: job {meta['hardware']['job_id']} en {meta['hardware']['backend']}")

    if a.hardware:
        from qiskit_ibm_runtime import QiskitRuntimeService
        service = QiskitRuntimeService()     # cuenta guardada localmente; sin token en el codigo
        backend = (service.backend(a.backend) if a.backend else
                   service.least_busy(operational=True, simulator=False, min_num_qubits=k))
        log(f"  [hardware] backend: {backend.name}")
        ev_sub, info = run_estimator(backend, Q[sub], theta, k, L, a.shots, "hardware", log,
                                     runtime=True)
        ev_hw = np.full(len(y), np.nan)
        ev_hw[sub] = ev_sub
        evs["hardware"] = ev_hw
        meta["hardware"] = dict(backend=backend.name, shots=a.shots,
                                date_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                mitigacion="configuracion por defecto de EstimatorV2 (qiskit-ibm-runtime 0.52): 16 aleatorizaciones de twirling + circuitos de calibracion de lectura", **info)

    # ---- tablas -------------------------------------------------------------
    per_sample = pd.DataFrame({"idx_test": np.arange(len(y)), "y": y, "en_subconjunto": np.isin(np.arange(len(y)), sub)})
    for c, ev in evs.items():
        per_sample[f"ev_{c}"] = ev
        per_sample[f"p_{c}"] = 1 / (1 + np.exp(-(A * ev + B)))
    per_sample.to_csv(os.path.join(OUT, f"per_sample_{tag}.csv"), index=False)

    rows = []
    for scope, mask in [("prueba completa", np.ones(len(y), bool)), ("subconjunto hardware", np.isin(np.arange(len(y)), sub))]:
        for c in evs:
            ev = per_sample[f"ev_{c}"].values[mask]
            if np.isnan(ev).any():
                continue
            p = per_sample[f"p_{c}"].values[mask]
            m = compute_metrics(y[mask], p)
            same = ((p >= 0.5) == (per_sample["p_exact"].values[mask] >= 0.5)).mean()
            rows.append(dict(Alcance=scope, Condicion=c, Backend=meta[c]["backend"], n=int(mask.sum()),
                             MCC=m["MCC"], F1=m["F1"], Recall=m["Recall"], AUC=m["AUC"],
                             MAE_Z=float(np.abs(ev - per_sample["ev_exact"].values[mask]).mean()),
                             Concordancia=same))
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(OUT, f"summary_{tag}.csv"), index=False)
    with open(os.path.join(OUT, f"meta_{tag}.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False, default=str)
    log("\n" + table.to_string(index=False))

    # ---- figura ---------------------------------------------------------------
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(3.4, 3.0))
    sty = {"shots": ("o", "#1f78b4"), "noisy": ("s", "#e31a1c"), "hardware": ("^", "#33a02c")}
    for c in [c for c in evs if c != "exact"]:
        m = ~np.isnan(per_sample[f"ev_{c}"])
        ax.scatter(ev_exact[m], per_sample[f"ev_{c}"][m], s=10, alpha=0.7, marker=sty[c][0],
                   color=sty[c][1], label={"shots": f"Aer ideal, {a.shots} shots",
                                           "noisy": f"Aer + ruido {fake.name}",
                                           "hardware": f"Hardware {meta.get('hardware', {}).get('backend', '')}"}[c])
    lim = [min(ev_exact.min(), -0.1) - 0.05, max(ev_exact.max(), 0.1) + 0.05]
    ax.plot(lim, lim, "k--", lw=0.7)
    ax.set_xlabel("⟨Z₀⟩ simulador exacto")
    ax.set_ylabel("⟨Z₀⟩ estimado")
    ax.legend(fontsize=6.5, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(ROOT, "figures", f"fig7_noise_hw.{ext}"), dpi=300, bbox_inches="tight")


if __name__ == "__main__":
    main()
