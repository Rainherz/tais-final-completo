# Plan de trabajo — Trabajo N.º 16: IA híbrida clásico‑cuántica para clasificación de defectos

**Curso:** Tópicos Avanzados en Ingeniería de Software (TAIS 2026‑B), Escuela Profesional de Ingeniería de Sistemas, UNSA
**Capítulo de referencia:** Cap. 15, *Quantum Software Frameworks for Deep Learning* (Ramos Ferreira, Fernandes y Abreu), en M. A. Serrano, R. Pérez‑Castillo y M. Piattini (eds.), *Quantum Software Engineering*, Springer, 2022. DOI del libro: 10.1007/978-3-031-05324-5
**Plantillas entregadas por el docente:** `Template_IEEE_paper.docx` (artículo) y `Plantilla_diapositivas-TAIS-2026.pptx` (presentación)

> Este documento es para el agente que ejecutará el trabajo. Define qué se entrega, qué experimento se hace, cómo se valida y qué decisiones ya están tomadas. Lo marcado **[CONFIRMAR]** depende del grupo o del docente y no se debe inventar.

---

## 0. Lo que pide el docente (texto original)

> El trabajo final incluye tareas de investigación, revisión de literatura y elaboración de un caso práctico, que puede ser un modelo, un algoritmo, un caso de estudio o una propuesta metodológica referida al tema asignado.
> Entregables: (1) Artículo en formato IEEE, **mínimo 12 y máximo 16 páginas incluidas las referencias**; (2) Presentación, sin límite de diapositivas; (3) Anexos: todos los documentos o artefactos que se quieran adjuntar.

**Decisión tomada:** el caso práctico será una **propuesta metodológica validada con un modelo implementado**: un clasificador híbrido clásico‑cuántico para **predicción de defectos de software** (*software defect prediction*, SDP) con métricas estáticas de código, comparado de forma justa con modelos clásicos.

"Defectos" significa **defectos de software** (módulos propensos a bugs). No se trata de defectos visuales de manufactura.

---

## 1. Postura del trabajo (es importante respetarla)

- El objetivo **no es demostrar que lo cuántico gana**. Es evaluar con honestidad si un modelo híbrido con pocos qubits alcanza un desempeño **comparable** al clásico, a qué costo (tiempo, complejidad, ruido), y qué tan maduras están las herramientas. Esa es la misma postura del capítulo 15, que evalúa frameworks desde la perspectiva de un ingeniero de deep learning clásico.
- Se espera que el híbrido **no supere** a un Random Forest. Si pasa, se reporta tal cual y se discuten las causas: pocos qubits, carga de datos clásicos a estados cuánticos, *barren plateaus*, ruido, descuantización y datos SDP ruidosos y desbalanceados.
- No se debe afirmar ninguna ventaja de velocidad, precisión, latencia o certeza que el experimento no muestre.
- La CNN del capítulo 15 **no se usa**, porque los datos son tabulares y no tienen estructura espacial. Del capítulo se toma el patrón de integración del lado **Qiskit + PyTorch**: un circuito parametrizado (`EstimatorQNN`) conectado a PyTorch con `TorchConnector`, entrenado con backpropagation de extremo a extremo.
- **Framework decidido: Qiskit** en todo el trabajo. El grupo tiene una API key de IBM Quantum, así que se entrena en los simuladores de Qiskit y se hace una prueba final en hardware real de IBM.

---

## 2. Preguntas de investigación

- **RQ1 (desempeño):** con el mismo preprocesamiento, el mismo número de características y una cantidad de parámetros similar, ¿el clasificador híbrido logra un desempeño comparable (MCC, F1, AUC, recall) al de un MLP clásico y una regresión logística? ¿Qué tan lejos queda de un Random Forest con todas las métricas?
- **RQ2 (configuración del circuito):** ¿cómo cambia el desempeño al variar el número de qubits (4, 6 y 8) y de capas del ansatz (1, 2 y 3)?
- **RQ3 (costo y ruido):** ¿cuál es el costo en tiempo de entrenamiento e inferencia frente a los modelos clásicos? ¿Cuánto se degrada la predicción con un simulador ruidoso y, de forma opcional, en hardware real de IBM Quantum?
- **RQ4 (cualitativa, conectada con el cap. 15):** ¿qué esfuerzo implica para un desarrollador clásico construir este modelo con los frameworks actuales? Se registra lo que costó, los problemas de versiones y la documentación usada.

---

## 3. Diseño del experimento

### 3.1 Datos
- **Fuente:** datasets NASA MDP en su versión limpia **D''** (Shepperd et al., 2013), repositorio público `klainfo/NASADefectDataset` en GitHub: `CleanedData/MDP/D''/<NOMBRE>.arff`.
  - URL directa de ejemplo: `https://raw.githubusercontent.com/klainfo/NASADefectDataset/master/CleanedData/MDP/D%27%27/KC1.arff`
- **Datasets principales** (tamaños verificados en la versión D''):

| Dataset | Módulos | Características | % defectuosos |
|---|---|---|---|
| CM1 | 327 | 37 | 12.8 % |
| PC1 | 679 | 37 | 8.1 % |
| KC1 | 1162 | 21 | 25.3 % |
| JM1 (opcional) | 7720 | 21 | 20.9 % |

- La etiqueta es la última columna (`Defective` o `label`, con valores Y/N).
- Citar a Shepperd et al. (2013) por la limpieza de datos y explicar por qué se usa D'' (los datos originales de NASA tienen duplicados e inconsistencias).

### 3.2 Preprocesamiento (todo se ajusta **solo con el fold de entrenamiento**, para evitar fuga de datos)
1. `log1p` sobre las métricas: son muy asimétricas, como LOC o esfuerzo de Halstead.
2. `StandardScaler`.
3. `PCA` a *k* componentes, con *k* = número de qubits (4 por defecto, y 6 u 8 en la ablación). Se usa la misma entrada reducida para el modelo híbrido y para los clásicos comparables.
4. Para el modelo híbrido, `MinMaxScaler` a [0, π] para el *angle encoding*. Los valores de test se recortan (*clip*) a ese rango.
5. **No usar SMOTE ni sobremuestreo antes de dividir los datos.** El desbalance se maneja con una pérdida ponderada por clase. Si se prueba SMOTE, debe ir solo dentro del fold de entrenamiento y como variante aparte.

### 3.3 Modelos
| ID | Modelo | Entrada | Para qué sirve |
|---|---|---|---|
| H | **Híbrido (Qiskit)**: codificación por ángulos (una compuerta RY por característica) → ansatz `real_amplitudes` (L repeticiones, entrelazamiento con CNOT) → ⟨Z⟩ del qubit 0 con `EstimatorQNN` → `TorchConnector` → capa lineal clásica (escala + sesgo) → sigmoide | PCA‑k | Modelo propuesto |
| M | **MLP clásico** en PyTorch con la misma pérdida ponderada, el mismo optimizador y una cantidad de parámetros similar (por ejemplo k→4→1, unos 25 parámetros para k = 4) | PCA‑k | Comparación justa y principal |
| LR | Regresión logística (`class_weight="balanced"`) | PCA‑k | Referencia lineal |
| RF | Random Forest (300 árboles, `class_weight="balanced"`) | Todas las métricas | Techo clásico realista |
| H‑noEnt (opcional) | El híbrido sin entrelazamiento (solo rotaciones) | PCA‑k | Ablación: ¿aporta algo el entrelazamiento? |

- **Configuración del híbrido:** k = 4 qubits, L = 2 repeticiones, lo que da 12 parámetros cuánticos más 2 clásicos (14 en total). El MLP clásico de comparación debe tener una cantidad parecida (por ejemplo 4→2→1, 13 parámetros).
- **Entrenamiento:** Adam con lr = 0.05, batch de 32 y **15 épocas** (por el costo de Qiskit, ver 3.7). Pérdida BCE ponderada (peso de la clase positiva = n_neg / n_pos). Umbral de 0.5. Pesos cuánticos iniciales pequeños (normal con σ = 0.1).
- **Importante:** el MLP clásico debe usar la **misma pérdida ponderada**. En el prototipo, el `MLPClassifier` de sklearn sin ponderar dio un recall casi nulo, y eso haría una comparación injusta a favor del híbrido.

### 3.4 Validación y métricas
- Validación cruzada **estratificada de 5 folds con 1 semilla** (42) en los tres datasets. Si queda tiempo, agregar 2 semillas más (7 y 123) **al menos en CM1**, para tener 15 resultados en la prueba estadística. Usar 1 sola semilla se declara como amenaza a la validez.
- **Métricas principales:** MCC, F1 de la clase defectuosa, AUC‑ROC, recall de la clase defectuosa y balanced accuracy. **No usar accuracy como métrica principal**, porque es engañosa con datos desbalanceados (en PC1, predecir siempre "sin defecto" da 92 %).
- **Costo:** tiempo de entrenamiento por fold, tiempo de inferencia por cada 100 muestras y número de parámetros entrenables.
- **Prueba estadística:** Wilcoxon de rangos con signo pareado (H vs M y H vs LR) con α = 0.05, más el tamaño del efecto (Cliff's δ). Con 5 resultados por dataset, la prueba tiene muy poco poder, así que se presenta como evidencia **exploratoria**. Si se agregan semillas en CM1, la prueba se hace ahí con 15 resultados.

### 3.5 Ablación (RQ2) — solo en CM1, el dataset más pequeño, para controlar el tiempo
- Qubits k ∈ {4, 6} × repeticiones L ∈ {1, 2}, con 5 folds y 1 semilla. Si sobra tiempo, agregar k = 8 o L = 3.
- Graficar el MCC según la configuración, y anotar si aparecen *barren plateaus* (gradientes cercanos a 0 o pérdida estancada).

### 3.6 Ruido y hardware (RQ3)
Se usan los pesos ya entrenados de un modelo (CM1 o KC1, k = 4, L = 2) y **solo se evalúa**, sin volver a entrenar:
1. **Simulador exacto:** el resultado de referencia, ya obtenido en el entrenamiento.
2. **Shots finitos:** el mismo circuito con `qiskit-aer` y, por ejemplo, 1024 shots, sin ruido.
3. **Simulador ruidoso:** `qiskit-aer` con el modelo de ruido de un procesador real de IBM, usando un *fake backend* de `qiskit-ibm-runtime` (por ejemplo `FakeBrisbane` o el que corresponda a un backend disponible en la cuenta). El circuito se transpila para ese backend.
4. **Hardware real (con la API key del grupo):** ejecutar con `qiskit-ibm-runtime` (`QiskitRuntimeService` + `EstimatorV2`) la **inferencia** de unas 20 a 50 muestras de test, agrupadas en uno o pocos jobs. **No entrenar en hardware**: la cuota gratuita es de pocos minutos al mes. Reportar el backend, la fecha, los shots, el ID del job y la diferencia con el simulador.
- **La API key no se escribe en el código ni en los anexos.** Se guarda con `QiskitRuntimeService.save_account(...)` en la máquina local o en una variable de entorno.
- Comparar las cuatro condiciones con MCC/F1 y con el error medio del valor ⟨Z⟩ frente al simulador exacto.

### 3.7 Entorno
- Python 3.11 o 3.12 con: `qiskit` (2.x), `qiskit-machine-learning` (0.9 o superior), `qiskit-aer`, `qiskit-ibm-runtime`, **PyTorch** (versión CPU, basta), scikit-learn, pandas, scipy y matplotlib.
- **Simuladores de Qiskit:** para entrenar, el `StatevectorEstimator` que `EstimatorQNN` usa por defecto (resultado exacto). Para shots y ruido, `qiskit-aer`. La API key solo se usa para el hardware real (3.6).
- **Costo medido (importante para planificar):** en Qiskit, el gradiente de un lote de 32 ejemplos toma alrededor de **1 s**, porque usa *parameter shift* y ejecuta 2 circuitos por parámetro y por ejemplo. Probar con el simulador Aer **no** lo aceleró. Como referencia, PennyLane tardó unos 0.02 s con el mismo circuito; esta diferencia se reporta en RQ4.
- **Tiempos esperados** (5 folds, 15 épocas, 1 semilla, en una laptop común): CM1 unos 7–8 min, PC1 unos 15 min y KC1 unos 25–30 min, es decir **menos de 1 hora** para la corrida principal. La ablación en CM1 suma unos 30 min. JM1 no se recomienda (varias horas).
- Fijar las semillas (`numpy`, `torch`, `algorithm_globals.random_seed` si se usa) y guardar `requirements.txt` con las versiones exactas.
- Dejar las corridas largas en segundo plano y guardar los resultados de cada fold en CSV apenas termine, para no perder trabajo si algo se corta.

### 3.8 Verificación previa (ya hecha; no usar estos números en el artículo)
**Prototipo de referencia con Qiskit: `proto_qiskit.py` (adjunto).** Implementa la carga de datos (descarga sola los .arff), el preprocesamiento por fold, el circuito de la sección 3.3 con `EstimatorQNN`, un bucle Adam manual con la pérdida ponderada, LogReg, RF y las métricas. Se probó en CM1 con 5 épocas: funciona y tardó unos 150 s. Con solo 5 épocas el híbrido queda por debajo (MCC de unos 0.10, contra 0.25 de LogReg), así que hacen falta más épocas. **No es el código final:** le faltan PyTorch/`TorchConnector`, el MLP clásico ponderado, los CSV, los gráficos y las partes de ruido y hardware. Se usa como base y se reestructura en `src/` según la sección 6.

Antes se hizo una verificación con PennyLane (un circuito parecido, con 24 parámetros cuánticos), que ya no se usa. Se deja como referencia de lo que se puede esperar con más épocas: 5 folds, 1 semilla y 30 épocas. Resultados de MCC:

| Dataset | Híbrido (4q, 2 capas) | LogReg PCA‑4 | RF todas | Tiempo del híbrido (5 folds) |
|---|---|---|---|---|
| CM1 | 0.17 | 0.25 | 0.11 | unos 20 s |
| PC1 | 0.23 | 0.25 | 0.39 | unos 42 s |
| KC1 | 0.24 | 0.23 | 0.30 | unos 75 s |

**Conclusiones de la verificación:**
- El pipeline funciona.
- El híbrido aprende y queda cerca de la regresión logística con las mismas 4 características.
- Queda por debajo de RF en PC1 y KC1.
- Su entrenamiento es decenas de veces más lento.

**El experimento final se ejecuta con Qiskit y con el diseño de la sección 3**, y el artículo solo reporta esos resultados.

---

## 4. Entregable 1 — Artículo IEEE (12 a 16 páginas con referencias)

### 4.1 Formato y plantilla
- Usar `Template_IEEE_paper.docx`: plantilla de conferencia IEEE, **A4**, dos columnas, título y autores en una columna. Estilos a usar: `papertitle`, `Author`, `Abstract`, `Keywords`, `Heading1` a `Heading5`, `BodyText`, `bulletlist`, `equation`, `figurecaption`, `tablehead`, `tablecolhead`, `tablecopy`, `references`.
- **Problema técnico detectado:** el archivo está en formato *Strict Open XML*, y `python-docx` **no lo abre** (lanza `KeyError ... officeDocument`). Hay dos soluciones: convertirlo primero a docx estándar (`soffice --headless --convert-to docx`, o abrirlo y guardarlo de nuevo en Word como "Documento de Word") y verificar que los estilos se mantengan, o editar el XML directamente.
- Borrar **todo** el texto guía de la plantilla, incluido el cuadro "Identify applicable funding agency here" si no hay financiamiento.
- No numerar los títulos a mano (la plantilla los numera sola). Nada de símbolos, notas al pie ni matemática en el título ni en el resumen.
- Referencias en **estilo IEEE numérico** ([1], [2]…), y cada una citada en el texto.
- **Idioma:** español, con *Abstract* y *Keywords* (o Resumen/Palabras clave) según la plantilla. **[CONFIRMAR]** con el docente si quiere también el resumen en inglés.
- **Autores:** la plantilla tiene espacio para 6. **[CONFIRMAR]** nombres, correos y afiliación (Escuela Profesional de Ingeniería de Sistemas, Facultad de Ingeniería de Producción y Servicios, UNSA, Arequipa, Perú).
- **Título propuesto** (en español, sin siglas ni símbolos): *"Clasificación híbrida clásico-cuántica de defectos de software: evaluación empírica con circuitos cuánticos parametrizados"*. **[CONFIRMAR]**
- Controlar la extensión: **apuntar a 14 páginas**. Si se pasa de 16, recortar texto, no achicar la letra ni los márgenes.

### 4.2 Estructura y presupuesto de páginas
| Sección | Págs. | Contenido |
|---|---|---|
| Título, autores, Abstract (150–250 palabras), Keywords (5–6) | 0.75 | Problema, método, resultado principal con cifras, conclusión |
| I. Introducción | 1 | SDP en aseguramiento de calidad; promesa de QML; brecha (pocos estudios con redes híbridas en SDP); RQ1 a RQ4; contribuciones; organización |
| II. Marco teórico | 2.5 | (A) Predicción de defectos y métricas estáticas (McCabe, Halstead, LOC). (B) Fundamentos cuánticos: qubit, superposición, entrelazamiento, compuertas, medición, NISQ. (C) Circuitos parametrizados y clasificadores variacionales: codificación de datos, ansatz, *parameter-shift*. (D) Modelos híbridos y su integración con frameworks de DL (cap. 15). (E) Limitaciones conocidas: carga de datos, *barren plateaus*, ruido, descuantización |
| III. Revisión de literatura | 3 | Método de búsqueda (bases, cadena, criterios de inclusión, número de estudios); tabla comparativa de trabajos (año, técnica cuántica, datos, métricas, hallazgo); síntesis: dónde se reporta ventaja, dónde no y por qué; brecha que cubre este trabajo |
| IV. Propuesta metodológica y caso práctico | 2.5 | Diagrama del pipeline; datos; preprocesamiento; arquitectura del híbrido (figura del circuito); modelos de comparación; protocolo de validación; métricas y prueba estadística; entorno y reproducibilidad |
| V. Resultados | 2 | Tabla principal (modelo × dataset × métricas con media ± desviación); prueba de Wilcoxon; figura de ablación (qubits y capas); tabla de costo (tiempo y parámetros); resultados con ruido y hardware |
| VI. Discusión | 1.5 | Respuesta a cada RQ; comparación con la literatura; por qué el híbrido queda donde queda; lecciones sobre los frameworks (RQ4); amenazas a la validez (interna, externa, de constructo y de conclusión) |
| VII. Conclusiones y trabajo futuro | 0.5 | Hallazgos concretos; trabajo futuro (más qubits, otros encodings, kernels cuánticos/QSVC, datos de commits, hardware con mitigación de errores) |
| Referencias | 1.5 | Entre 25 y 35 referencias |

**Figuras mínimas:**
1. Pipeline del método.
2. Circuito cuántico (dibujado con `circuit.draw("mpl")` de Qiskit).
3. Comparación de MCC/F1 por dataset (barras con barras de error).
4. Mapa de calor de la ablación qubits × capas.
5. Curvas de pérdida de entrenamiento (híbrido vs. MLP).

**Tablas mínimas:**
1. Comparativa de la literatura.
2. Datasets.
3. Hiperparámetros.
4. Resultados principales.
5. Costo computacional.

### 4.3 Revisión de literatura — punto de partida (verificar cada referencia antes de citarla)
Fuentes encontradas y verificadas en arXiv o en editoriales:
- Ramos Ferreira, Fernandes y Abreu (2022), cap. 15 del libro de referencia. Compara Qiskit con PyTorch frente a Cirq con TensorFlow Quantum para CNN y GAN híbridas, desde la perspectiva de un desarrollador de DL clásico. Código: `github.com/FilipaRamos/QuantumComputingDeepLearning`.
- Nadim et al. (2024), "Quantum vs. Classical Machine Learning Algorithms for Software Defect Prediction: Challenges and Opportunities", arXiv:2412.07698. Compara 3 algoritmos de QML con 5 clásicos en 20 datasets de defectos. **Es el antecedente más directo.**
- Nadim et al. (2025), "Comparative Analysis of Quantum and Classical Support Vector Classifiers for Software Bug Prediction: An Exploratory Study", arXiv:2501.04690, aceptado en una revista de Springer. QSVC y Pegasos‑QSVC frente a SVC en commits de 14 proyectos.
- Mandal et al. (2024), "Evaluating the Performance of a D‑Wave Quantum Annealing System for Feature Subset Selection in Software Defect Prediction", arXiv:2410.16469.
- Anju y Judith (2024), "Hybrid feature selection method for predicting software defect", *J. Eng. Appl. Sci.* 71, DOI 10.1186/s44147-024-00453-3. Usa QPSO, que es un método **inspirado** en lo cuántico y no computación cuántica real; aclararlo en la tabla.
- Revisiones de QSE e ingeniería de software basada en lo cuántico: arXiv:2505.23674 ("Quantum-Based Software Engineering") y arXiv:2502.08925 ("Quantum Software Engineering and Potential of Quantum Computing in Software Engineering Research: A Review").

Referencias de base que también se deben buscar y citar (verificar los datos bibliográficos exactos):
- **SDP:** Menzies et al. (2007, IEEE TSE, atributos de código estático); Lessmann et al. (2008, IEEE TSE, benchmark de clasificadores); Shepperd et al. (2013, IEEE TSE, calidad de los datos NASA).
- **QML:** Schuld y Petruccione (libro *Machine Learning with Quantum Computers*); Mitarai et al. (2018, *quantum circuit learning*); Havlíček et al. (2019, Nature, espacios de características cuánticos); Mari et al. (2020, transfer learning con "dressed quantum circuits"); Cerezo et al. (2021, Nat. Rev. Phys., algoritmos variacionales).
- **Limitaciones:** McClean et al. (2018, *barren plateaus*); Tang (2019, descuantización); Preskill (2018, NISQ).
- **Herramientas:** Qiskit (Javadi‑Abhari et al., 2024, "Quantum computing with Qiskit"); Qiskit Machine Learning (buscar su artículo o la documentación oficial); Paszke et al. (2019, PyTorch).

Hay que documentar el método de búsqueda: bases de datos (IEEE Xplore, ACM DL, Scopus o Google Scholar, arXiv), cadena de búsqueda (por ejemplo `("quantum machine learning" OR "quantum neural network" OR "variational quantum") AND ("defect prediction" OR "bug prediction" OR "fault prediction")`), periodo 2018–2026 y criterios de inclusión y exclusión. Indicar cuántos estudios se encontraron y cuántos se incluyeron.

**Regla:** no inventar referencias, autores, DOI ni resultados. Si un dato no se puede verificar, no se cita.

---

## 5. Entregable 2 — Presentación (plantilla TAIS)

- Usar `Plantilla_diapositivas-TAIS-2026.pptx` (16:9, 10 diapositivas de ejemplo). Se duplican las diapositivas de contenido según haga falta.
- **Portada (diapositiva 1):** mantener "Facultad de Ingeniería de Producción y Servicios / Escuela Profesional de Ingeniería de Sistemas / Trabajo Final – Curso TAIS 2026 B". Reemplazar "Título Tema" por el título del artículo, "Presentado por" por los apellidos y nombres del equipo **[CONFIRMAR]**, y la fecha: diciembre de 2026.
- **Contenido:** layout "Título y objetos", con el pie "Título del proyecto" reemplazado por un título corto. Mantener los logos.
- **Cierre:** la diapositiva "Gracias…" lleva un lema o frase célebre, que debe ser real y estar bien atribuida.
- **Guion propuesto (unas 16 diapositivas):**
  1. Portada
  2. Agenda
  3. Problema: defectos de software y su costo
  4. ¿Qué es QML? (qubit, superposición, circuito parametrizado), con una figura simple
  5. Modelo híbrido: cómo una capa cuántica entra en una red
  6. Preguntas de investigación
  7. Revisión de literatura (tabla resumen)
  8. Datos NASA MDP
  9. Pipeline del método
  10. El circuito
  11. Resultados principales
  12. Ablación qubits y capas
  13. Costo y ruido/hardware
  14. Discusión: ¿tiene sentido hoy?
  15. Conclusiones y trabajo futuro
  16. Gracias
- Poco texto por diapositiva, con las figuras del artículo reutilizadas. Agregar notas del orador con lo que se dice en cada diapositiva.

---

## 6. Entregable 3 — Anexos

1. **Repositorio o carpeta de código:**
   - `src/` (`data.py`, `models.py`, `train.py`, `evaluate.py`, `noise_hw.py`)
   - `notebooks/demo.ipynb` (recorrido explicado paso a paso)
   - `requirements.txt` y `README.md` con instrucciones para reproducir todo con un solo comando
2. **Resultados crudos:** CSV con cada fold, semilla, modelo y métrica; tiempos; registros de entrenamiento.
3. **Figuras** en alta resolución (PNG de 300 dpi o SVG).
4. **Protocolo de la revisión de literatura:** cadena de búsqueda, bases, criterios y una matriz de extracción en Excel o CSV con todos los estudios revisados.
5. **Evidencia de la ejecución en IBM Quantum** (si se hace): ID del job, backend, fecha y captura.
6. **Bitácora RQ4:** notas de las dificultades al usar los frameworks (instalación, versiones, documentación).

---

## 7. Plan de ejecución (orden sugerido)

| Fase | Tareas | Resultado |
|---|---|---|
| 1. Preparación | Confirmar los puntos **[CONFIRMAR]**; convertir la plantilla .docx a formato estándar; crear el entorno y el repo | Entorno listo |
| 2. Literatura | Búsqueda sistemática ligera, lectura, matriz de extracción, tabla comparativa | Secciones II y III en borrador |
| 3. Implementación | Pipeline de datos, modelos H/M/LR/RF, validación de 5 folds, métricas, Wilcoxon | Código y CSV de resultados |
| 4. Experimentos | Corrida principal (CM1, PC1, KC1; menos de 1 h), ablación en CM1, shots y ruido con Aer, inferencia en hardware IBM con la API key | Tablas y figuras |
| 5. Redacción | Secciones IV a VII, Abstract, revisión de extensión (12–16 págs.) | Artículo completo |
| 6. Presentación | Diapositivas sobre la plantilla TAIS y notas del orador | .pptx |
| 7. Verificación | Lista de control (sección 8) | Entrega |

**[CONFIRMAR]:** fecha de entrega, integrantes del grupo y reparto de tareas.

---

## 8. Lista de control antes de entregar

- [ ] El artículo tiene entre 12 y 16 páginas **contando las referencias**, en A4 y con la plantilla IEEE sin modificar márgenes ni tipografías.
- [ ] No queda texto de ejemplo de la plantilla.
- [ ] Todas las referencias existen, están en formato IEEE y se citan en el texto. Ninguna es inventada.
- [ ] Todas las cifras del artículo salen de los CSV del experimento final, no del prototipo.
- [ ] El preprocesamiento (scaler, PCA, MinMax) se ajusta solo con el entrenamiento en cada fold.
- [ ] El MLP clásico usa la misma pérdida ponderada que el híbrido.
- [ ] Las métricas principales son MCC, F1, AUC y recall, no accuracy.
- [ ] La discusión responde explícitamente RQ1 a RQ4 e incluye amenazas a la validez.
- [ ] No se afirman ventajas cuánticas que los datos no muestren.
- [ ] La presentación usa la plantilla TAIS, con la portada completa y la diapositiva de cierre.
- [ ] Los anexos permiten reproducir los resultados con `README.md` y `requirements.txt`.

---

## 9. Riesgos y cómo manejarlos

| Riesgo | Mitigación |
|---|---|
| El híbrido rinde mal o no aprende | Es un resultado válido. Revisar la tasa de aprendizaje, la inicialización (pesos pequeños, σ ≈ 0.1) y el número de capas, y reportar lo que pasó |
| Entrenamiento lento con Qiskit (alrededor de 1 s por lote) | 15 épocas, 1 semilla, ablación pequeña en CM1, k ≤ 6, sin JM1; corridas en segundo plano con guardado por fold |
| Conflictos de versiones de Qiskit (el cap. 15 ya los menciona; la API cambió mucho desde 2022) | Fijar versiones en `requirements.txt`; seguir la documentación actual de `qiskit-machine-learning`, no el código del cap. 15 |
| Cuota insuficiente o cola larga en IBM Quantum | Solo inferencia de 20–50 muestras en pocos jobs; si no se logra, el simulador ruidoso con *fake backend* cubre la RQ3 |
| Que se filtre la API key | No escribirla en el código, el notebook, los anexos ni el repositorio; usar `save_account` o una variable de entorno |
| Pasarse de 16 páginas | Recortar el marco teórico primero; mover las tablas largas a los anexos |
| Pocas referencias específicas sobre QML en SDP | Ampliar la revisión a QML aplicado a ingeniería de software (vulnerabilidades, code smells, flaky tests) |
