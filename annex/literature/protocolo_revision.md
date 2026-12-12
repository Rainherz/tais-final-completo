# Protocolo de la revisión de literatura (búsqueda sistemática ligera)

**Fecha de ejecución:** 12 de diciembre de 2026
**Periodo cubierto:** 2018–2026

## 1. Preguntas que guían la revisión
1. ¿Qué técnicas de computación cuántica (o inspiradas en lo cuántico) se han aplicado a la predicción de defectos de software y a tareas cercanas (bugs, vulnerabilidades)?
2. ¿Con qué datos, métricas y entornos (simulador o hardware) se evaluaron?
3. ¿Reportan ventaja frente a modelos clásicos? ¿Con qué costo?

## 2. Fuentes
| Fuente | Forma de consulta | Observación |
|---|---|---|
| arXiv | API pública `export.arxiv.org/api/query` (consulta reproducible, ver `arxiv_query.txt`) | Fuente principal: casi todos los trabajos de QML en ingeniería de software aparecen primero en arXiv |
| Buscador web académico (Google Scholar y páginas de las editoriales) | Búsqueda manual con los mismos términos | Para localizar las versiones publicadas (Springer, Nature) y estudios fuera de arXiv |
| *Snowballing* hacia atrás | Referencias de Nadim et al. (2024, 2025) y de las revisiones de Zhao (2025) y Mandal et al. (2025) | Para completar los estudios relacionados |

IEEE Xplore, ACM DL y Scopus **no** se consultaron directamente porque el grupo no tiene acceso institucional automatizado. Esto se declara como amenaza a la validez (puede faltar algún estudio que solo esté en esas bases).

## 3. Cadena de búsqueda
```
("quantum machine learning" OR "quantum neural network" OR "variational quantum"
 OR "quantum support vector" OR "quantum annealing")
AND
("defect prediction" OR "bug prediction" OR "fault prediction" OR "vulnerability detection")
```

## 4. Criterios
**Inclusión**
- Estudios primarios que aplican computación cuántica (simulada o en hardware), o métodos inspirados en lo cuántico, a la predicción de defectos o bugs o a la detección de vulnerabilidades.
- Estudios metodológicos sobre cómo comparar QML frente a modelos clásicos, y el capítulo de referencia del curso.
- En inglés o español, 2018–2026.

**Exclusión**
- Trabajos que solo coinciden en los términos pero no usan técnicas cuánticas.
- Documentos sin texto completo accesible o sin datos verificables.

## 5. Resultados del proceso
| Etapa | N.º |
|---|---|
| Resultados de arXiv con la cadena | 6 |
| Excluidos por título y resumen (sin técnica cuántica) | 1 |
| Agregados por búsqueda web y *snowballing* | 4 |
| **Estudios incluidos en la matriz** | **9** |

La matriz completa está en `matriz_extraccion.xlsx` (y `.csv`). La lista cruda de arXiv está en `arxiv_search_results.csv`.

## 6. Síntesis breve
- Hay **muy pocos** estudios de QML aplicados directamente a predicción de defectos (E1, E2, E3), casi todos del mismo grupo (Universidad de Saskatchewan).
- Los métodos de **kernel** (QSVC) son los que mejor rinden; el **VQC** (circuito variacional, el más parecido a nuestro modelo) queda claramente por debajo de los clásicos en E1.
- Cuando hay ventaja, es pequeña y depende de condiciones (pocos datos); el costo de cómputo es muy alto (E1: >100 h en un dataset de 682 instancias).
- Solo E3 usa hardware cuántico real (recocido D-Wave), y lo hace para seleccionar características, no para clasificar.
- Ningún estudio incluido usa una red híbrida conectada a un framework de deep learning (TorchConnector) ni evalúa en hardware de compuertas de IBM. Esa es la brecha que cubre este trabajo.
- E8 advierte que los benchmarks de QML suelen ser favorables al modelo cuántico por diseño, y que los modelos clásicos simples tienden a ganar; por eso este trabajo usa comparaciones con el mismo número de características y de parámetros.
