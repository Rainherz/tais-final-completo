"""Build the annex document (entrega/anexos.docx) from the repository artifacts.

Run from the repository root or anywhere:
    python entrega/build_annex/build_annex.py [--pdf]

Content is pulled from annex/, results/ and entrega/build_slides/img/, so re-running the script
keeps the annexes in sync with the repository. --pdf also exports a PDF with LibreOffice.
"""
import argparse
import csv
import re
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "entrega" / "anexos.docx"
REPO_URL = "https://github.com/Rainherz/tais-final-completo"
FONT = "Times New Roman"
MONO = "Courier New"
ACCENT = RGBColor(0x7A, 0x1F, 0x2B)
TEAM = [
    ("Cordova Sellerico, James Seus", "jcordovas@unsa.edu.pe"),
    ("Huayhua Mayta, Ivan Rodrigo", "ihuayhuam@unsa.edu.pe"),
    ("Salhua Apfata, Cristian Roberto", "csalhuaa@unsa.edu.pe"),
    ("Vilca Quispe, Frank's Javier", "fvilcaqui@unsa.edu.pe"),
]


# --------------------------------------------------------------------------- #
# Low-level helpers
# --------------------------------------------------------------------------- #
def setup(doc):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.15
    for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
        h = doc.styles[name]
        h.font.name = FONT
        h.font.size = Pt(size)
        h.font.bold = True
        h.font.color.rgb = ACCENT if name == "Heading 1" else RGBColor(0x22, 0x22, 0x22)
        h.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        h.element.rPr.rFonts.set(qn("w:ascii"), FONT)
        h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            h.element.rPr.rFonts.attrib.pop(qn(attr), None)
        h.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
        h.paragraph_format.space_after = Pt(6)
        h.paragraph_format.keep_with_next = True
    footer = sec.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("Trabajo N.º 16 · Anexos · página ")
    run.font.size = Pt(9)
    field(footer, "PAGE", size=9)


def field(paragraph, instr, size=None):
    run = paragraph.add_run()
    if size:
        run.font.size = Pt(size)
    for tag, text in (("begin", None), (None, instr), ("separate", None), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    return run


INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*|<sub>[^<]+</sub>)")


def add_inline(paragraph, text, size=None, bold=False):
    """Minimal inline markdown: **bold**, *italic*, `code`, <sub>x</sub>."""
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**"):
            r = paragraph.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`"):
            r = paragraph.add_run(part[1:-1]); r.font.name = MONO
            r.font.size = Pt((size or 11) - 1.5)
            continue
        elif part.startswith("<sub>"):
            r = paragraph.add_run(part[5:-6]); r.font.subscript = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = paragraph.add_run(part[1:-1]); r.italic = True
        else:
            r = paragraph.add_run(part)
        if bold:
            r.bold = True
        if size:
            r.font.size = Pt(size)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def table(doc, header, rows, widths=None, size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        add_inline(c.paragraphs[0], h, size=size, bold=True)
        shade(c, "EEE4E6")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            add_inline(cells[i].paragraphs[0], str(v), size=size)
    for k, r in enumerate(t.rows):
        if k < len(t.rows) - 1:
            for c in r.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
        trPr = r._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit"); trPr.append(cant)
        for c in r.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
    if not widths:
        total = 16.6
        lens = [max(4.0, min(60.0, sum(len(str(r[i])) for r in [header] + list(rows)) / (len(rows) + 1)))
                for i in range(len(header))]
        clean = lambda v: re.sub(r"[*`]|<[^>]+>", "", str(v))
        mins = [0.35 + 0.021 * size * max(len(w) for r in [header] + list(rows) for w in clean(r[i]).split() or [""])
                for i in range(len(header))]
        widths = [total * l / sum(lens) for l in lens]
        for _ in range(10):   # raise narrow columns to their minimum, take the space from the others
            short = [i for i, w in enumerate(widths) if w < mins[i]]
            if not short:
                break
            for i in short:
                widths[i] = mins[i]
            free = [i for i in range(len(widths)) if i not in short and widths[i] > mins[i]]
            excess = sum(widths) - total
            pool = sum(widths[i] for i in free)
            for i in free:
                widths[i] -= excess * widths[i] / pool
    if widths:
        t.autofit = False
        for gc, w in zip(t._tbl.tblGrid.findall(qn("w:gridCol")), widths):
            gc.set(qn("w:w"), str(int(w * 567)))
        for r in t.rows:
            for c, w in zip(r.cells, widths):
                c.width = Cm(w)
    doc.add_paragraph()
    return t


def code_block(doc, lines):
    for i, line in enumerate(lines):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.left_indent = Cm(0.5)
        r = p.add_run(line if line else " ")
        r.font.name = MONO
        r.font.size = Pt(8.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def bullet(doc, text, numbered=None):
    if numbered:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.9)
        p.paragraph_format.first_line_indent = Cm(-0.5)
        p.add_run(f"{numbered}. ")
    else:
        p = doc.add_paragraph(style="List Bullet")
    add_inline(p, text)
    p.paragraph_format.space_after = Pt(2)
    return p


def para(doc, text, italic=False, size=None, align=None):
    p = doc.add_paragraph()
    add_inline(p, text, size=size)
    if italic:
        for r in p.runs:
            r.italic = True
    if align:
        p.alignment = align
    return p


def image(doc, path, caption, width_cm=16.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(caption); r.italic = True; r.font.size = Pt(9.5)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def markdown(doc, text, skip_title=True, base_level=2, drop_sections=()):
    """Render a small markdown subset: headings, tables, bullets, numbered lists, code, text."""
    lines = text.splitlines()
    i, skipping = 0, False
    while i < len(lines):
        line = lines[i].rstrip()
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            level, title = len(m.group(1)), m.group(2).strip()
            skipping = any(title.startswith(s) for s in drop_sections)
            if not skipping and not (skip_title and level == 1):
                doc.add_heading(title, level=min(base_level + level - 2, 3))
            i += 1
            continue
        if skipping:
            i += 1
            continue
        if line.startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(lines[i].rstrip()); i += 1
            code_block(doc, block)
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            table(doc, rows[0], rows[1:])
            continue
        if re.match(r"^\s*[-*]\s+", line):
            bullet(doc, re.sub(r"^\s*[-*]\s+", "", line)); i += 1
            continue
        if re.match(r"^\s*\d+\.\s+", line):
            num = re.match(r"^\s*(\d+)\.", line).group(1)
            bullet(doc, re.sub(r"^\s*\d+\.\s+", "", line), numbered=num); i += 1
            continue
        if not line.strip():
            i += 1
            continue
        buf = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||```|\s*[-*]\s|\s*\d+\.\s)", lines[i]):
            buf.append(lines[i].strip()); i += 1
        para(doc, " ".join(buf))


def read_csv(path):
    with open(path, encoding="utf-8-sig") as fh:
        return list(csv.reader(fh))


def annex(doc, n, title):
    page_break(doc)
    doc.add_heading(f"Anexo {n}. {title}", level=1)


# --------------------------------------------------------------------------- #
# Content
# --------------------------------------------------------------------------- #
def cover(doc):
    for _ in range(3):
        doc.add_paragraph()
    for txt, size, bold in [
        ("Universidad Nacional de San Agustín de Arequipa", 14, True),
        ("Facultad de Ingeniería de Producción y Servicios", 12, False),
        ("Escuela Profesional de Ingeniería de Sistemas", 12, False),
        ("", 12, False),
        ("Tópicos Avanzados en Ingeniería de Software (TAIS 2026-B)", 12, False),
        ("Trabajo N.º 16", 12, False),
        ("", 12, False),
        ("Inteligencia artificial híbrida clásico-cuántica para clasificación de defectos "
         "de software", 18, True),
        ("", 12, False),
        ("ANEXOS", 22, True),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(txt); r.font.size = Pt(size); r.bold = bold
        if txt == "ANEXOS":
            r.font.color.rgb = ACCENT
    for _ in range(3):
        doc.add_paragraph()
    for name, mail in TEAM:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.add_run(name).font.size = Pt(12)
        r = p.add_run(f"  ·  {mail}"); r.font.size = Pt(10.5)
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Arequipa, diciembre de 2026").font.size = Pt(12)


def index(doc):
    page_break(doc)
    doc.add_heading("Índice de anexos", level=1)
    rows = [
        ("1", "Repositorio y guía de reproducción", "Repositorio público, estructura y comandos"),
        ("2", "Código fuente y pruebas automáticas", "Módulos de src/, 48 pruebas, notebook"),
        ("3", "Resultados completos", "Validación cruzada, ablación y archivos de resultados"),
        ("4", "Revisión de literatura", "Protocolo, cadena de búsqueda y matriz de extracción"),
        ("5", "Evidencia de la ejecución en IBM Quantum", "Job en ibm_fez y resultados"),
        ("6", "Bitácora de ingeniería (RQ4)", "Problemas encontrados y lecciones"),
        ("7", "Comparación Qiskit + PyTorch frente a Cirq", "Equivalencia, costo, código y validación cruzada"),
        ("8", "Aplicación web de demostración", "Ejecución y capturas de pantalla"),
    ]
    table(doc, ["Anexo", "Título", "Contenido"], rows, widths=[1.6, 7.0, 8.0], size=10.5)
    para(doc, f"Todos los archivos citados están en el repositorio público {REPO_URL}. "
              "Las rutas se indican relativas a la raíz del repositorio.", italic=True, size=10)


def annex1(doc):
    annex(doc, 1, "Repositorio y guía de reproducción")
    para(doc, f"Repositorio público: **{REPO_URL}**")
    para(doc, "El repositorio contiene el código, los datos de resultados, los modelos entrenados, el "
              "artículo, la presentación y los generadores de ambos. Todo el experimento se reproduce "
              "con un solo comando, `python run_all.py`.")
    doc.add_heading("Estructura", level=2)
    code_block(doc, [
        "src/                 código del experimento (ver anexo 2)",
        "tests/               48 pruebas automáticas (pytest)",
        "run_all.py           reproduce todo el experimento con un solo comando",
        "demo/                aplicación web de demostración (FastAPI, anexo 8)",
        "notebooks/demo.ipynb recorrido explicado paso a paso",
        "results/             raw/ (CSV por fold), tables/, noise_hw/, models/, history/, logs/",
        "figures/             figuras del artículo (PNG 300 dpi y SVG)",
        "annex/               revisión de literatura, bitácora RQ4, evidencia IBM",
        "paper/, slides/      versiones originales del artículo y la presentación",
        "entrega/             versión final del artículo, presentación, anexos y generadores",
        "  build/             generador del artículo IEEE (build_paper.py)",
        "  build_slides/      generador de la presentación (build_slides.py)",
        "  build_annex/       generador de este documento (build_annex.py)",
    ])
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    start = readme.index("## Reproducir")
    end = readme.index("### Web de demostración")
    markdown(doc, readme[start:end].replace("## Reproducir", "## Cómo reproducir"), skip_title=False)


def annex2(doc):
    annex(doc, 2, "Código fuente y pruebas automáticas")
    rows = [
        ("src/data.py", "Carga de los .arff de NASA MDP y preprocesamiento por fold, sin fuga de datos"),
        ("src/models.py", "Circuito, EstimatorQNN + TorchConnector, MLP, regresión logística, Random Forest y bucle de entrenamiento"),
        ("src/qnn_cirq.py", "Backend Cirq de la capa cuántica (QUANTUM_BACKEND=cirq), adaptado del port de F. Vilca"),
        ("src/train.py", "Validación cruzada de 5 folds; guarda cada fold en CSV y es reanudable"),
        ("src/evaluate.py", "Métricas, tablas, prueba de Wilcoxon con δ de Cliff y figuras"),
        ("src/noise_hw.py", "RQ3: shots, ruido calibrado (FakeFez) y hardware real (ibm_fez)"),
        ("src/compare_frameworks.py", "RQ4: comparación Qiskit + PyTorch frente a Cirq"),
        ("src/benchmark_cost.py", "Medición del costo de entrenamiento en condiciones controladas"),
        ("src/train_test_gap.py", "Diagnóstico de sobreajuste (MCC en entrenamiento y en prueba)"),
        ("src/code_metrics.py", "Extractor de las 21 métricas de KC1 para funciones C/C++ (demo)"),
        ("src/figures.py", "Figuras del pipeline y del circuito"),
    ]
    table(doc, ["Archivo", "Función"], rows, widths=[4.6, 12.0], size=9.5)
    doc.add_heading("Pruebas automáticas", level=2)
    para(doc, "`python -m pytest tests/` ejecuta 48 pruebas, que pasan con Python 3.11 y "
              "cirq-core 1.7.0:")
    bullet(doc, "`tests/test_code_metrics.py` (26 pruebas): extractor de métricas C/C++, con casos límite "
                "como referencias T&&, tipos de retorno al final y comentarios previos a la firma.")
    bullet(doc, "`tests/test_quantum_backends.py` (22 pruebas): selección del backend, equivalencia numérica "
                "entre Qiskit y Cirq en el valor esperado y el gradiente para varias configuraciones, ruido de "
                "precisión, carga de checkpoints y conteo de líneas de código.")
    doc.add_heading("Notebook", level=2)
    para(doc, "`notebooks/demo.ipynb` recorre el trabajo paso a paso: datos de CM1, preprocesamiento sin "
              "fuga de datos, el circuito cuántico, la red híbrida en PyTorch, un entrenamiento corto "
              "comparado con un MLP del mismo tamaño, y ruido y hardware real.")


def annex3(doc):
    annex(doc, 3, "Resultados completos")
    para(doc, "Media ± desviación estándar sobre los 5 folds (semilla 42, k = 4 qubits, L = 2 capas). "
              "Fuente: `results/tables/main_results.csv`.")
    rows = read_csv(ROOT / "results/tables/main_results.csv")
    table(doc, rows[0], rows[1:], size=8.5)
    doc.add_heading("Ablación del circuito (CM1)", level=2)
    para(doc, "Fuente: `results/tables/ablation.csv`.")
    rows = read_csv(ROOT / "results/tables/ablation.csv")
    table(doc, rows[0], rows[1:], size=8.5)
    doc.add_heading("Archivos de resultados", level=2)
    for f, d in [
        ("results/raw/", "un CSV por experimento y dataset, con las métricas de cada fold y modelo"),
        ("results/tables/wilcoxon_main.csv", "pruebas de Wilcoxon y δ de Cliff de RQ1"),
        ("results/tables/cm1_3seeds_*.csv", "réplica de CM1 con tres semillas"),
        ("results/tables/cost_clean.csv", "costo de entrenamiento por modelo y dataset"),
        ("results/tables/train_test_gap.csv", "MCC en entrenamiento frente a prueba"),
        ("results/noise_hw/", "resultados de shots, ruido simulado y hardware real (anexo 5)"),
        ("results/models/", "pesos entrenados (.pt) y preprocesamiento (.pkl) de cada fold"),
    ]:
        bullet(doc, f"`{f}`: {d}.")


def annex4(doc):
    annex(doc, 4, "Revisión de literatura")
    markdown(doc, (ROOT / "annex/literature/protocolo_revision.md").read_text(encoding="utf-8"))
    doc.add_heading("Matriz de extracción", level=2)
    para(doc, "Columnas principales; la matriz completa está en "
              "`annex/literature/matriz_extraccion.xlsx`.")
    rows = read_csv(ROOT / "annex/literature/matriz_extraccion.csv")
    head = rows[0]
    keep = [head.index(c) for c in ("ID", "Ref", "Tarea", "Tecnica_cuantica", "Ejecucion", "Hallazgo")]
    labels = ["ID", "Referencia", "Tarea", "Técnica cuántica", "Ejecución", "Hallazgo principal"]
    table(doc, labels, [[r[k] for k in keep] for r in rows[1:] if any(r)],
          widths=[0.9, 3.4, 2.4, 3.2, 1.8, 4.9], size=7.5)
    doc.add_heading("Archivos de Parsifal", level=2)
    para(doc, "Las referencias de la búsqueda se exportaron en BibTeX para registrarlas en Parsifal "
              "(`annex/literature/parsifal/`):")
    for f, d in [("01_arxiv_cadena_principal.bib", "resultados de la cadena principal en arXiv"),
                 ("02_busqueda_complementaria.bib", "estudios agregados por búsqueda web y snowballing"),
                 ("03_busqueda_rq4_frameworks.bib", "búsqueda dirigida de comparaciones de frameworks")]:
        bullet(doc, f"`{f}`: {d}.")


def annex5(doc):
    annex(doc, 5, "Evidencia de la ejecución en IBM Quantum")
    text = (ROOT / "annex/evidencia_IBM_Quantum.md").read_text(encoding="utf-8")
    markdown(doc, text, drop_sections=("Capturas de pantalla", "Captura de pantalla"))
    doc.add_heading("Capturas de IBM Quantum Platform", level=2)
    for name, cap in [
        ("ibm_job_detalle.png", "Figura A5.1. Detalle del job dcejt7dorb1c738u1q30: usuario James Cordova, "
                                "ibm_fez, 12/12/2026 7:31 a. m., 17 s de QPU y 0.28 RUs."),
        ("ibm_job_resultados.png", "Figura A5.2. Resultados devueltos por el procesador (frecuencia por bit)."),
        ("ibm_job_circuito.png", "Figura A5.3. Circuito transpilado a las compuertas nativas de ibm_fez "
                                 "(RZ, √X y CZ)."),
    ]:
        path = ROOT / "annex" / name
        if path.exists():
            image(doc, path, cap)


def annex6(doc):
    annex(doc, 6, "Bitácora de ingeniería (RQ4)")
    markdown(doc, (ROOT / "annex/bitacora_RQ4.md").read_text(encoding="utf-8"))


def annex7(doc):
    annex(doc, 7, "Comparación Qiskit + PyTorch frente a Cirq")
    text = (ROOT / "results/tables/framework_comparison.md").read_text(encoding="utf-8")
    text = re.sub(r"\n## Validacion cruzada.*?(?=\n## )", "\n", text, flags=re.S)
    text = text.replace("El esfuerzo en horas por tarea se registra en annex/esfuerzo_frameworks.md.", "")
    for old, new in {"Comparacion": "Comparación", "numerica": "numérica", "Maximo": "Máximo",
                     "precision": "precisión", "Tamano del codigo de la capa cuantica":
                     "Tamaño del código de la capa cuántica", "Lineas": "Líneas", "mas rapido": "más rápido",
                     "simbolos": "símbolos", "aleatorias": "aleatorias", "diferencia": "diferencia",
                     "estrategia": "estrategia", "simulador": "simulador", "Validacion": "Validación",
                     "Integracion": "Integración", "Ruido de precisión": "Ruido de precisión",
                     "sin entrelaz.": "sin entrelaz.", "via IBM": "vía IBM"}.items():
        text = text.replace(old, new)
    markdown(doc, text)
    doc.add_heading("Validación cruzada del híbrido con cada backend", level=2)
    para(doc, "MCC y F1 medios del modelo híbrido en los 5 folds (k = 4, L = 2, semilla 42). Fuente: "
              "`results/raw/main_*_k4_L2_s42.csv` (Qiskit) y `main_*_k4_L2_s42_cirq.csv` (Cirq).")
    rows = []
    for ds in ("CM1", "KC1", "PC1"):
        vals = []
        for suf in ("", "_cirq"):
            data = [r for r in csv.DictReader(open(ROOT / f"results/raw/main_{ds}_k4_L2_s42{suf}.csv",
                                                     encoding="utf-8")) if r["model"] == "H"]
            mcc = sum(float(r["MCC"]) for r in data) / len(data)
            f1 = sum(float(r["F1"]) for r in data) / len(data)
            vals += [f"{mcc:.3f}", f"{f1:.3f}"]
        rows.append([ds, vals[0], vals[2], vals[1], vals[3]])
    table(doc, ["Dataset", "MCC Qiskit", "MCC Cirq", "F1 Qiskit", "F1 Cirq"], rows, size=10)
    para(doc, "Las diferencias entre backends (a lo sumo 0.009 en MCC) son mucho menores que la desviación "
              "entre folds (0.06 a 0.22).", size=10)


def annex8(doc):
    annex(doc, 8, "Aplicación web de demostración")
    para(doc, "La demo es una aplicación web local (FastAPI) que carga los modelos entrenados. "
              "No envía trabajos a IBM Quantum: para las 50 muestras de KC1 ejecutadas en ibm_fez muestra "
              "el resultado guardado del experimento.")
    code_block(doc, ["python -m uvicorn demo.app:app --port 8000",
                     "# abrir http://127.0.0.1:8000 (el arranque tarda unos 35 s)"])
    img = ROOT / "entrega/build_slides/img"
    doc.add_heading("Predicción de un módulo", level=2)
    para(doc, "Se elige el dataset, el fold y un módulo de prueba. La página muestra la probabilidad de "
              "defecto de los cuatro modelos, si cada uno acierta o se equivoca, los ángulos que entran "
              "al circuito, el valor de ⟨Z0⟩ y, si la muestra corrió en hardware, el resultado de ibm_fez.")
    image(doc, img / "demo_predict.png", "Figura A8.1. Módulo #1 de KC1 (defectuoso): el híbrido da 35.6 % "
                                         "en simulador y 35.0 % en ibm_fez.")
    doc.add_heading("Evaluación de todo el fold", level=2)
    para(doc, "Cada línea vertical es un módulo y cada fila un modelo, coloreados según el tipo de acierto o "
              "error, con la matriz de confusión, el MCC, el recall y el F1 de cada modelo. La última fila "
              "corresponde a las 50 muestras ejecutadas en ibm_fez.")
    image(doc, img / "demo_fold.png", "Figura A8.2. Evaluación del fold 1 de KC1 (233 módulos).", width_cm=15.0)
    doc.add_heading("Probar con código propio (C/C++)", level=2)
    para(doc, "Se pega una función en C o C++; `src/code_metrics.py` calcula las 21 métricas del esquema de "
              "KC1 y los cuatro modelos de KC1 devuelven una probabilidad promediada sobre los cinco folds. "
              "El código solo se analiza como texto: no se compila ni se ejecuta.")
    image(doc, img / "demo_code.png", "Figura A8.3. Búsqueda binaria en C: los cuatro modelos la marcan "
                                      "como riesgo alto.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true")
    args = ap.parse_args()
    doc = Document()
    setup(doc)
    cover(doc)
    index(doc)
    for fn in (annex1, annex2, annex3, annex4, annex5, annex6, annex7, annex8):
        fn(doc)
    doc.save(OUT)
    print("DOCX:", OUT)
    if args.pdf:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(OUT.parent),
                        str(OUT)], check=True, capture_output=True)
        print("PDF:", OUT.with_suffix(".pdf"))


if __name__ == "__main__":
    main()
