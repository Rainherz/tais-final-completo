"""Prototipo de referencia (NO es el codigo final del trabajo).

Clasificador hibrido clasico-cuantico con Qiskit para prediccion de defectos de
software (NASA MDP, version limpia D''), comparado con modelos clasicos.
Sirve para que el agente vea un pipeline que ya funciona: carga de datos,
preprocesamiento por fold sin fuga, circuito, entrenamiento y metricas.

Diferencias con lo que pide el plan para la version final:
- Aqui el entrenamiento es un bucle Adam manual con numpy; en la version final
  se usa EstimatorQNN + TorchConnector + PyTorch.
- Aqui no hay MLP clasico; en la version final debe haber un MLP en PyTorch con
  la MISMA perdida ponderada que el hibrido.
- Aqui hay 1 semilla y no se guardan CSV ni graficos.

Uso:  python proto_qiskit.py CM1 PC1 KC1     (los .arff se descargan solos)
"""
import sys, time, os, urllib.request, warnings
import numpy as np, pandas as pd
from scipy.io import arff
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (f1_score, matthews_corrcoef, roc_auc_score,
                             balanced_accuracy_score, recall_score)
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector
from qiskit.circuit.library import real_amplitudes
from qiskit.quantum_info import SparsePauliOp
from qiskit_machine_learning.neural_networks import EstimatorQNN
warnings.filterwarnings("ignore")

NQ = 4          # qubits = componentes PCA
REPS = 2        # capas del ansatz
EPOCHS = int(os.environ.get("EPOCHS", 15))
BATCH, LR, SEED = 32, 0.05, 42
URL = "https://raw.githubusercontent.com/klainfo/NASADefectDataset/master/CleanedData/MDP/D%27%27/{}.arff"


def load(name):
    path = f"{name}.arff"
    if not os.path.exists(path):
        urllib.request.urlretrieve(URL.format(name), path)
    d, _ = arff.loadarff(path)
    df = pd.DataFrame(d)
    y = df.iloc[:, -1].apply(lambda v: v.decode() if isinstance(v, bytes) else str(v))
    y = y.isin(["Y", "true", "yes"]).astype(int).values
    X = df.iloc[:, :-1].astype(float).values
    return np.log1p(np.clip(X, 0, None)), y      # log1p: metricas muy asimetricas


def build_qnn():
    """Codificacion por angulos (RY) + ansatz RealAmplitudes; se mide <Z> del qubit 0."""
    x = ParameterVector("x", NQ)
    qc = QuantumCircuit(NQ)
    for i in range(NQ):
        qc.ry(x[i], i)
    ansatz = real_amplitudes(NQ, reps=REPS)
    qc.compose(ansatz, inplace=True)
    obs = SparsePauliOp("I" * (NQ - 1) + "Z")    # Z sobre el qubit 0 (orden little-endian)
    return EstimatorQNN(circuit=qc, input_params=list(x),
                        weight_params=list(ansatz.parameters), observables=obs)


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


def train_hybrid(Xtr, ytr, rng):
    qnn = build_qnn()
    w = rng.normal(0, 0.1, qnn.num_weights)      # pesos cuanticos pequenos al inicio
    a, b = 1.0, 0.0                              # capa clasica de salida
    pos_w = (ytr == 0).sum() / max((ytr == 1).sum(), 1)   # compensa el desbalance
    m = np.zeros(len(w) + 2); v = np.zeros_like(m); t = 0
    for _ in range(EPOCHS):
        idx = rng.permutation(len(ytr))
        for bidx in np.array_split(idx, max(len(idx) // BATCH, 1)):
            xb, yb = Xtr[bidx], ytr[bidx]
            q = qnn.forward(xb, w)[:, 0]
            _, dq = qnn.backward(xb, w)
            dq = dq[:, 0, :]
            p = sigmoid(a * q + b)
            sw = np.where(yb == 1, pos_w, 1.0)
            g = sw * (p - yb) / sw.sum()                 # derivada de la BCE ponderada
            grad = np.concatenate([(g * a) @ dq, [g @ q, g.sum()]])
            t += 1                                        # Adam
            m = 0.9 * m + 0.1 * grad
            v = 0.999 * v + 0.001 * grad ** 2
            step = LR * (m / (1 - 0.9 ** t)) / (np.sqrt(v / (1 - 0.999 ** t)) + 1e-8)
            w -= step[:-2]; a -= step[-2]; b -= step[-1]
    predict = lambda X: sigmoid(a * qnn.forward(X, w)[:, 0] + b)
    return predict, qnn.num_weights + 2


def metrics(y, p):
    yh = (p >= 0.5).astype(int)
    return dict(MCC=matthews_corrcoef(y, yh), F1=f1_score(y, yh), AUC=roc_auc_score(y, p),
                Recall=recall_score(y, yh), BalAcc=balanced_accuracy_score(y, yh))


def run(name):
    X, y = load(name)
    print(f"\n=== {name}: {X.shape[0]} modulos, {X.shape[1]} metricas, "
          f"defectuosos={y.mean():.1%}, epocas={EPOCHS} ===", flush=True)
    res = {k: [] for k in ["Hibrido-Qiskit", "LogReg-PCA4", "RF-todas"]}
    secs = dict.fromkeys(res, 0.0)
    rng = np.random.default_rng(SEED)
    for f, (tr, te) in enumerate(StratifiedKFold(5, shuffle=True, random_state=SEED).split(X, y)):
        # todo el preprocesamiento se ajusta SOLO con el fold de entrenamiento
        sc = StandardScaler().fit(X[tr])
        pca = PCA(NQ, random_state=SEED).fit(sc.transform(X[tr]))
        Ztr, Zte = pca.transform(sc.transform(X[tr])), pca.transform(sc.transform(X[te]))
        mm = MinMaxScaler((0, np.pi)).fit(Ztr)
        Qtr, Qte = mm.transform(Ztr), np.clip(mm.transform(Zte), 0, np.pi)

        t0 = time.time(); predict, nparams = train_hybrid(Qtr, y[tr], rng)
        res["Hibrido-Qiskit"].append(metrics(y[te], predict(Qte)))
        secs["Hibrido-Qiskit"] += time.time() - t0
        for k, mdl, A, B in [
            ("LogReg-PCA4", LogisticRegression(class_weight="balanced"), Ztr, Zte),
            ("RF-todas", RandomForestClassifier(300, class_weight="balanced", random_state=SEED), X[tr], X[te]),
        ]:
            t0 = time.time(); mdl.fit(A, y[tr])
            res[k].append(metrics(y[te], mdl.predict_proba(B)[:, 1]))
            secs[k] += time.time() - t0
        print(f"  fold {f + 1}/5 listo ({secs['Hibrido-Qiskit']:.0f} s acumulados del hibrido)", flush=True)
    print(f"  parametros entrenables del hibrido: {nparams}")
    table = {k: {m: f"{np.mean([r[m] for r in v]):.3f}±{np.std([r[m] for r in v]):.3f}" for m in v[0]}
                | {"tiempo(s)": f"{secs[k]:.1f}"} for k, v in res.items()}
    print(pd.DataFrame(table).T.to_string())


if __name__ == "__main__":
    for n in (sys.argv[1:] or ["CM1"]):
        run(n)
