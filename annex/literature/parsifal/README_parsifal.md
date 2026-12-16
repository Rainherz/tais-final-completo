# Registro de la revisión de literatura en Parsifal

Este archivo traslada a Parsifal (https://parsif.al) el protocolo de `../protocolo_revision.md`. Así, la revisión queda registrada con la herramienta que enseñó el docente, y sus exportaciones y capturas sirven como anexo.

**Regla de honestidad:** la búsqueda se ejecutó el 12/12/2026; Parsifal solo registra el proceso después. No se cambian fechas, cifras ni decisiones; si al registrar algo aparece un error, se corrige también en el protocolo y en el artículo.

## Archivos para importar (pestaña *Conducting → Search*, un archivo por fuente)

| Archivo | Fuente en Parsifal | Registros | Qué contiene |
|---|---|---|---|
| `01_arxiv_cadena_principal.bib` | arXiv | 6 | Resultados exactos de la cadena en la API de arXiv (ver `../arxiv_search_results.csv`) |
| `02_busqueda_complementaria.bib` | Google Scholar / *snowballing* | 4 | Anju y Judith 2024; Zhou et al. 2022; Bowles et al. 2024; capítulo 15 |
| `03_busqueda_rq4_frameworks.bib` | Búsqueda dirigida (RQ4) | 3 | LaRose 2019; Schönberger et al. 2022; Zhao et al. 2023 |

Los BibTeX se descargaron de arxiv.org/bibtex y de doi.org; no se escribieron a mano.

> **Corrección pendiente:** la búsqueda dirigida de la RQ4 ("Qiskit" AND "Cirq" AND (comparison OR portability)) aparece en el artículo (Sección III-B), pero no en `protocolo_revision.md`. Hay que agregarla al protocolo con su fecha y número de resultados, o quitarla del artículo.

## 1. Planning: lo que se escribe en cada campo

**Objetivo**
Identificar qué técnicas de computación cuántica se han aplicado a la predicción de defectos de software y a tareas cercanas, cómo se evaluaron frente a modelos clásicos y con qué costo. También se buscan comparaciones de frameworks de software cuántico.

**PICOC**

| Campo | Contenido |
|---|---|
| Population (población) | Módulos, *commits* o código fuente usados en predicción de defectos, bugs o vulnerabilidades |
| Intervention (intervención) | Aprendizaje automático cuántico (VQC, QNN, QSVC), recocido cuántico o métodos inspirados en lo cuántico |
| Comparison (comparación) | Modelos clásicos de aprendizaje automático |
| Outcome (resultado) | Desempeño (F1, MCC, AUC, recall), costo de cómputo y uso de hardware real |
| Context (contexto) | Estudios empíricos en simulador o hardware cuántico, 2018–2026 |

**Preguntas de investigación** (las del protocolo)
1. ¿Qué técnicas cuánticas, o inspiradas en lo cuántico, se han aplicado a la predicción de defectos y a tareas cercanas?
2. ¿Con qué datos, métricas y entornos (simulador o hardware) se evaluaron?
3. ¿Reportan ventaja frente a modelos clásicos? ¿Con qué costo?

**Palabras clave y sinónimos**

| Palabra clave | Sinónimos |
|---|---|
| quantum machine learning | quantum neural network; variational quantum; quantum support vector; quantum annealing |
| defect prediction | bug prediction; fault prediction; vulnerability detection |

**Cadena de búsqueda** (copiar tal cual)
```
("quantum machine learning" OR "quantum neural network" OR "variational quantum"
 OR "quantum support vector" OR "quantum annealing")
AND ("defect prediction" OR "bug prediction" OR "fault prediction" OR "vulnerability detection")
```

**Fuentes:** arXiv; Google Scholar y páginas de editoriales; *snowballing* hacia atrás; búsqueda dirigida para la RQ4.

**Criterios de selección**
- Inclusión 1: estudio primario que aplica computación cuántica (simulada o real), o un método inspirado en lo cuántico, a defectos, bugs o vulnerabilidades.
- Inclusión 2: estudio metodológico sobre cómo comparar QML con modelos clásicos, o el capítulo de referencia del curso.
- Inclusión 3: en inglés o español, publicado entre 2018 y 2026.
- Exclusión 1: coincide en los términos, pero no usa técnicas cuánticas.
- Exclusión 2: no tiene texto completo accesible ni datos verificables.

**Lista de evaluación de calidad** (Sí = 1, Parcial = 0.5, No = 0; son los criterios de la Tabla II del artículo, basados en Bowles et al.)
1. ¿Compara el modelo cuántico con al menos un modelo clásico?
2. ¿El modelo clásico recibe la misma entrada y tiene un tamaño comparable?
3. ¿Usa métricas adecuadas para datos desbalanceados (no solo la exactitud)?
4. ¿Reporta el costo de cómputo (tiempo, evaluaciones de circuito)?
5. ¿Indica si usó simulador o hardware, y con qué versiones?
6. ¿Usa datos públicos que permitan reproducir el estudio?

**Formulario de extracción** (las columnas de `../matriz_extraccion.csv`)
Tarea; técnica cuántica; ¿cuántico real?; datos; métricas; ejecución (simulador o hardware); hallazgo principal.

## 2. Conducting: pasos

1. *Search*: importar cada `.bib` en su fuente.
2. *Study selection*: aceptar o rechazar con el criterio que corresponda. El único rechazo del registro es Shimmi et al. 2025 (E10), por la exclusión 1. El capítulo del libro también trae la entrada del libro completo como `booktitle`; si Parsifal crea un duplicado, se marca como duplicado.
3. *Quality assessment*: responder las 6 preguntas por estudio. Es lo único nuevo respecto al protocolo, así que **se debe hacer leyendo los estudios**, no inventando las respuestas.
4. *Data extraction*: copiar las filas de la matriz.
   - La fila E9 (capítulo 15) debe corregirse antes. El capítulo no reporta el desempeño de los modelos; su hallazgo es que Qiskit facilita empezar gracias a sus abstracciones, que Cirq y TFQ están mejor estructurados y que los cambios de versión de Qiskit son un obstáculo.

## 3. Evidencia para el anexo

- Exportar el informe de la revisión desde *Reporting*, si la cuenta lo permite, y guardarlo junto a este archivo.
- Capturar las pantallas de *Planning*, del embudo de *Study selection* y de *Quality assessment*.
- En el artículo (Sección III-B), mencionar en una oración que el proceso se registró en Parsifal.
