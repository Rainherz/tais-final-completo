# Evidencia de la ejecución en IBM Quantum (anexo 5)

| Dato | Valor |
|---|---|
| Servicio | IBM Quantum Platform, `qiskit-ibm-runtime` 0.52.1, primitivo `EstimatorV2` |
| Backend | **ibm_fez** (IBM Heron r2, 156 qubits), elegido con `least_busy()` |
| Job ID | **`dcejt7dorb1c738u1q30`** |
| Fecha y hora de envío | 12/12/2026 07:31:25 (UTC−5, hora de Perú) |
| Estado | DONE |
| Uso de QPU | 17 s (0.2755 unidades de recurso) |
| Tiempo total (envío → resultado) | 23 s según IBM Quantum Platform, sin cola |
| Circuito | 4 qubits lógicos, codificación R<sub>Y</sub> + `real_amplitudes` (L = 2), observable Z sobre el qubit 0, transpilado con `optimization_level=1` |
| Muestras | 50 módulos de prueba de KC1 (fold 0), submuestra estratificada (17 defectuosos) |
| Shots | 1 024 por muestra |
| Mitigación | Configuración por defecto de `EstimatorV2`: el programa del job incluyó 16 aleatorizaciones (*twirling*) y circuitos de calibración de lectura |
| Modelo | Pesos entrenados en el simulador (`results/models/KC1_k4_L2_s42_f0.pt`); **no** se entrenó en hardware |

## Resultado (subconjunto de 50 muestras)

| Condición | MCC | F1 | Error medio ⟨Z⟩ vs exacto | Concordancia con el exacto |
|---|---|---|---|---|
| Simulador exacto | 0.175 | 0.438 | 0 | 100 % |
| ibm_fez (real) | 0.211 | 0.452 | 0.025 | 98 % (49/50) |

Archivos:
- `results/noise_hw/meta_KC1_k4_L2_s42_f0.json` — metadatos del job (backend, ID, fecha, profundidad, compuertas).
- `results/noise_hw/per_sample_KC1_k4_L2_s42_f0.csv` — ⟨Z⟩ y probabilidad por muestra en cada condición.
- `results/noise_hw/noise_hw.log` — registro de la ejecución.

## Capturas de pantalla
Tomadas por James Cordova en https://quantum.cloud.ibm.com/workloads:
- `annex/ibm_job_detalle.png` — detalle del job (usuario, backend, fecha, 17 s de QPU, 0.28 RUs).
- `annex/ibm_job_resultados.png` — resultados devueltos por el procesador.
- `annex/ibm_job_circuito.png` — circuito transpilado a las compuertas nativas (RZ, √X, CZ).

## Seguridad
La API key está guardada solo en la máquina local (`~/.qiskit/qiskit-ibm.json`, mediante
`QiskitRuntimeService.save_account`). No aparece en el código, el notebook, los anexos ni el
repositorio.
