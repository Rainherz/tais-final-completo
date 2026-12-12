# Bitácora RQ4 — Esfuerzo de ingeniería con los frameworks cuánticos

Registro de lo que costó construir el clasificador híbrido con Qiskit + PyTorch, desde la
perspectiva de un desarrollador de *machine learning* clásico (la misma perspectiva del
capítulo 15 de *Quantum Software Engineering*). Periodo: 10–12 de diciembre de 2026.

## Entorno
| Componente | Versión |
|---|---|
| Python | 3.11.15 (entorno `uv`) |
| qiskit | 2.6.3 |
| qiskit-machine-learning | 0.9.1 |
| qiskit-aer | 0.18.4 |
| qiskit-ibm-runtime | 0.52.1 |
| torch (CPU) | 2.15.0 |
| scikit-learn | 1.9.1 |
| Equipo | Laptop Windows 11, 12 hilos, 32 GB RAM |

La instalación con `uv` fue rápida y sin conflictos. PyTorch CPU necesita el índice extra de
PyTorch (`--extra-index-url https://download.pytorch.org/whl/cpu`).

## Problemas encontrados y cómo se resolvieron

| # | Problema | Causa | Solución | Costo aprox. |
|---|---|---|---|---|
| 1 | El código del capítulo 15 (2022) no sirve tal cual | Qiskit cambió mucho de API: `RealAmplitudes` (clase) pasó a `real_amplitudes` (función), los primitivos V1 se reemplazaron por V2 (`StatevectorEstimator`), `qiskit_algorithms` dejó de ser necesario para los gradientes | Seguir la documentación actual de qiskit-machine-learning 0.9, no el código del capítulo | 1 h |
| 2 | **Entrenamiento lento**: ~1.3–1.5 s por lote de 32 ejemplos (4 qubits, 12 parámetros) | *Parameter shift* ejecuta 2 circuitos por parámetro y por ejemplo: 2 × 12 × 32 = 768 circuitos por lote, con sobrecarga de Python por circuito. Un MLP equivalente tarda milisegundos | Se aceptó (es el gradiente que también sirve en hardware). Se redujeron épocas (15), semillas y ablación; corridas en paralelo y guardado por fold. `LinCombEstimatorGradient` bajaba a ~0.9 s, pero no se usó | Determinó todo el diseño experimental |
| 3 | Con 6–14 procesos en paralelo el sistema se quedó sin memoria y los procesos murieron con `MemoryError` al importar torch/sympy; los que sobrevivieron iban ~4× más lentos | Cada proceso Python con torch + qiskit reserva varios cientos de MB de memoria comprometida; Windows llegó a su límite (RAM + archivo de paginación) con otras aplicaciones abiertas | Limitar a 3 procesos y a 1 hilo de BLAS/Rayon por proceso (`OMP_NUM_THREADS=1`, etc.); reanudar desde los CSV por fold | ~2 h de cómputo perdidas y una sesión colgada |
| 4 | **Valor por defecto silencioso**: el "simulador exacto" no daba el mismo valor en dos ejecuciones | `EstimatorQNN` pasa por defecto `precision = 1/64` a los estimadores V2; con `StatevectorEstimator` eso agrega ruido gaussiano (σ ≈ 0.0156, ~4 096 shots) a la pasada hacia adelante. El gradiente por *parameter shift* no recibe esa precisión y sí es exacto | Se documentó (el entrenamiento usó ese valor por defecto) y se fijó `default_precision=0` para la referencia exacta de RQ3 | 30 min de diagnóstico |
| 5 | `EstimatorV2` de qiskit-ibm-runtime en modo local falló con `SamplexConstructionError: Unexpected operand ry` | La versión 0.52 construye por defecto *twirling* y mitigación que no aceptan R<sub>Y</sub> parametrizadas sin transpilar a la base del hardware | Para las simulaciones con Aer se usó `BackendEstimatorV2` de Qiskit; Runtime solo para el hardware real | 20 min |
| 6 | Probar la ruta de hardware en local con `FakeTorino` agotó la memoria | El modo local de Runtime simula todos los qubits del dispositivo (133) en vez de solo los usados | No se puede hacer un "ensayo" local de esa ruta; se ejecutó directamente en hardware | 10 min |
| 7 | Las opciones de mitigación que aplicó Runtime en el job real no se pueden leer del objeto `job` | En 0.52 los jobs pasan por el nuevo *executor* y `job.inputs` solo expone el programa | Se infirió del programa: 16 aleatorizaciones de *twirling* y circuitos de calibración de lectura | 15 min |
| 8 | La plantilla IEEE del curso está en formato *Strict Open XML* y `python-docx` no la abre | Formato del archivo | Se convirtió a docx estándar con Word (COM) y se verificó que los estilos se mantuvieran | 10 min |

## Ejecución en hardware real
- Backend elegido por `least_busy`: **ibm_fez** (procesador Heron de 156 qubits).
- Job `dcejt7dorb1c738u1q30`, 12/12/2026 07:31 (UTC−5), 50 muestras de prueba de KC1, 1 024 shots.
- Uso de QPU: **17 s**; tiempo total desde el envío hasta el resultado: ~25 s (sin cola).
- La cuenta se leyó de `~/.qiskit/qiskit-ibm.json` (`QiskitRuntimeService()`); la API key no aparece en el código.

## Lecciones para un desarrollador clásico
1. La integración con PyTorch (`TorchConnector`) es directa: el circuito se usa como un `nn.Module` más y el bucle de entrenamiento es el de siempre.
2. El costo de simular y diferenciar el circuito domina todo. Con *parameter shift*, el tiempo crece con (n.º de parámetros) × (n.º de ejemplos), y esto condiciona el diseño experimental más que cualquier otra decisión.
3. Hay valores por defecto que cambian el significado de los resultados (la precisión de `EstimatorQNN`, la mitigación de Runtime). Hay que leer el código fuente, no solo la documentación.
4. Las APIs cambian rápido (V1→V2, clases→funciones, *executor* en Runtime). Fijar versiones en `requirements.txt` es obligatorio.
5. El acceso al hardware real es sencillo y barato para inferencia (segundos de QPU), pero inviable para entrenar con esta cuota.
