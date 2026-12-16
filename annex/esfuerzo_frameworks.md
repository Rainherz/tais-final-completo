# Esfuerzo por framework: Qiskit + PyTorch vs Cirq

Plantilla para registrar el esfuerzo de construir la misma capa híbrida con cada framework,
siguiendo las tablas 15.1–15.3 del capítulo 15 de *Quantum Software Engineering* (Springer,
2022). Complementa `results/tables/framework_comparison.md` (equivalencia numérica, costo por
paso y líneas de código, generados con `python -m src.compare_frameworks`) y la bitácora de
Qiskit en `bitacora_RQ4.md`.

Instrucciones: anotar horas reales (0.25 h de resolución), una fila por tarea; si una tarea no
aplica, escribir `n/a` y explicarlo en notas. Anotar quién la hizo para poder promediar.

## Entorno

| Componente | Qiskit | Cirq |
|---|---|---|
| Versiones | qiskit 2.6.3, qiskit-machine-learning 0.9.1, qiskit-aer 0.18.4 | cirq-core 1.8.0, sympy 1.14.0 |
| Python / torch | | |
| Equipo | | |
| Persona(s) | | |

## Tabla 1 — Esfuerzo por tarea (horas)

| Tarea | Horas Qiskit | Horas Cirq | Notas |
|---|---|---|---|
| Instalación y entorno | | | |
| Circuito: codificación por ángulos + ansatz | | | |
| Integración con PyTorch (capa / autograd) | | | |
| Gradientes (parameter shift) | | | |
| Ruido de precisión / simulación con ruido / hardware | | | |
| Depuración y verificación de equivalencia | | | |
| Documentación consultada | | | |
| **Total** | | | |

## Tabla 2 — Legibilidad y expresividad

Escala 1 (muy baja) a 5 (muy alta); justificar con un ejemplo del código.

| Criterio | Qiskit | Cirq | Notas |
|---|---|---|---|
| Legibilidad del circuito | | | |
| Expresividad (cuánto se escribe para lo mismo) | | | |
| Integración con PyTorch | | | |
| Facilidad de depuración | | | |
| Acceso a ruido calibrado / hardware | | | Cirq: sin equivalente de FakeFez; hardware Google restringido |

## Tabla 3 — Documentación y comunidad

| Recurso consultado | Qiskit (horas / utilidad 1–5) | Cirq (horas / utilidad 1–5) | Notas |
|---|---|---|---|
| Documentación oficial / API | | | |
| Tutoriales y ejemplos | | | |
| Foros, issues, Stack Overflow | | | |
| Código fuente de la biblioteca | | | |
| Asistentes de IA | | | |

## Observaciones

-
