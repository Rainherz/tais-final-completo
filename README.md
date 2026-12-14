# Clasificación híbrida clásico‑cuántica de defectos de software

Trabajo final N.º 16 — Tópicos Avanzados en Ingeniería de Software (TAIS 2026‑B), Escuela
Profesional de Ingeniería de Sistemas, UNSA.

Clasificador híbrido (Qiskit + PyTorch) para predecir módulos defectuosos con métricas
estáticas de código (NASA MDP, versión limpia D''), comparado con un MLP del mismo tamaño,
regresión logística y Random Forest. Incluye ablación del circuito, evaluación con ruido y una
ejecución de inferencia en un procesador real de IBM Quantum.

## Estructura

```
src/
  data.py        carga de los .arff y preprocesamiento por fold (sin fuga de datos)
  models.py      circuito, EstimatorQNN + TorchConnector, MLP, LR, RF, bucle de entrenamiento
  train.py       validación cruzada de 5 folds; guarda cada fold en CSV (reanudable)
  evaluate.py    métricas, tablas, Wilcoxon + delta de Cliff, figuras
  figures.py     figura del pipeline y del circuito
  noise_hw.py    RQ3: shots, ruido (FakeFez) y hardware real (ibm_fez)
run_all.py       reproduce todo el experimento con un solo comando
demo/            web local de demostración (FastAPI)
notebooks/       demo.ipynb: recorrido explicado paso a paso
results/         raw/ (CSV por fold), history/ (pérdida por época), tables/, noise_hw/, models/, logs/
figures/         figuras en PNG (300 dpi) y SVG
annex/           protocolo y matriz de la revisión de literatura, bitácora RQ4
paper/           generador del artículo IEEE (build_paper.py) y el .docx/.pdf resultante
slides/          generador de la presentación y el .pptx resultante
```

## Reproducir

Requiere Python 3.11.

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu

python run_all.py                 # entrena todo (3 procesos), evalúa y genera figuras
```

- Los datasets se descargan solos en `data/` desde
  `github.com/klainfo/NASADefectDataset` (`CleanedData/MDP/D''`).
- Tiempo aproximado en una laptop de 12 hilos: **~1.5 h** (KC1 es el más lento). Si se corta,
  volver a ejecutar `python run_all.py`: los folds ya guardados se saltan.
- `python run_all.py --jobs 2` reduce el uso de memoria (cada proceso usa ~0.5–1 GB).
- `python run_all.py --only-eval` regenera tablas y figuras desde los CSV.
- `python -m src.train_test_gap` compara el MCC en entrenamiento y en prueba de cada modelo
  (diagnóstico de sobreajuste, `results/tables/train_test_gap.csv`; requiere los modelos guardados).

### Ruido y hardware (RQ3)

```bash
python -m src.noise_hw                 # exacto + 1 024 shots + ruido de FakeFez
python -m src.noise_hw --reuse-hw      # igual, reutilizando el resultado de hardware guardado
python -m src.noise_hw --hardware      # ejecuta además la inferencia en un procesador IBM real
```

La ejecución en hardware usa la cuenta guardada localmente con
`QiskitRuntimeService.save_account(token=..., channel="ibm_quantum_platform")`.
**La API key nunca se escribe en el código ni en este repositorio.** El job usado en el
artículo fue `dcejt7dorb1c738u1q30` en `ibm_fez` (12/12/2026, 50 muestras, 1 024 shots,
17 s de QPU).

### Web de demostración

```bash
python -m uvicorn demo.app:app --port 8000
```

Abrir http://127.0.0.1:8000 (el arranque tarda unos 35 s, porque prepara los 5 folds de los
3 datasets). Se elige el dataset, el fold de prueba (1 a 5) y un módulo, y se comparan las
probabilidades de defecto de los cuatro modelos, indicando si cada uno acierta o comete un falso
positivo o negativo. El panel inferior evalúa todo el fold: una columna por módulo y una fila por
modelo, con la matriz de confusión, MCC, recall y F1 de cada uno. No envía trabajos a IBM
Quantum; para las 50 muestras de KC1 (fold 1, índice 0 en los archivos) ejecutadas en hardware
muestra el resultado guardado.

El cuadro **Probar con código propio** acepta una función en C o C++, calcula las 21 métricas de
KC1 (`src/code_metrics.py`) y muestra la probabilidad de cada modelo de KC1, promediando los 5
folds. El código solo se analiza como texto. Es una aproximación a la herramienta original de
NASA: la complejidad de diseño y la esencial se estiman, y el conteo de líneas, operadores y
operandos puede diferir.

### Artículo y presentación

```bash
python paper/build_paper.py --pdf      # requiere Word en Windows para el PDF
python slides/build_slides.py
```

## Notas importantes

- **Precisión de EstimatorQNN:** qiskit-machine-learning 0.9 pasa por defecto `precision=1/64`
  a los estimadores V2, y `StatevectorEstimator` agrega entonces ruido gaussiano (σ ≈ 0.0156)
  al valor esperado en la pasada hacia adelante. Los experimentos se corrieron con ese valor por
  defecto (ver `TRAIN_PRECISION` en `src/models.py`); el gradiente por *parameter shift* es
  exacto. La referencia "exacta" de RQ3 usa precisión 0.
- Todo transformador (StandardScaler, PCA, MinMaxScaler) se ajusta solo con el fold de
  entrenamiento.
- El MLP usa la misma pérdida ponderada, optimizador, lote y épocas que el híbrido.
