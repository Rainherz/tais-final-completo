"""Contenido del articulo. Las cifras de resultados se calculan desde results/."""
from __future__ import annotations

import glob
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "snapshot")
FIG = os.path.join(ROOT, "figures")
RES = os.path.join(ROOT, "results")

FIG_ORDER = ["pipeline", "circuit", "demo", "bars", "bars_f1", "folds", "loss", "ablation", "qgrad", "noise"]
TAB_ORDER = ["lit", "practices", "data", "hyper", "codemetrics", "main", "stats", "ablation", "cost",
             "noise", "fw", "criteria", "rq4"]

# --------------------------------------------------------------------------- #
# RQ4 (Qiskit vs Cirq). Cifras FINALES tomadas de framework_comparison.md
# (python -m src.compare_frameworks, 15/12/2026). Para actualizar, editar SOLO este bloque.
# --------------------------------------------------------------------------- #
RQ4 = dict(
    max_dz="1.2 × 10<sup>−15</sup>", n_inputs=200, n_configs=5,  # max |Δ| en ⟨Z0⟩ y en el gradiente
    loc_qiskit=32, loc_cirq=79,                     # lineas de la capa cuantica (sin comentarios/docstrings/blancos)
    ms_qiskit=1078.8, ms_cirq_sample=2891.0, ms_cirq_batch=41.0,  # forward+backward, lote 32, k=4, L=2, 1 hilo
    cirq_version="cirq-core 1.7.0 y SymPy 1.14.0",
    cv_cirq=None,                                   # se calcula abajo desde snapshot/results/raw_cirq/
)


MODEL = {"H": "Híbrido", "M": "MLP", "LR": "RegLog", "RF": "RF", "H-noEnt": "Híbrido sin CNOT"}


# --------------------------------------------------------------------------- #
# Datos
# --------------------------------------------------------------------------- #
def raw(prefix):
    fs = glob.glob(os.path.join(RES, "raw", f"{prefix}_*.csv"))
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)


def ms(s, d=2):
    return f"{s.mean():.{d}f} ± {s.std(ddof=1):.{d}f}"


def cirq_cv():
    """Validacion cruzada del hibrido con QUANTUM_BACKEND=cirq (carpeta aparte para no mezclar con raw/)."""
    out = {}
    for ds in ["CM1", "PC1", "KC1"]:
        df = pd.read_csv(os.path.join(RES, "raw_cirq", f"main_{ds}_k4_L2_s42_cirq.csv"))
        h = df[df.model == "H"]
        out[ds] = dict(MCC=ms(h.MCC), F1=ms(h.F1), AUC=ms(h.AUC), n=len(h), secs=h.train_secs.sum())
    return out


RQ4["cv_cirq"] = cirq_cv()


def load_all():
    import sys
    sys.path.insert(0, ROOT)
    from src.evaluate import stats_tests
    main = raw("main")
    seeds = raw("seeds")
    abl = raw("ablation")
    cm1_15 = pd.concat([main[main.dataset == "CM1"], seeds], ignore_index=True)
    st5 = stats_tests(main)
    st15 = stats_tests(cm1_15)
    tag = "KC1_k4_L2_s42_f0"
    noise = pd.read_csv(os.path.join(RES, "noise_hw", f"summary_{tag}.csv"))
    meta = json.load(open(os.path.join(RES, "noise_hw", f"meta_{tag}.json"), encoding="utf-8"))
    cc = pd.read_csv(os.path.join(RES, "tables", "cost_clean.csv"))
    c42 = cc[(cc.k == 4) & (cc.L == 2)].set_index(["dataset", "model"]).train_secs_15ep
    ratios = [c42[(d, "H")] / c42[(d, "M")] for d in ["CM1", "PC1", "KC1"]]
    slow = f"entre {round(min(ratios), -2):,.0f} y {round(max(ratios), -2):,.0f} veces".replace(",", " ")
    return dict(main=main, seeds=seeds, abl=abl, cm1_15=cm1_15, st5=st5, st15=st15,
                noise=noise, meta=meta, slow=slow)


def M(df, ds, model, met):
    return df[(df.dataset == ds) & (df.model == model)][met].mean()


# --------------------------------------------------------------------------- #
def build(b):
    R = load_all()
    main, st5, st15, abl, noise, meta = (R[k] for k in ["main", "st5", "st15", "abl", "noise", "meta"])
    DS = ["CM1", "PC1", "KC1"]

    # ---------------- portada --------------------------------------------------
    b.title("Inteligencia artificial híbrida clásico-cuántica para la clasificación de defectos de "
            "software: evaluación empírica y comparación de frameworks")
    aff = ["Escuela Profesional de Ingeniería de Sistemas",
           "Facultad de Ingeniería de Producción y Servicios",
           "Universidad Nacional de San Agustín de Arequipa",
           "Arequipa, Perú"]
    b.authors([("James Seus Cordova Sellerico", aff + ["jcordovas@unsa.edu.pe"]),
               ("Ivan Rodrigo Huayhua Mayta", aff + ["ihuayhuam@unsa.edu.pe"]),
               ("Cristian Roberto Salhua Apfata", aff + ["csalhuaa@unsa.edu.pe"]),
               ("Frank’s Javier Vilca Quispe", aff + ["fvilcaqui@unsa.edu.pe"])])

    h = lambda ds, m, met: M(main, ds, m, met)
    b.abstract(
        "Predecir qué módulos de un programa tienen más probabilidad de contener defectos permite concentrar "
        "allí las pruebas. Este trabajo evalúa, con una postura escéptica, si un clasificador híbrido "
        "clásico-cuántico sirve para esa tarea y cuánto esfuerzo exige construirlo. El modelo reduce las métricas "
        "del código a cuatro valores con análisis de componentes principales (PCA), los codifica en un circuito "
        "de cuatro qubits y se entrena de extremo a extremo con Qiskit y PyTorch. Se probó en tres conjuntos "
        "limpios de la NASA (CM1, PC1 y KC1) con validación cruzada de cinco folds. Su coeficiente de "
        f"correlación de Matthews (MCC) fue {h('CM1','H','MCC'):.2f}, {h('PC1','H','MCC'):.2f} y "
        f"{h('KC1','H','MCC'):.2f}: parecido al de un perceptrón multicapa y una regresión logística con la "
        "misma entrada, e inferior al de un Random Forest en PC1 y KC1. Entrenarlo fue "
        f"{R['slow']} más lento que entrenar el perceptrón. En el procesador cuántico ibm_fez de IBM, las "
        "predicciones coincidieron con las del simulador en el "
        f"{noise[(noise.Condicion=='hardware')].Concordancia.iloc[0]*100:.0f} % de 50 muestras. El mismo modelo "
        "se reimplementó en Cirq, siguiendo el capítulo 15 de *Quantum Software Engineering*. Ambas versiones "
        "son numéricamente equivalentes y rinden igual, pero la capa cuántica en Cirq ocupó "
        f"{RQ4['loc_cirq']} líneas frente a {RQ4['loc_qiskit']} y exigió programar a mano el puente con "
        "PyTorch y el gradiente. Una aplicación de demostración estima la probabilidad de defecto de una "
        "función C/C++. Con pocos qubits, el modelo híbrido es viable, pero no supera a las alternativas "
        "clásicas simples.")
    b.keywords("predicción de defectos de software, aprendizaje automático cuántico, circuitos cuánticos "
               "parametrizados, redes neuronales híbridas, Qiskit, Cirq, ingeniería de software cuántico")

    # ---------------- I. Introduccion -------------------------------------------
    b.h1("Introducción")
    b.p("Corregir un defecto cuesta más cuanto más tarde se descubre en el ciclo de vida, y los recursos de "
        "aseguramiento de la calidad nunca alcanzan para revisar todo el código con la misma profundidad. "
        "\nLa predicción de defectos de software (*software defect prediction*, SDP) aborda este problema con "
        "modelos que estiman, a partir de métricas del código, qué módulos tienen más probabilidad de contener "
        "fallos, de modo que las pruebas y las revisiones se concentren en ellos [@menzies2007]. "
        "Después de dos décadas de estudios, se sabe que muchos clasificadores obtienen resultados parecidos y "
        "que la calidad de los datos pesa tanto como la elección del algoritmo [@lessmann2008;@shepperd2013].")
    b.p("La idea de computar con sistemas cuánticos se remonta a Feynman, quien argumentó que simular de "
        "forma eficiente la física cuántica exige una computadora construida con elementos cuánticos "
        "[@feynman1982]. Cuatro décadas después, la computación cuántica ha pasado de la teoría a dispositivos accesibles en la nube, "
        "todavía ruidosos y de escala intermedia (NISQ, del inglés *noisy intermediate-scale quantum*) [@preskill2018].\nEl aprendizaje automático cuántico "
        "(QML) propone usar circuitos cuánticos parametrizados como modelos entrenables "
        "[@mitarai2018;@cerezo2021] y frameworks como Qiskit Machine Learning permiten conectarlos a "
        "bibliotecas de *deep learning* como PyTorch [@sahin2025;@paszke2019]. El capítulo 15 del libro "
        "*Quantum Software Engineering* [@serrano2022] sirve de referencia para este trabajo.\nEse capítulo compara "
        "Qiskit (con PyTorch) y Cirq (con TensorFlow Quantum) desde la perspectiva de un ingeniero de *deep "
        "learning* clásico que implementa una red generativa adversarial (GAN) y una red convolucional híbridas, y evalúa la legibilidad, "
        "la expresividad, el esfuerzo y la documentación de ambos para medir la curva de aprendizaje que "
        "enfrenta ese ingeniero [@ferreira2022].")
    b.p("La aplicación de QML a la SDP es muy reciente. Los pocos estudios disponibles comparan una máquina de "
        "vectores de soporte con *kernel* cuántico (QSVC) y un clasificador variacional cuántico (VQC) con modelos "
        "clásicos, como la máquina de vectores de soporte clásica (SVC), y reportan resultados mixtos y costos de "
        "cómputo muy altos [@nadim2024;@nadim2025].\nOtros trabajos usan hardware cuántico solo "
        "para seleccionar características [@mandal2024]. No se encontró ningún estudio que evalúe una red "
        "híbrida integrada en un framework de *deep learning*, con una comparación controlada (misma entrada "
        "y tamaño similar) frente a redes clásicas y con una verificación en hardware cuántico de compuertas.")
    b.p("Este trabajo cubre esa brecha con una postura deliberadamente escéptica: el objetivo no es demostrar "
        "una ventaja cuántica, sino medir con honestidad si un modelo híbrido con pocos qubits alcanza un "
        "desempeño comparable al clásico, a qué costo y con qué esfuerzo de ingeniería, siguiendo las "
        "recomendaciones recientes sobre cómo comparar modelos de QML [@bowles2024]. Se plantean cuatro "
        "preguntas de investigación:")
    b.bullets([
        "**RQ1 (desempeño):** con el mismo preprocesamiento, el mismo número de características y una cantidad "
        "de parámetros similar, ¿el clasificador híbrido logra un desempeño comparable al de un perceptrón "
        "multicapa (MLP) y una regresión logística? ¿Qué tan lejos queda de un Random Forest?",
        "**RQ2 (configuración):** ¿cómo cambia el desempeño al variar el número de qubits y de capas del circuito?",
        "**RQ3 (costo y ruido):** ¿cuál es el costo de entrenamiento e inferencia y cuánto se degrada la "
        "predicción con shots finitos, con ruido simulado y en un procesador cuántico real?",
        "**RQ4 (ingeniería):** ¿qué esfuerzo implica para un desarrollador clásico construir este modelo y "
        "cómo se comparan Qiskit y Cirq al implementar el mismo clasificador, con los criterios del capítulo "
        "de referencia?"])
    b.p("Las contribuciones son las siguientes:")
    b.bullets([
        "Una propuesta metodológica reproducible para evaluar clasificadores híbridos en SDP, sin fuga de datos y con líneas base equivalentes.",
        "Una evaluación empírica en tres conjuntos NASA MDP limpios, con ablación de la arquitectura del circuito.",
        "Una medición del efecto del ruido, que incluye la ejecución en un procesador IBM real.",
        "Una comparación de Qiskit y Cirq sobre el mismo modelo, que replica los criterios del capítulo de referencia y los complementa con medidas objetivas (equivalencia numérica, líneas de código y tiempo).",
        "Una aplicación de demostración que analiza funciones C/C++, junto con una bitácora de las dificultades de ingeniería."])
    b.p("La Sección II resume el marco teórico, la III revisa la literatura, la IV describe la propuesta, la V "
        "presenta los resultados, la VI los discute, la VII analiza las amenazas a la validez y la VIII "
        "concluye.")

    # ---------------- II. Marco teorico -----------------------------------------
    b.h1("Marco teórico")
    b.h2("Predicción de defectos y métricas estáticas")
    b.p("La SDP se formula como una clasificación binaria: cada módulo (función, archivo o clase) se describe "
        "con métricas y se etiqueta como defectuoso o no. Las métricas estáticas más usadas son las líneas de "
        "código (LOC), la complejidad ciclomática de McCabe, que cuenta los caminos independientes del grafo "
        "de control [@mccabe1976], y las medidas de Halstead, derivadas del número de operadores y operandos, "
        "como el volumen, la dificultad y el esfuerzo [@halstead1977]. \nEstas métricas están muy correlacionadas "
        "entre sí y tienen distribuciones muy asimétricas, por lo que es habitual aplicarles una transformación "
        "logarítmica y reducir su dimensión con análisis de componentes principales (PCA) [@menzies2007]. Los datos suelen estar desbalanceados: los módulos defectuosos son entre "
        "el 8 % y el 25 % del total en los conjuntos usados aquí. \nPor ello la exactitud (*accuracy*) es "
        "engañosa y se prefieren el coeficiente de correlación de Matthews (MCC), el F1 de la clase "
        "defectuosa, el área bajo la curva característica operativa del receptor (ROC), conocida como AUC, y el *recall* [@chicco2020].")
    b.p("Con TP, TN, FP y FN como los verdaderos positivos, verdaderos negativos, falsos positivos y falsos "
        "negativos (la clase positiva es el módulo defectuoso), el MCC resume las cuatro celdas de la matriz de confusión y vale 0 para un clasificador "
        "que no aporta información y 1 para uno perfecto:")
    b.eq("MCC = (TP·TN − FP·FN) / √(A·B·C·D)", 1)
    b.p("donde A = TP + FP, B = TP + FN, C = TN + FP y D = TN + FN son los totales de filas y columnas de la "
        "matriz de confusión.")
    b.p("A diferencia de la exactitud, el MCC solo es alto si el modelo acierta en ambas clases. El F1 de la "
        "clase defectuosa es la media armónica de la precisión TP/(TP+FP) y el *recall* TP/(TP+FN); el "
        "*recall* es especialmente relevante en aseguramiento de la calidad, porque un módulo defectuoso no "
        "detectado llega a producción, mientras que un falso positivo solo cuesta una revisión adicional. "
        "\nLa *balanced accuracy* es el promedio del *recall* de ambas clases y el AUC mide la capacidad de "
        "ordenar los módulos por riesgo con independencia del umbral. Para manejar el desbalance hay dos "
        "familias de técnicas: remuestrear los datos (por ejemplo, la creación de ejemplos sintéticos con SMOTE, *synthetic minority over-sampling technique*) o ponderar la pérdida por clase. "
        "\nEl remuestreo debe aplicarse solo dentro del conjunto de entrenamiento; si se aplica antes de dividir "
        "los datos, las instancias sintéticas contaminan la evaluación y los resultados se inflan. Este trabajo "
        "usa la ponderación, que no altera los datos y se aplica igual a modelos clásicos y cuánticos.")
    b.p("La SDP se estudia en varios escenarios. En la predicción *intra-proyecto* el modelo se entrena y "
        "evalúa con módulos del mismo proyecto, normalmente mediante validación cruzada; es el escenario de "
        "este trabajo. En la predicción *entre proyectos* se entrena con un proyecto y se aplica a otro, lo "
        "que exige alinear distribuciones de métricas distintas. \nEn la predicción *justo a tiempo* la unidad "
        "es el *commit* y las características describen el cambio (tamaño, autor, archivos tocados). Los "
        "conjuntos NASA MDP pertenecen al primer escenario y son los más usados en la literatura, lo que "
        "facilita la comparación, pero también han recibido críticas por problemas de calidad, como "
        "instancias duplicadas o inconsistentes [@shepperd2013]; por ello se usa la versión depurada D''. "
        "\nEn comparaciones amplias, los clasificadores sencillos bien configurados suelen rendir de forma "
        "parecida a los más complejos [@lessmann2008], de modo que cualquier modelo nuevo debe compararse "
        "contra líneas base clásicas sólidas.")

    b.h2("Fundamentos de computación cuántica")
    b.p("El qubit es la unidad de información cuántica. Su estado es una superposición "
        "|ψ⟩ = α|0⟩ + β|1⟩, con amplitudes complejas que cumplen |α|<sup>2</sup> + |β|<sup>2</sup> = 1; "
        "al medirlo se obtiene 0 con probabilidad |α|<sup>2</sup> y 1 con probabilidad |β|<sup>2</sup> "
        "[@nielsen2010]. Un registro de *n* qubits se describe con 2<sup>n</sup> amplitudes, y las compuertas "
        "cuánticas son transformaciones unitarias sobre ese estado. \nLas rotaciones de un qubit, como "
        "R<sub>Y</sub>(θ), cambian las amplitudes según un ángulo continuo; las compuertas de dos qubits, como "
        "la compuerta NOT controlada (CNOT), generan entrelazamiento, es decir, correlaciones que no pueden describirse qubit por qubit. "
        "La salida de un circuito se estima repitiendo la ejecución (*shots*) y promediando, por ejemplo, el "
        "valor esperado ⟨Z⟩ ∈ [−1, 1] de un observable de Pauli. \nLos procesadores cuánticos (QPU, *quantum processing units*) actuales tienen errores de "
        "compuerta, de lectura y de decoherencia que limitan la profundidad útil de los circuitos: es la era "
        "NISQ [@preskill2018].")
    b.p("La rotación R<sub>Y</sub>(θ) gira el estado del qubit un ángulo θ. La CNOT invierte el qubit objetivo "
        "cuando el de control vale 1, y es la compuerta que crea el entrelazamiento. Aplicada a |0⟩, "
        "R<sub>Y</sub>(θ) produce cos(θ/2)|0⟩ + sin(θ/2)|1⟩, cuyo valor esperado de Z es cos θ. Así, una "
        "característica escalada a [0, π] se convierte en un estado que va de |0⟩ (⟨Z⟩ = 1) a |1⟩ (⟨Z⟩ = −1). "
        "La CNOT no tiene parámetros, pero hace que la medición de un solo qubit dependa de todas las entradas.")
    b.p("Dos aspectos de la medición son importantes para este trabajo. Primero, el valor esperado se estima "
        "con un número finito de *shots* N, de modo que su error estadístico es del orden de 1/√N: con 1 024 "
        "shots, unas tres centésimas en ⟨Z⟩ ∈ [−1, 1]. \nSegundo, el ruido del hardware tiene varias fuentes: "
        "errores de las compuertas de uno y dos qubits (estas últimas, como la CZ o la CNOT, son las más "
        "ruidosas), errores de lectura que confunden 0 y 1, y decoherencia, que degrada el estado con el "
        "tiempo. \nLas plataformas actuales aplican técnicas de mitigación que no corrigen los errores pero "
        "reducen su sesgo en el valor esperado, como la aleatorización de compuertas (*twirling*), que "
        "convierte el ruido coherente en ruido estocástico más fácil de promediar, y la calibración de la "
        "lectura. Un circuito no se ejecuta tal cual: se *transpila* a las compuertas nativas del procesador "
        "y a su conectividad, lo que agrega compuertas y profundidad.")

    b.h2("Circuitos parametrizados y clasificadores variacionales")
    b.p("Un clasificador variacional (o red neuronal cuántica, QNN) combina tres partes [@schuld2021book]. Primero, un "
        "*mapa de codificación* carga el vector clásico x en un estado cuántico; en la codificación por ángulos "
        "cada característica se usa como ángulo de una rotación, R<sub>Y</sub>(x<sub>i</sub>) sobre el qubit "
        "*i*. \nSegundo, un *ansatz* U(θ), formado por capas alternadas de rotaciones entrenables y compuertas "
        "entrelazadoras. Tercero, la *medición* de un observable O. La salida del modelo, f(x; θ), es el valor "
        "esperado de ese observable después de codificar la entrada y aplicar el ansatz (véase el circuito de la "
        "{fig:circuit}).")
    b.p("Los parámetros θ se ajustan con un optimizador clásico. El gradiente se obtiene con la regla de "
        "desplazamiento de parámetros (*parameter shift*), que es exacta para rotaciones y puede ejecutarse en "
        "hardware [@mitarai2018;@schuld2019psr]:")
    b.eq("∂f/∂θ<sub>j</sub> = ½ [ f(θ<sub>j</sub> + π/2) − f(θ<sub>j</sub> − π/2) ]", 2)
    b.p("El precio es evaluar dos circuitos por parámetro y por ejemplo, lo que determina el costo de "
        "entrenamiento analizado en la Sección V. La expresividad del modelo depende fuertemente de la "
        "codificación: con una sola codificación por ángulos, la salida es una serie de Fourier de frecuencias "
        "bajas en las entradas [@schuld2021encoding].")
    b.p("Hay varias estrategias de codificación con distintos compromisos [@schuld2021book]. La codificación "
        "en la base representa cada dato binario como un estado |0⟩ o |1⟩ y es poco eficiente para datos "
        "continuos. La codificación en amplitudes guarda un vector de dimensión 2<sup>n</sup> en las "
        "amplitudes de *n* qubits, lo que es compacto, pero prepararla requiere circuitos de profundidad que "
        "crece con la dimensión. \nLa codificación por ángulos usa un qubit por característica y una sola "
        "rotación, por lo que es la más barata y la más usada en hardware NISQ, aunque exige reducir la "
        "dimensión de los datos al número de qubits disponibles. \nUna alternativa a los clasificadores "
        "variacionales son los métodos de *kernel* cuántico, que usan el circuito solo para calcular "
        "similitudes entre pares de ejemplos y entrenan después una máquina de vectores de soporte clásica "
        "[@havlicek2019]. Los kernels evitan la optimización de parámetros cuánticos, pero su costo crece con "
        "el cuadrado del número de ejemplos, lo que explica los tiempos de entrenamiento reportados en SDP "
        "[@nadim2024].")

    b.h2("Modelos híbridos e integración con frameworks de deep learning")
    b.p("Un modelo híbrido inserta el circuito como una capa más dentro de una red clásica. Mari *et al.* "
        "propusieron los *dressed quantum circuits*, en los que capas clásicas preparan la entrada y "
        "postprocesan la salida del circuito [@mari2020]. Para entrenar todo junto, el framework cuántico debe "
        "exponer el circuito como una función diferenciable. \nEn Qiskit Machine Learning esto se logra con "
        "*EstimatorQNN*, que evalúa los valores esperados y sus gradientes, y con *TorchConnector*, que lo "
        "convierte en un módulo de PyTorch compatible con *autograd* [@sahin2025]. PennyLane ofrece una "
        "integración equivalente [@bergholm2018], y Cirq [@cirq2020] se integra con TensorFlow mediante "
        "TensorFlow Quantum, cuya capa *PQC* (*parameterized quantum circuit*, circuito cuántico parametrizado) cumple el mismo papel [@broughton2020].\nEl capítulo de referencia "
        "comparó Qiskit con PyTorch frente a Cirq con TensorFlow Quantum en una GAN y una red convolucional "
        "híbridas. Concluyó que las abstracciones de Qiskit facilitan empezar y que el flujo de trabajo de "
        "PyTorch se transfiere sin fricción, que Cirq tiene una estructura más homogénea y legible, y que los "
        "cambios entre versiones de Qiskit pueden ser un obstáculo para los recién llegados [@ferreira2022]. "
        "\nEste trabajo usa Qiskit + PyTorch como implementación principal y Cirq + PyTorch como contraste.")
    b.p("En la versión 2 de Qiskit, la ejecución se organiza en *primitivos*: el *Sampler* devuelve "
        "distribuciones de resultados y el *Estimator* devuelve valores esperados de observables "
        "[@javadi2024]. El mismo código puede usar un simulador de vector de estado, el simulador Aer con o "
        "sin ruido, o un procesador real a través de Qiskit Runtime, cambiando solo el primitivo.\nEn el "
        "modelo híbrido, PyTorch aplica la regla de la cadena: si L es la pérdida y f(x; θ) la salida del "
        "circuito que alimenta la capa clásica con pesos a y b,")
    b.eq("∂L/∂θ<sub>j</sub> = (∂L/∂f) · a · ∂f/∂θ<sub>j</sub>", 3)
    b.p("donde ∂L/∂f la calcula PyTorch y ∂f/∂θ<sub>j</sub> la calcula Qiskit con la ecuación (2). El "
        "framework de *deep learning* no sabe que una de sus capas es un circuito cuántico.")

    b.h2("Limitaciones conocidas")
    b.p("Antes de enumerarlas conviene precisar qué significaría una ventaja. En aprendizaje automático "
        "cuántico se distinguen al menos tres: una ventaja computacional (resolver la tarea más rápido que "
        "cualquier algoritmo clásico), una ventaja de muestras (aprender con menos datos) y una ventaja "
        "práctica (obtener mejores predicciones con los recursos disponibles). \nLas dos primeras se han "
        "demostrado solo para problemas construidos a propósito o con datos que ya son cuánticos; para datos "
        "clásicos tabulares, como las métricas de código, la pregunta relevante es la tercera, y es la que "
        "este trabajo evalúa empíricamente [@schuld2021book;@cerezo2021].")
    b.p("Cuatro limitaciones condicionan cualquier expectativa de ventaja. (1) *Carga de datos:* codificar "
        "datos clásicos exige compuertas que crecen con la dimensión, por lo que con pocos qubits se necesita "
        "reducir la dimensión antes, perdiendo información. (2) *Barren plateaus:* en circuitos aleatorios "
        "profundos o anchos, el gradiente se anula exponencialmente con el número de qubits y el entrenamiento "
        "se estanca [@mcclean2018;@cerezo2021]. \n(3) *Ruido:* los errores de hardware sesgan y dispersan los "
        "valores esperados. (4) *Descuantización:* para varios problemas que parecían tener ventaja cuántica se "
        "encontraron algoritmos clásicos de eficiencia comparable [@tang2019]. Además, estudios de benchmarking "
        "a gran escala muestran que modelos clásicos simples suelen superar a los clasificadores cuánticos y "
        "que quitar el entrelazamiento a menudo no empeora el resultado [@bowles2024].")
    b.p("De estas limitaciones, los *barren plateaus* merecen una explicación adicional porque condicionan "
        "el diseño del circuito. McClean *et al.* mostraron que, si los parámetros iniciales hacen que el "
        "circuito se comporte como una transformación aleatoria, la varianza de cada derivada parcial decrece "
        "exponencialmente con el número de qubits, de modo que estimarla requeriría un número exponencial de "
        "shots [@mcclean2018]. \nEl efecto es más fuerte con observables globales y circuitos profundos, y se "
        "atenúa con observables locales, circuitos poco profundos e inicializaciones cercanas a la identidad "
        "[@cerezo2021]. Las tres medidas se aplican en este trabajo: se mide un solo qubit, el ansatz tiene una o "
        "dos repeticiones y los pesos se inicializan con desviación 0.1. La contrapartida es que un circuito "
        "así es fácil de simular clásicamente, lo que limita de entrada cualquier ventaja computacional.")

    # ---------------- III. Revision ----------------------------------------------
    b.h1("Revisión de literatura")
    b.h2("Contexto: ingeniería de software cuántico")
    b.p("La ingeniería de software cuántico estudia cómo aplicar principios de ingeniería al desarrollo de "
        "programas cuánticos y, en sentido inverso, cómo usar la computación cuántica para resolver problemas "
        "de la ingeniería de software [@serrano2022]. \nLas revisiones recientes organizan este segundo frente en "
        "tareas de optimización (selección de pruebas, priorización de casos, asignación de recursos), "
        "abordadas sobre todo con recocido cuántico, y tareas de aprendizaje (predicción de defectos, detección "
        "de vulnerabilidades, clasificación de código), abordadas con kernels y redes cuánticas "
        "[@zhao2025qbse;@mandal2025review]. \nAmbas revisiones coinciden en que los trabajos son exploratorios, "
        "usan casi siempre simuladores y rara vez comparan con líneas base clásicas cuidadosamente elegidas. "
        "El capítulo 15 del libro de referencia aporta la perspectiva complementaria, la del desarrollador que "
        "debe construir estos modelos con frameworks que todavía están madurando [@ferreira2022].")
    b.h2("Método de búsqueda")
    b.p("Se realizó una búsqueda sistemática ligera el 12 de diciembre de 2026, para el periodo 2018–2026. "
        "La fuente principal fue arXiv, consultada mediante su API pública para que la búsqueda sea "
        "reproducible, porque la mayoría de trabajos de QML en ingeniería de software aparece primero allí. "
        "\nSe complementó con búsquedas en Google Scholar y en las páginas de las editoriales para encontrar las "
        "versiones publicadas, y con *snowballing* hacia atrás desde los estudios principales y desde dos "
        "revisiones recientes [@zhao2025qbse;@mandal2025review].\nLa cadena fue: (\"quantum machine learning\" "
        "OR \"quantum neural network\" OR \"variational quantum\" OR \"quantum support vector\" OR \"quantum "
        "annealing\") AND (\"defect prediction\" OR \"bug prediction\" OR \"fault prediction\" OR "
        "\"vulnerability detection\"). \nSe incluyeron estudios primarios que aplican computación cuántica "
        "(simulada o real), o métodos inspirados en ella, a defectos, bugs o vulnerabilidades, además de "
        "estudios metodológicos sobre la comparación de QML con modelos clásicos. arXiv devolvió 6 resultados, "
        "de los que se excluyó 1 por no usar técnicas cuánticas; la búsqueda complementaria agregó 4, para un "
        "total de 9 estudios en la matriz de extracción (anexo 4). \nPara la RQ4 se hizo además una búsqueda "
        "dirigida de comparaciones de frameworks de software cuántico (\"Qiskit\" AND \"Cirq\" AND "
        "(comparison OR portability)). IEEE Xplore, ACM DL y Scopus no se consultaron directamente, lo que "
        "se reconoce como una limitación.")

    b.h2("Estudios relacionados")
    b.table("lit", "Estudios relacionados de computación cuántica aplicada a defectos, bugs y vulnerabilidades (sim.: simulado; QPSO: optimización por enjambre de partículas de inspiración cuántica)",
            ["Estudio", "Técnica", "Datos", "Hallazgo principal"],
            [[f"[@nadim2024] 2024", "QSVC, PQSVC, VQC (sim.)", "20 datasets de commits",
              "F1: QSVC 0.76, RF 0.73, VQC 0.55; QSVC >100 h"],
             [f"[@nadim2025] 2025", "QSVC, PQSVC (sim.)", "14 proyectos, 30 924 inst.",
              "Comparable a SVC solo en algunos casos; no escala"],
             [f"[@mandal2024] 2024", "Recocido D-Wave (QPU real)", "24 datasets AEEEM/JIRA/NASA",
              "Selección de características competitiva y rápida"],
             [f"[@anju2024] 2024", "QPSO + PCA (inspirado, clásico)", "Datasets de defectos",
              "Mejora con menos características"],
             [f"[@zhou2022] 2022", "QNN con embedding (sim.)", "Código vulnerable",
              "Accuracy media máx. 86.3 %"],
             [f"[@akter2023scs] 2023", "QNN (PennyLane) vs NN", "ClaMP",
              "QNN más lenta; sin ventaja clara"],
             [f"[@akter2023qnlp] 2023", "QLSTM (QNLP)", "Funciones C/C++",
              "Mejora reportada sin cifras en el resumen"],
             [f"[@bowles2024] 2024", "12 modelos QML (sim.)", "160 datasets",
              "Modelos clásicos simples superan a los cuánticos"],
             ["Este trabajo", "Red híbrida Qiskit+PyTorch; hardware IBM", "CM1, PC1, KC1 (D'')",
              "Ver Secciones V y VI"]],
            widths_cm=[1.3, 2.3, 2.3, 2.6], font_pt=6.5)
    b.p("El antecedente más directo es el de Nadim *et al.*, que compararon tres algoritmos de QML (QSVC, "
        "Pegasos-QSVC y VQC) con cinco clásicos en 20 conjuntos de defectos a "
        "nivel de *commit* [@nadim2024]. El QSVC obtuvo el mejor F1 medio (0.76, frente a 0.73 del Random "
        "Forest), pero el VQC quedó muy por debajo (0.55) y el QSVC tardó más de 100 horas en el conjunto más "
        "grande, de solo 682 instancias. \nEn un estudio posterior con 30 924 instancias, los mismos autores "
        "tuvieron que entrenar por bloques de 500 instancias y encontraron que el QSVC solo es comparable a un "
        "SVC en condiciones particulares [@nadim2025]. \nMandal *et al.* usaron un recocedor cuántico "
        "D-Wave real para seleccionar características en 24 conjuntos y obtuvieron un desempeño similar al de "
        "un solver clásico con menor tiempo de muestreo [@mandal2024]. Otros trabajos usan algoritmos "
        "*inspirados* en lo cuántico, como QPSO, que se ejecutan en computadoras clásicas y no deben "
        "confundirse con QML [@anju2024].")
    b.p("En la detección de vulnerabilidades, tarea cercana a la SDP, se han propuesto redes neuronales "
        "cuánticas con *embeddings* de código [@zhou2022], QNN implementadas en PennyLane [@akter2023scs] y "
        "redes de memoria a corto y largo plazo (LSTM) cuánticas [@akter2023qnlp]. Estos trabajos usan simuladores, y sus comparaciones con modelos "
        "clásicos no siempre controlan el tamaño del modelo ni el preprocesamiento.\nLas revisiones de "
        "ingeniería de software basada en lo cuántico identifican la SDP como un área prometedora, pero "
        "señalan la falta de evaluaciones rigurosas y de pruebas en hardware [@zhao2025qbse;@mandal2025review]. "
        "Por último, Zhao *et al.* estudiaron los bugs de los propios frameworks de QML y encontraron que "
        "muchos provienen de cambios de API e incompatibilidades entre versiones [@zhao2023bugs], lo que "
        "coincide con las observaciones del capítulo 15 [@ferreira2022].")

    b.h2("Comparaciones de frameworks de software cuántico")
    b.p("LaRose comparó cuatro plataformas de programación a nivel de compuertas (Forest, Qiskit, ProjectQ y "
        "el kit de Microsoft) en instalación, sintaxis, bibliotecas, acceso a hardware y rendimiento de sus "
        "simuladores [@larose2019]. \nSchönberger *et al.* implementaron tareas de aprendizaje por refuerzo y de "
        "optimización en Qiskit, PennyLane, TensorFlow Quantum y D-Wave Ocean y concluyeron que portar código "
        "entre frameworks cuesta poco, porque la parte específica de cada uno suele ocupar unos cientos de "
        "líneas [@schonberger2022]. \nEl capítulo 15 es la comparación más cercana a este trabajo: se centra en "
        "modelos híbridos de *deep learning*, adopta la perspectiva de un desarrollador clásico y estima en "
        "horas el esfuerzo de construir el circuito, el modelo y el entrenamiento (sus Tablas 15.1–15.3) "
        "[@ferreira2022]. \nNinguno de estos estudios compara los frameworks sobre un clasificador de defectos "
        "ni verifica que las dos implementaciones sean numéricamente equivalentes, condición necesaria para "
        "atribuir las diferencias al framework y no al modelo.")

    b.h2("Prácticas de evaluación en los estudios revisados")
    b.p("Además de los resultados, se analizó cómo evalúan los estudios, siguiendo los criterios de "
        "comparación justa de Bowles *et al.* [@bowles2024]: si la línea base clásica tiene un tamaño y una "
        "entrada equivalentes, si las métricas son adecuadas para datos desbalanceados, si se usa hardware "
        "real y si se reporta el costo (Tabla {tab:practices}).".replace("Tabla {tab:practices}", "{tab:practices}"))
    b.table("practices", "Prácticas de evaluación de los estudios primarios (ND: no se indica)",
            ["Estudio", "Base clásica equivalente", "Métricas para desbalance", "Hardware real", "Costo"],
            [["[@nadim2024]", "No", "F1, recall", "No", "Sí (tiempo)"],
             ["[@nadim2025]", "SVC (mismo tipo)", "F1, MCC, AUC", "ND", "Parcial"],
             ["[@mandal2024]", "Solver clásico", "F1", "Sí (D-Wave)", "Sí"],
             ["[@zhou2022]", "No", "Solo accuracy", "No", "ND"],
             ["[@akter2023scs]", "NN clásica", "F1, recall", "ND", "Sí"],
             ["Este trabajo", "Sí (MLP 13 vs 14 parám.)", "MCC, F1, AUC, recall", "Sí (IBM)", "Sí"]],
            widths_cm=[1.7, 2.0, 2.0, 1.5, 1.4], font_pt=6.5)
    b.p("Ningún estudio previo compara el modelo cuántico con una red clásica del mismo número de "
        "parámetros y la misma entrada. Esto importa porque, cuando el modelo cuántico recibe una "
        "representación reducida y el clásico todas las características (o al revés), la diferencia de "
        "desempeño mezcla el efecto del modelo con el de la información disponible. \nTambién es frecuente "
        "reportar solo la exactitud, que en datos desbalanceados puede ser alta aunque el modelo no detecte "
        "ningún defecto. Por último, solo un estudio usa hardware real y ninguno lo hace con un procesador "
        "de compuertas para clasificar.")

    b.h2("Síntesis y brecha")
    b.p("La literatura muestra tres patrones. Primero, la ventaja reportada aparece sobre todo con kernels "
        "cuánticos y en conjuntos pequeños, y es modesta. Segundo, los modelos variacionales, que son los "
        "que se integran en redes híbridas, rinden por debajo de los clásicos. Tercero, el costo computacional "
        "de la simulación es un obstáculo práctico recurrente. \nNinguno de los estudios revisados evalúa una "
        "red híbrida entrenada de extremo a extremo en un framework de *deep learning*, con una línea base "
        "clásica del mismo tamaño y la misma entrada, ni mide su comportamiento en un procesador cuántico de "
        "compuertas. Este trabajo aborda esa combinación.")

    # ---------------- IV. Propuesta ---------------------------------------------
    b.h1("Propuesta metodológica y caso práctico")
    b.p(f"La propuesta es un protocolo de evaluación, ilustrado en la {{fig:pipeline}}, que se aplica a un "
        "clasificador híbrido concreto. Su principio rector es la equivalencia: el modelo cuántico y sus "
        "comparaciones clásicas reciben la misma entrada, se entrenan con la misma pérdida y el mismo "
        "optimizador, y tienen una cantidad de parámetros similar, de modo que cualquier diferencia pueda "
        "atribuirse al componente cuántico y no al diseño del experimento [@bowles2024].")
    b.fig("pipeline", os.path.join(FIG, "fig1_pipeline.png"),
          "Pipeline del método. Todo transformador se ajusta solo con el fold de entrenamiento.", 8.4)

    b.h2("Datos")
    rows = []
    for ds in DS:
        g = main[(main.dataset == ds) & (main.model == "H") & (main.fold == 0)].iloc[0]
        n = int(g.n_train + g.n_test)
        rows.append(ds)
    import sys
    sys.path.insert(0, ROOT)
    from src.data import load_dataset
    drows = []
    for ds in DS:
        X, y, _ = load_dataset(ds)
        pv = main[(main.dataset == ds) & (main.model == "H")].pca_var.mean()
        drows.append([ds, f"{len(y)}", f"{X.shape[1]}", f"{int(y.sum())}", f"{100 * y.mean():.1f} %",
                      f"{100 * pv:.0f} %"])
    b.p("Se usaron tres conjuntos del repositorio NASA MDP en su versión limpia D'' de Shepperd *et al.* "
        "[@shepperd2013], que elimina instancias duplicadas e inconsistentes presentes en los datos originales "
        "y que, sin esa limpieza, inflan artificialmente el desempeño. Los archivos se obtuvieron del "
        "repositorio público que distribuye esa versión. \nCada instancia es un módulo descrito por métricas "
        f"de tamaño, de McCabe y de Halstead, con la etiqueta defectuoso/no defectuoso (Tabla "
        f"{roman_(b.T['data'])}). Se eligieron CM1, PC1 y KC1 porque cubren distintos tamaños y grados de "
        "desbalance con un costo de simulación manejable; JM1 (7 720 módulos) se descartó por su costo.\nLa "
        "última columna de la tabla indica la proporción de varianza que conservan las cuatro primeras "
        "componentes principales (media de los cinco folds): entre el 83 % y el 90 %, lo que confirma que las "
        "métricas están muy correlacionadas y que la reducción a cuatro dimensiones conserva la mayor parte de "
        "la información lineal, aunque no necesariamente la más útil para separar las clases.")
    b.table("data", "Conjuntos de datos (NASA MDP, versión D'')",
            ["Dataset", "Módulos", "Métricas", "Defect.", "% defect.", "Var. PCA-4"], drows,
            widths_cm=[1.4, 1.4, 1.4, 1.4, 1.4, 1.6])

    b.h2("Preprocesamiento sin fuga de datos")
    b.p("En cada fold, todas las transformaciones se ajustan únicamente con los datos de entrenamiento y "
        "después se aplican a los de prueba: (1) log(1 + x) sobre las métricas, por su asimetría; "
        "(2) estandarización a media cero y varianza uno; y (3) PCA a *k* componentes, con *k* igual al número "
        "de qubits (4 por defecto).\nSolo para el híbrido se añade (4) un escalado min-max al intervalo [0, π] para "
        "usar cada componente como ángulo, recortando al mismo intervalo los valores de prueba que caen fuera. "
        "El MLP y la regresión logística reciben las mismas *k* componentes estandarizadas. El Random Forest "
        "recibe todas las métricas transformadas, porque representa el techo clásico realista. No se usó "
        "sobremuestreo; el desbalance se compensa con una pérdida ponderada.")

    b.h2("Arquitectura del clasificador híbrido")
    b.p(f"El circuito (la {{fig:circuit}}) aplica R<sub>Y</sub>(x<sub>i</sub>) a cada qubit *i* y después el "
        "ansatz *real_amplitudes* de Qiskit con L repeticiones: capas de R<sub>Y</sub>(θ) entrenables "
        "separadas por cadenas de CNOT. Se mide ⟨Z⟩ del qubit 0. Con k = 4 y L = 2 hay 4 × (L + 1) = 12 "
        "parámetros cuánticos. \nEl circuito se envuelve en un *EstimatorQNN*, con el simulador exacto "
        "*StatevectorEstimator* y gradientes por *parameter shift*, y se conecta a PyTorch con *TorchConnector*. "
        "Una capa lineal 1→1 (escala y sesgo, 2 parámetros) transforma ⟨Z⟩ en un *logit*, y la probabilidad de "
        "defecto es su sigmoide:")
    b.eq("p(defecto | x) = σ( a · ⟨Z<sub>0</sub>⟩<sub>x,θ</sub> + b )", 4)
    b.p("Un ejemplo recorre el modelo. El primer módulo de prueba de KC1 tiene 15 líneas, complejidad ciclomática "
        "1 y volumen de Halstead 223, y no es defectuoso. Tras el preprocesamiento, sus cuatro componentes se "
        "convierten en los ángulos (1.13, 0.29, 1.79, 1.94) rad. El circuito entrenado en el primer fold de KC1 "
        "produce ⟨Z<sub>0</sub>⟩ = 0.529, y la capa clásica aprendió a = −1.75 y b = −0.17.\nLa probabilidad de "
        "defecto es entonces σ(−1.75·0.529 − 0.17) = 0.25, y el módulo se clasifica correctamente como no "
        "defectuoso. El signo negativo de *a* indica que el modelo asocia valores altos de ⟨Z<sub>0</sub>⟩, es "
        "decir, estados cercanos a |0⟩, con módulos sanos. La Sección V («Ruido y hardware real») compara este "
        "valor con el medido en un procesador cuántico real.")
    b.fig("circuit", os.path.join(FIG, "fig2_circuit.png"),
          "Circuito del clasificador híbrido (4 qubits, L = 2): codificación R<sub>Y</sub>(x) y ansatz "
          "real_amplitudes con 12 ángulos entrenables θ.", 8.4)
    b.p("Los pesos cuánticos se inicializan con una normal de desviación 0.1, cerca de la identidad, para "
        "reducir el riesgo de *barren plateaus* [@mcclean2018]. La pérdida es la entropía cruzada binaria "
        "ponderada, con peso w = n<sub>neg</sub>/n<sub>pos</sub> para la clase defectuosa, calculado con el fold "
        "de entrenamiento:")
    b.eq("L = −(1/n) Σ<sub>i</sub> [ w·y<sub>i</sub>·log p<sub>i</sub> + (1 − y<sub>i</sub>)·log(1 − p<sub>i</sub>) ]", 5)
    b.p("Con este peso, en PC1 (8 % de defectuosos) un error sobre un módulo defectuoso pesa unas once veces "
        "más que uno sobre un módulo limpio, lo que empuja al modelo a priorizar el *recall*. La misma pérdida, "
        "con el mismo peso, se usa en el MLP. \nUn detalle de implementación que se descubrió durante el "
        "trabajo: *EstimatorQNN* pasa por defecto una precisión de 1/64 al estimador, y el simulador de vector "
        "de estado agrega entonces ruido gaussiano de esa desviación al valor esperado en la pasada hacia "
        "adelante (el gradiente sí es exacto). Los experimentos se ejecutaron con ese valor por defecto, que "
        "equivale aproximadamente a estimar ⟨Z⟩ con 4 096 shots.")

    b.h2("Modelos de comparación")
    b.bullets([
        "**MLP:** red k→2→1 con activación tanh en PyTorch (13 parámetros para k = 4), con la misma pérdida "
        "ponderada, el mismo optimizador, la misma tasa de aprendizaje, el mismo tamaño de lote y las mismas "
        "épocas que el híbrido. Es la comparación principal.",
        "**Regresión logística (RegLog):** sobre las mismas *k* componentes, con pesos de clase balanceados.",
        "**Random Forest (RF):** 300 árboles con pesos de clase balanceados, sobre todas las métricas.",
        "**Híbrido sin entrelazamiento:** el mismo circuito sin CNOT (solo rotaciones), para medir el aporte "
        "del entrelazamiento (solo en la ablación)."])
    b.table("hyper", "Hiperparámetros",
            ["Parámetro", "Valor"],
            [["Qubits / componentes PCA (k)", "4 (ablación: 4 y 6)"],
             ["Repeticiones del ansatz (L)", "2 (ablación: 1 y 2)"],
             ["Parámetros entrenables H / MLP", "14 / 13"],
             ["Optimizador, tasa de aprendizaje", "Adam, 0.05"],
             ["Tamaño de lote, épocas", "32, 15"],
             ["Pérdida", "BCE ponderada (n<sub>neg</sub>/n<sub>pos</sub>)"],
             ["Inicialización de θ", "Normal(0, 0.1)"],
             ["Umbral de decisión", "0.5"],
             ["Gradiente cuántico", "Parameter shift (exacto)"]],
            widths_cm=[4.4, 3.8])

    b.h2("Protocolo de validación y análisis estadístico")
    b.p("El protocolo completo, que constituye la propuesta metodológica, se resume en los siguientes pasos:")
    b.bullets([
        "Partir los datos en *K* = 5 folds estratificados con una semilla fija.",
        "Para cada fold, ajustar log, estandarización, PCA y escalado solo con el entrenamiento y aplicarlos a la prueba.",
        "Entrenar el híbrido y el MLP con la misma pérdida ponderada, optimizador, lote, épocas e inicialización controlada; "
        "entrenar la regresión logística y el Random Forest con pesos balanceados.",
        "Calcular MCC, F1, AUC, *recall* y *balanced accuracy* sobre la prueba con umbral 0.5, y registrar tiempo de "
        "entrenamiento, de inferencia y número de parámetros.",
        "Guardar cada fold en CSV al terminar; repetir con otras semillas cuando el costo lo permita.",
        "Comparar los modelos con el δ de Cliff y, solo como referencia descriptiva, con la prueba de Wilcoxon pareada.",
        "Evaluar el modelo híbrido entrenado, sin reentrenar, con shots, ruido simulado y hardware real."])
    b.p("Se usó validación cruzada estratificada de cinco folds con semilla 42 en los tres conjuntos. En CM1 "
        "se repitió con las semillas 7 y 123 para obtener 15 resultados pareados. Las métricas principales son "
        "MCC, F1 y *recall* de la clase defectuosa, AUC y *balanced accuracy*; la exactitud no se usa como "
        "métrica principal porque en PC1 predecir siempre “sin defecto” daría 92 % [@chicco2020].\nEl costo se "
        "mide como tiempo de entrenamiento por fold, tiempo de inferencia por cada 100 muestras y número de "
        "parámetros. Las diferencias se describen sobre todo con el tamaño del efecto δ de Cliff, "
        "interpretado con los umbrales de Romano *et al.* [@romano2006] (|δ| < 0.147 despreciable, < 0.33 pequeño, < 0.474 mediano y, por encima, "
        "grande). Para dos muestras A y B de resultados,")
    b.eq("δ = [ #(a > b) − #(a < b) ] / (|A|·|B|)", 6)
    b.p("donde los conteos recorren todos los pares (a, b) con a ∈ A y b ∈ B. Como complemento se reporta "
        "la prueba de rangos con signo de Wilcoxon pareada [@wilcoxon1945], con dos advertencias. Primero, "
        "con cinco pares el p-valor bilateral mínimo alcanzable es 2/2<sup>5</sup> = 0.0625: la prueba no "
        "puede rechazar la hipótesis nula con α = 0.05 aunque un modelo gane en todos los folds, de modo que "
        "en PC1 y KC1 sus p-valores son solo descriptivos. \nSegundo, en CM1 los 15 pares provienen de tres "
        "repeticiones de la validación cruzada sobre los mismos datos, por lo que no son independientes y el "
        "p-valor resulta optimista [@nadeau2003]. Por ello ninguna conclusión de este trabajo se apoya en la "
        "significación estadística.")

    b.h2("Ruido y hardware")
    b.p("Para la RQ3 se tomó el modelo híbrido ya entrenado en el primer fold de KC1 y se evaluó, sin "
        "reentrenar, en cuatro condiciones: (1) simulador exacto; (2) simulador Aer ideal con 1 024 shots; "
        "(3) Aer con el modelo de ruido calibrado del procesador IBM Fez (*FakeFez* de qiskit-ibm-runtime), con "
        "el circuito transpilado para ese dispositivo; y (4) el procesador real *ibm_fez*.\nEn el procesador real se usó *EstimatorV2* de "
        "Qiskit Runtime, sobre una submuestra estratificada de 50 ejemplos de prueba enviada en un solo job. "
        "No se entrenó en hardware por la cuota disponible. Se compararon MCC y F1, el error absoluto medio de "
        "⟨Z⟩ respecto del simulador exacto y la concordancia de las predicciones.")

    b.h2("Implementación de contraste en Cirq (RQ4)")
    b.p("Para responder la RQ4 con el enfoque del capítulo de referencia, la capa cuántica se reimplementó "
        f"con {RQ4['cirq_version']}, sin cambiar los datos, el preprocesamiento, la capa clásica ni el bucle "
        "de entrenamiento; una variable de entorno (QUANTUM_\u200bBACKEND = qiskit | cirq) elige el framework en "
        "todo el pipeline y los mismos archivos de pesos sirven para ambos. \nA diferencia del capítulo, que emparejó "
        "Cirq con TensorFlow Quantum, aquí se mantuvo PyTorch para aislar el efecto del framework cuántico; "
        "TensorFlow Quantum no se usó. La migración exigió tres piezas que Qiskit ya ofrece. La primera fue construir a "
        "mano el ansatz equivalente a *real_amplitudes*, con parámetros simbólicos de SymPy y las CNOT en el "
        "mismo orden.\nLa segunda fue evaluar ⟨Z<sub>0</sub>⟩, primero con *cirq.Simulator* ejemplo por ejemplo (la "
        "migración inicial de un integrante del equipo) y después por lotes, calculando una sola vez la "
        "unitaria del ansatz con *cirq.unitary* y aplicándola a todos los estados codificados del lote. La tercera, "
        "escribir una *torch.autograd.Function* cuya pasada hacia atrás aplica la ecuación (2). "
        "\nPara el ruido se usó *cirq.DensityMatrixSimulator* con canales genéricos despolarizantes y de error de "
        "lectura, porque Cirq no incluye modelos calibrados de procesadores de acceso público equivalentes a "
        "*FakeFez*; por eso la evaluación con ruido calibrado y en hardware (RQ3) se hizo solo con Qiskit. \nSe "
        "compararon la equivalencia numérica del valor esperado y del gradiente con los mismos pesos, las "
        "líneas de código de la capa cuántica (sin comentarios, *docstrings* ni líneas en blanco), el tiempo "
        "de un paso de entrenamiento y los cuatro "
        "criterios cualitativos del capítulo 15: legibilidad, expresividad, esfuerzo y documentación "
        "[@ferreira2022].")

    b.h2("Arquitectura del prototipo")
    b.p("El caso práctico se implementó como un pequeño proyecto de software con responsabilidades separadas: "
        "*data.py* descarga los archivos en formato ARFF (*attribute-relation file format*, de Weka) y aplica el preprocesamiento por fold, y *models.py* define el "
        "circuito, la red híbrida, el MLP y el bucle de entrenamiento común.\nEl módulo *train.py* ejecuta la validación "
        "cruzada y guarda cada fold en CSV en cuanto termina, de modo que una ejecución interrumpida se reanuda "
        "sin repetir trabajo; *evaluate.py* calcula tablas, pruebas estadísticas y figuras; *noise_hw.py* "
        "realiza la evaluación con ruido y en hardware; y *run_all.py* orquesta todo en procesos paralelos. "
        "El núcleo de la integración entre Qiskit y PyTorch ocupa pocas líneas:")
    b.code(["x = ParameterVector(\"x\", 4)",
            "qc = QuantumCircuit(4)",
            "for i in range(4): qc.ry(x[i], i)  # codificación por ángulos",
            "ansatz = real_amplitudes(4, reps=2)  # 12 parámetros θ",
            "qc.compose(ansatz, inplace=True)",
            "est = StatevectorEstimator()",
            "qnn = EstimatorQNN(circuit=qc, estimator=est,",
            "        observables=SparsePauliOp(\"IIIZ\"),",
            "        input_params=list(x),",
            "        weight_params=list(ansatz.parameters),",
            "        gradient=ParamShiftEstimatorGradient(est))",
            "model = nn.Sequential(TorchConnector(qnn), nn.Linear(1, 1))",
            "loss = nn.BCEWithLogitsLoss(pos_weight=w)  # igual que el MLP"])
    b.p("A partir de la última línea el modelo se entrena exactamente igual que cualquier red de PyTorch. "
        "Además, se construyó una aplicación web local (FastAPI) que carga el modelo entrenado y muestra, para un "
        "módulo de prueba, la probabilidad de defecto de los cuatro modelos, los ángulos que entran al circuito, "
        "el valor esperado medido y, para las muestras ejecutadas en hardware, el resultado del procesador "
        "real ({fig:demo}). \nPara cada modelo indica si la predicción es un acierto, un falso positivo o un falso "
        "negativo. Un segundo panel evalúa todo el fold de prueba: dibuja un mapa con una columna por módulo y una "
        "fila por modelo, coloreada según el tipo de acierto o error, junto con la matriz de confusión, el MCC, el "
        "*recall* y el F1 de cada modelo; en KC1 añade la fila del hardware real. \nAsí se observa, por ejemplo, que "
        "en el fold 0 de KC1 el MLP tampoco detecta 30 de los 32 módulos defectuosos que el híbrido no detecta, lo "
        "que sugiere que esos errores dependen de la entrada de cuatro componentes más que del modelo. La "
        "aplicación no envía trabajos "
        "a IBM Quantum, para no consumir cuota.")
    b.fig("demo", os.path.join(FIG, "demo_web.png"),
          "Aplicación web de demostración: predicción de los cuatro modelos para un módulo defectuoso de KC1 ejecutado en hardware.", 8.4)
    b.h2("Análisis de funciones C/C++ en la demostración")
    b.p("La aplicación incluye un cuadro para probar código propio. El usuario pega una función en C o C++ y "
        "el sistema (i) la analiza como texto, sin compilarla ni ejecutarla, y (ii) calcula las 21 métricas de "
        "KC1 (líneas, complejidad ciclomática, de diseño y esencial, y medidas de Halstead).\nDespués, (iii) aplica el "
        "preprocesamiento de cada fold de KC1 y los cuatro modelos entrenados, y (iv) muestra la probabilidad "
        "de defecto promediada sobre los cinco folds, con su mínimo y su máximo, y avisa qué métricas quedan "
        "fuera del rango visto en el entrenamiento. Se restringió a C/C++ porque KC1 proviene de un sistema "
        "escrito en C++ (CM1 y PC1 son proyectos en C) y las métricas de lenguajes distintos no son "
        "comparables.\nEl extractor usa un analizador léxico con expresiones regulares: localiza la firma y el "
        "cuerpo de la función, cuenta como decisiones if, for, while, case, catch, &&, || y el operador "
        "ternario, y aplica las fórmulas de Halstead del conjunto de datos [@mccabe1976;@halstead1977]; 26 "
        "pruebas unitarias cubren casos límite como referencias T&&, tipos de retorno al final y comentarios "
        "previos a la firma.\nLa {tab:codemetrics} muestra el resultado para una función de ocho líneas que "
        "busca el máximo de un arreglo, junto con el percentil de cada valor entre los módulos de KC1.")
    cm_rows = code_metrics_example()
    b.table("codemetrics", "Métricas calculadas por la demostración para una función C de ejemplo "
            "(*estimada) y su percentil en KC1",
            ["Métrica", "Valor", "Percentil KC1"], cm_rows, widths_cm=[3.9, 2.0, 2.3], font_pt=6.5)
    b.p("La funcionalidad tiene limitaciones que deben quedar explícitas. Primero, es una aproximación de la "
        "herramienta original de la NASA (McCabe IQ), cuyas reglas exactas de conteo de líneas, operadores y "
        "operandos no se distribuyen con los datos: las fórmulas de Halstead coinciden, pero los conteos "
        "pueden diferir. \nSegundo, la complejidad de diseño y la esencial requieren el grafo de control y las "
        "llamadas entre módulos, por lo que se estiman (diseño igual a la ciclomática y esencial igual a 1). "
        "\nTercero, hay un cambio de distribución: los modelos se entrenaron con módulos de un sistema de la NASA, "
        "y código de otro dominio, estilo o estándar del lenguaje puede producir métricas que el modelo nunca "
        "vio; los estudios de predicción entre proyectos muestran que transferir un modelo a otro proyecto "
        "rara vez funciona bien [@zimmermann2009]. Por ello la probabilidad mostrada es ilustrativa y no debe "
        "usarse como juicio sobre la calidad de un código.")

    b.h2("Entorno y reproducibilidad")
    b.p("Se usó Python 3.11 con Qiskit 2.6.3, qiskit-machine-learning 0.9.1, qiskit-aer 0.18.4, "
        "qiskit-ibm-runtime 0.52.1, PyTorch 2.15 (CPU) y scikit-learn 1.9.1 [@javadi2024;@sahin2025;"
        "@paszke2019]; la implementación de contraste usó cirq-core 1.7.0 y SymPy 1.14.0 en Python 3.11, versión con la que se ejecutó la validación cruzada. \nLa comparación objetiva (equivalencia, líneas y tiempos) se ejecutó con cirq-core 1.8.0 (requiere Python 3.12 o superior) en Python 3.13 sobre Linux, en un equipo de 12 hilos y 15 GB de RAM, limitado a un hilo; la equivalencia numérica se reprodujo con cirq-core 1.7.0 en Python 3.11 (las 48 pruebas automáticas pasan). \nEl entrenamiento y la validación cruzada se ejecutaron en una laptop con 12 hilos y 32 GB de RAM. Las semillas se fijan por fold. Cada fold se "
        "guarda en CSV al terminar y todo el experimento se reproduce con un solo comando (anexo 1). La clave "
        "de IBM Quantum se guarda localmente y no forma parte del código.")

    build_results(b, R)


EXAMPLE_C = """int find_max(const int *v, int n) {
    if (v == NULL || n <= 0) return -1;   /* entrada invalida */
    int best = v[0];
    for (int i = 1; i < n; i++) {
        if (v[i] > best) best = v[i];
    }
    return best;
}"""


def code_metrics_example():
    import sys
    sys.path.insert(0, ROOT)
    from src.code_metrics import ESTIMATED, extract_metrics
    from src.data import load_dataset
    m = extract_metrics(EXAMPLE_C)
    X, y, names = load_dataset("KC1")
    X = np.asarray(X, dtype=float)
    names = list(names)
    sel = ["LOC_TOTAL", "LOC_EXECUTABLE", "CYCLOMATIC_COMPLEXITY", "DESIGN_COMPLEXITY",
           "ESSENTIAL_COMPLEXITY", "BRANCH_COUNT", "NUM_OPERATORS", "NUM_OPERANDS",
           "HALSTEAD_VOLUME", "HALSTEAD_EFFORT"]
    rows = []
    for k in sel:
        col = X[:, names.index(k)]
        pct = 100.0 * (col <= m[k]).mean()
        v = m[k]
        vs = f"{v:.0f}" if float(v).is_integer() else f"{v:.1f}"
        rows.append([k + ("*" if k in ESTIMATED else ""), vs, f"{pct:.0f}"])
    return rows


def roman_(n):
    from build_paper import roman
    return roman(n)


# --------------------------------------------------------------------------- #
def build_results(b, R):
    from results_text import write_results
    write_results(b, R)
