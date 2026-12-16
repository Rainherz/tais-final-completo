# Comparacion de frameworks: Qiskit + PyTorch vs Cirq

Versiones: qiskit 2.6.3, qiskit-machine-learning 0.9.1, cirq-core 1.8.0, torch 2.15.0.

## Equivalencia numerica (precision = 0)

Maximo |Δ| entre backends sobre 200 entradas aleatorias en [0, π] y pesos N(0, 1).

| config | max_abs_diff_expectation | max_abs_diff_gradient |
|---|---|---|
| k=4 L=2 | 8.9e-16 | 7.8e-16 |
| k=4 L=1 | 8.9e-16 | 7.8e-16 |
| k=6 L=2 | 1.2e-15 | 1.0e-15 |
| k=6 L=1 | 1.1e-15 | 1.1e-15 |
| k=4 L=2 sin entrelaz. | 1.0e-15 | 1.2e-15 |

## Costo por paso de entrenamiento

Mediana de forward + backward (BCE) con lote 32, k=4, L=2, precision 1/64, 1 hilo.

| backend | ms |
|---|---|
| Qiskit (EstimatorQNN + TorchConnector) | 1078.8 |
| Cirq (lote con cirq.unitary) | 41.0 |
| Cirq por muestra (port original, cirq.Simulator) | 2891.0 |

Evaluar el lote con la unitaria del ansatz es 70x mas rapido que el port original por muestra. La diferencia con Qiskit viene de esa estrategia (una unitaria compartida por todo el lote), no del simulador: EstimatorQNN enlaza y simula un circuito por muestra y por desplazamiento.

## Tamano del codigo de la capa cuantica

Lineas sin comentarios, docstrings ni blancos. Qiskit: `build_circuit` + `build_qnn_qiskit` (src/models.py). Cirq: src/qnn_cirq.py sin la referencia de tests `expectation_simulator`.

| qiskit | cirq |
|---|---|
| 32 | 79 |

## Validacion cruzada del hibrido (main, k=4, L=2, semilla 42)

_pendiente: correr run_all con QUANTUM_BACKEND=cirq_

## Piezas escritas a mano

| aspecto | Qiskit + PyTorch | Cirq |
|---|---|---|
| Circuito y ansatz | real_amplitudes de la biblioteca (reverse_linear) | ansatz RY + CNOT escrito a mano (Moment / CNOT) con simbolos sympy |
| QNN y gradiente | EstimatorQNN + ParamShiftEstimatorGradient (incluidos) | CirqQNN propio: lote por cirq.unitary y parameter shift escrito a mano |
| Integracion con PyTorch | TorchConnector (incluido) | puente autograd propio (torch.autograd.Function + CirqConnector) |
| Ruido de precision | precision de StatevectorEstimator (1/64 por defecto) | ruido gaussiano reproducido a mano, con semilla |
| Ruido calibrado / hardware | FakeFez (qiskit-ibm-runtime) e ibm_fez via IBM Runtime | sin backend falso calibrado equivalente; hardware Google de acceso restringido |
| Checkpoints | state_dict nativo (weight y _weights) | mismas claves para cargar los .pt de Qiskit |

El esfuerzo en horas por tarea se registra en annex/esfuerzo_frameworks.md.
