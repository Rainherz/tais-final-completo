"""Builds the final course presentation (entrega/presentacion_final.pptx) on the TAIS 2026 template.

Trabajo N.º 16: Inteligencia artificial híbrida clásico-cuántica para clasificación de defectos.

- Uses the template cover, clones the "Título y objetos" slide (logos, line, footer) for content
  and keeps the "Gracias..." slide at the end.
- Figures and result tables are local copies (img/, data/) taken from the project repository
  (JamesCordova/tais-final: figures/, results/tables/, results/noise_hw/).
- Every slide carries speaker notes.

Run:  python build_slides.py   (needs python-pptx, pandas)
Optional: REPO=/path/to/tais-final to recompute the C/C++ demo metrics with src/code_metrics.py.
"""
from __future__ import annotations

import copy
import os
import re
import sys

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
DATA = os.path.join(HERE, "data")
TEMPLATE = os.path.join(HERE, "Plantilla_diapositivas-TAIS-2026.pptx")
OUT = os.path.join(os.path.dirname(HERE), "presentacion_final.pptx")

TITLE = "Inteligencia artificial híbrida clásico-cuántica para clasificación de defectos de software"
SHORT = "Trabajo N.º 16 · IA híbrida clásico-cuántica para clasificación de defectos"
TEAM = ["Cordova Sellerico, James Seus", "Huayhua Mayta, Ivan Rodrigo",
        "Salhua Apfata, Cristian Roberto", "Vilca Quispe, Frank’s Javier"]

ACCENT = RGBColor(0x7A, 0x1F, 0x2B)     # UNSA maroon (template logo)
ACCENT_SOFT = RGBColor(0xF6, 0xEE, 0xEF)
VIOLET = RGBColor(0x4B, 0x3F, 0x8F)     # quantum / hybrid
VIOLET_SOFT = RGBColor(0xEF, 0xED, 0xF7)
DARK = RGBColor(0x22, 0x22, 0x22)
GRAY = RGBColor(0x5A, 0x5A, 0x5A)
LIGHT = RGBColor(0xF3, 0xF3, 0xF3)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BODY_FONT = "Arial"
MONO_FONT = "Courier New"
# series colors match the repository figures (matplotlib tab10)
MODEL_COLORS = {"Híbrido": "9467BD", "MLP": "1F77B4", "RegLog": "2CA02C", "RF": "FF7F0E"}

# usable content area of the template content slide (cm); slide = 33.87 x 19.05
L0, T0, R0, B0 = 2.3, 3.2, 31.6, 16.9
W0 = R0 - L0


# --------------------------------------------------------------------------- template helpers
def clone_slide(prs, src):
    new = prs.slides.add_slide(src.slide_layout)
    for shp in list(new.shapes):
        shp._element.getparent().remove(shp._element)
    rid_map = {}
    for rel in src.part.rels.values():
        if "image" in rel.reltype:
            rid_map[rel.rId] = new.part.relate_to(rel._target, rel.reltype)
    for shp in src.shapes:
        el = copy.deepcopy(shp._element)
        for blip in el.iter(qn("a:blip")):
            rid = blip.get(qn("r:embed"))
            if rid in rid_map:
                blip.set(qn("r:embed"), rid_map[rid])
        new.shapes._spTree.insert_element_before(el, "p:extLst")
    return new


def delete_slide(prs, slide):
    lst = prs.slides._sldIdLst
    for sid in list(lst):
        if prs.part.related_part(sid.rId) is slide.part:
            prs.part.drop_rel(sid.rId)
            lst.remove(sid)
            return


def move_to_end(prs, slide):
    lst = prs.slides._sldIdLst
    for sid in list(lst):
        if prs.part.related_part(sid.rId) is slide.part:
            lst.remove(sid)
            lst.append(sid)
            return


def shape(slide, name):
    for s in slide.shapes:
        if s.name == name:
            return s
    raise KeyError(name)


def set_footer(slide):
    tf = shape(slide, "Subtítulo 2").text_frame
    tf.paragraphs[0].runs[0].text = SHORT
    for r in tf.paragraphs[0].runs[1:]:
        r.text = ""


def set_title(slide, text, size=30):
    t = shape(slide, "Título 1")
    t.text_frame.text = text
    for p in t.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(size)
            r.font.bold = True
            r.font.color.rgb = ACCENT


def remove_body(slide):
    b = shape(slide, "Marcador de contenido 2")
    b._element.getparent().remove(b._element)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# --------------------------------------------------------------------------- drawing helpers
def _runs(p, txt, size, color=DARK, bold=False, italic=False, font=BODY_FONT, accent=ACCENT):
    """Adds runs to paragraph p; **text** becomes bold in the accent color."""
    for tok in re.split(r"(\*\*[^*]+\*\*)", txt):
        if not tok:
            continue
        r = p.add_run()
        strong = tok.startswith("**")
        r.text = tok[2:-2] if strong else tok
        f = r.font
        f.size = Pt(size)
        f.name = font
        f.bold = bold or strong
        f.italic = italic
        f.color.rgb = accent if strong else color


def _no_bullet(p, indent=0):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(indent))
    pPr.set("indent", "0")
    for el in list(pPr):
        if el.tag in (qn("a:buChar"), qn("a:buAutoNum"), qn("a:buNone")):
            pPr.remove(el)
    pPr.insert(0, pPr.makeelement(qn("a:buNone"), {}))


def _bullet(p, level=0, char="•", color="7A1F2B"):
    pPr = p._p.get_or_add_pPr()
    mar = 342900 + level * 342900
    pPr.set("marL", str(mar))
    pPr.set("indent", str(-285750))
    for el in list(pPr):
        if el.tag in (qn("a:buChar"), qn("a:buAutoNum"), qn("a:buNone"), qn("a:buClr"), qn("a:buFont")):
            pPr.remove(el)
    clr = pPr.makeelement(qn("a:buClr"), {})
    srgb = clr.makeelement(qn("a:srgbClr"), {"val": color})
    clr.append(srgb)
    font = pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"})
    bu = pPr.makeelement(qn("a:buChar"), {"char": char if level == 0 else "–"})
    pPr.append(clr)
    pPr.append(font)
    pPr.append(bu)


def text(slide, x, y, w, h, items, size=18, color=DARK, bullets=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space_after=6, bold=False, italic=False, font=BODY_FONT, line=None):
    """items: str or list of str / (str, level). Positions in cm."""
    tb = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = Cm(0.1)
    tf.margin_top = tf.margin_bottom = Cm(0.05)
    tf.vertical_anchor = anchor
    if isinstance(items, str):
        items = [items]
    for i, it in enumerate(items):
        txt, lvl = (it, 0) if isinstance(it, str) else it
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        if line:
            p.line_spacing = line
        sz = size - 2 * lvl
        _runs(p, txt, sz, color=color, bold=bold, italic=italic, font=font)
        if bullets:
            _bullet(p, lvl)
        else:
            _no_bullet(p)
    return tb


def box(slide, x, y, w, h, fill=ACCENT_SOFT, line=None, radius=True):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                 Cm(x), Cm(y), Cm(w), Cm(h))
    if radius:
        shp.adjustments[0] = 0.08
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    shp.text_frame.text = ""
    return shp


def card(slide, x, y, w, h, head, body, fill=ACCENT_SOFT, head_color=ACCENT, size=15, head_size=18,
         bullets=False):
    box(slide, x, y, w, h, fill=fill)
    text(slide, x + 0.4, y + 0.3, w - 0.8, 1.2, head, size=head_size, bold=True, color=head_color)
    text(slide, x + 0.4, y + 1.45, w - 0.8, h - 1.7, body, size=size, bullets=bullets, space_after=4)


def stat(slide, x, y, w, number, label, color=ACCENT, fill=ACCENT_SOFT, num_size=38, lab_size=13, h=3.6):
    box(slide, x, y, w, h, fill=fill)
    text(slide, x + 0.2, y + 0.25, w - 0.4, 1.7, number, size=num_size, bold=True, color=color,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.3, y + 2.0, w - 0.6, h - 2.1, label, size=lab_size, color=GRAY,
         align=PP_ALIGN.CENTER, space_after=0)


def badge(slide, x, y, d, label, fill=ACCENT, size=16):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Cm(x), Cm(y), Cm(d), Cm(d))
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    c.shadow.inherit = False
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    _runs(p, label, size, color=WHITE, bold=True)
    return c


def arrow(slide, x, y, w, h, fill=GRAY):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Cm(x), Cm(y), Cm(w), Cm(h))
    a.fill.solid()
    a.fill.fore_color.rgb = fill
    a.line.fill.background()
    a.shadow.inherit = False
    return a


def picture(slide, path, x, y, w=None, h=None, center_in=None):
    """Fits the image inside (w, h) keeping aspect; optionally centers it in a w-wide band."""
    with Image.open(path) as im:
        ar = im.width / im.height
    ww = w if w is not None else 100
    hh = h if h is not None else 100
    pw = min(ww, hh * ar)
    ph = pw / ar
    px = x + (ww - pw) / 2 if center_in else x
    py = y + (hh - ph) / 2 if center_in == "both" else y
    return slide.shapes.add_picture(path, Cm(px), Cm(py), Cm(pw), Cm(ph))


def caption(slide, x, y, w, txt, size=12):
    return text(slide, x, y, w, 1.0, txt, size=size, color=GRAY, italic=True, align=PP_ALIGN.CENTER)


def table(slide, header, rows, x, y, w, col_w=None, size=14, row_h=0.9, first_bold=True,
          head_fill=ACCENT, highlight_rows=(), align_first=PP_ALIGN.LEFT):
    gs = slide.shapes.add_table(len(rows) + 1, len(header), Cm(x), Cm(y), Cm(w), Cm(row_h * (len(rows) + 1)))
    tb = gs.table
    tblPr = gs._element.graphic.graphicData.tbl.tblPr
    # drop the default table style banding to control fills explicitly
    tblPr.set("bandRow", "0")
    tblPr.set("firstRow", "0")

    def fmt(cell, v, bold=False, color=DARK, fill=WHITE, align=PP_ALIGN.CENTER):
        cell.text = ""
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        _runs(p, str(v), size, color=color, bold=bold)
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
        cell.margin_left = cell.margin_right = Cm(0.15)
        cell.margin_top = cell.margin_bottom = Cm(0.05)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE

    for j, h in enumerate(header):
        fmt(tb.cell(0, j), h, bold=True, color=WHITE, fill=head_fill,
            align=align_first if j == 0 else PP_ALIGN.CENTER)
    for i, row in enumerate(rows):
        fill = ACCENT_SOFT if i in highlight_rows else (LIGHT if i % 2 == 0 else WHITE)
        for j, v in enumerate(row):
            fmt(tb.cell(i + 1, j), v, bold=(j == 0 and first_bold), fill=fill,
                align=align_first if j == 0 else PP_ALIGN.CENTER)
    if col_w:
        for j, cw in enumerate(col_w):
            tb.columns[j].width = Cm(cw)
    for r in tb.rows:
        r.height = Cm(row_h)
    return tb


# --------------------------------------------------------------------------- data
def mean_of(cell: str) -> float:
    return float(str(cell).split("±")[0])


def load():
    main = pd.read_csv(os.path.join(DATA, "main_results.csv"))
    main["Modelo"] = main["Modelo"].replace({"Híbrido (Qiskit)": "Híbrido", "MLP clásico": "MLP",
                                             "Reg. logística": "RegLog", "Random Forest": "RF"})
    abl = pd.read_csv(os.path.join(DATA, "ablation.csv"))
    cost = pd.read_csv(os.path.join(DATA, "cost_clean.csv"))
    wil = pd.read_csv(os.path.join(DATA, "wilcoxon_main.csv"))
    hw = pd.read_csv(os.path.join(DATA, "summary_KC1_k4_L2_s42_f0.csv"))
    return main, abl, cost, wil, hw


DEMO_CODE = """int buscar(const int *v, int n, int x) {
    int lo = 0, hi = n - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        if (v[mid] == x)
            return mid;
        else if (v[mid] < x)
            lo = mid + 1;
        else
            hi = mid - 1;
    }
    return -1;
}"""

# Output of src/code_metrics.extract_metrics(DEMO_CODE) at build time (fallback if REPO is not set)
DEMO_METRICS_FALLBACK = {
    "LOC_TOTAL": 13, "LOC_EXECUTABLE": 10, "CYCLOMATIC_COMPLEXITY": 4, "DESIGN_COMPLEXITY": 4,
    "ESSENTIAL_COMPLEXITY": 1, "BRANCH_COUNT": 7, "NUM_OPERATORS": 47, "NUM_OPERANDS": 29,
    "NUM_UNIQUE_OPERATORS": 19, "NUM_UNIQUE_OPERANDS": 10, "HALSTEAD_LENGTH": 76,
    "HALSTEAD_VOLUME": 369.21, "HALSTEAD_DIFFICULTY": 27.55, "HALSTEAD_EFFORT": 10171.64,
}


def demo_metrics():
    repo = os.environ.get("REPO")
    if repo:
        sys.dont_write_bytecode = True
        sys.path.insert(0, repo)
        try:
            from src.code_metrics import extract_metrics  # type: ignore
            m = extract_metrics(DEMO_CODE)
            return {k: m[k] for k in DEMO_METRICS_FALLBACK}
        except Exception as exc:  # pragma: no cover - fallback keeps the build reproducible
            print("code_metrics unavailable, using fallback:", exc)
    return DEMO_METRICS_FALLBACK


def fmt_num(v):
    v = float(v)
    if v.is_integer():
        return f"{int(v):,}".replace(",", " ")
    return f"{v:,.2f}".replace(",", " ")


# --------------------------------------------------------------------------- slides
def main():
    main_df, abl, cost, wil, hw = load()
    mcc = {(r.Dataset, r.Modelo): mean_of(r.MCC) for r in main_df.itertuples()}
    DS = ["CM1", "KC1", "PC1"]
    MODELS = ["Híbrido", "MLP", "RegLog", "RF"]
    c42 = cost[(cost.k == 4) & (cost.L == 2)].set_index(["dataset", "model"])
    tr = lambda d, m: float(c42.loc[(d, m), "train_secs_15ep"])
    hw_row = hw[(hw.Alcance == "subconjunto hardware") & (hw.Condicion == "hardware")].iloc[0]
    full = hw[hw.Alcance == "prueba completa"].set_index("Condicion")
    min_p = wil.p_valor.min()

    prs = Presentation(TEMPLATE)
    slides = list(prs.slides)
    cover, model_slide, thanks = slides[0], slides[1], slides[9]

    def new(title, keep_body=False, size=30):
        s = clone_slide(prs, model_slide)
        set_title(s, title, size)
        set_footer(s)
        if not keep_body:
            remove_body(s)
        return s

    # ---- 1. cover -----------------------------------------------------------------
    runs = cover.shapes[0].text_frame.paragraphs[0].runs
    runs[2].text = "Trabajo Final – Curso TAIS 2026 B · Trabajo N.º 16"
    runs[3].text = f"“{TITLE}”"
    runs[3].font.size = Pt(28)
    runs[4].text = "Presentado por: " + " · ".join(TEAM[:2])
    runs[4].font.size = Pt(20)
    r_el = runs[4]._r
    br = r_el.makeelement(qn("a:br"), {})
    r2 = copy.deepcopy(r_el)
    r2.find(qn("a:t")).text = " · ".join(TEAM[2:])
    r_el.addnext(br)
    br.addnext(r2)
    runs[5].text = "Diciembre, 2026"
    notes(cover, "Buenos días. Somos el grupo del Trabajo N.º 16 del curso TAIS 2026-B. Presentamos un "
                 "clasificador híbrido clásico-cuántico para predecir qué módulos de software tienen defectos, "
                 "tomando como referencia el capítulo 15 del libro Quantum Software Engineering (Springer, 2022). "
                 "El objetivo no es vender una ventaja cuántica, sino medir con honestidad qué aporta hoy.")

    # ---- 2. agenda -------------------------------------------------------------------
    s = new("Agenda")
    agenda = ["Problema: predicción de defectos", "¿Por qué cuántica? Feynman y la era NISQ",
              "Capítulo 15 y preguntas de investigación", "Método: pipeline, circuito y protocolo",
              "Resultados: desempeño, configuración, costo y hardware", "RQ4: Qiskit frente a Cirq",
              "Demostración: aplicación web y código C/C++", "Amenazas, conclusiones y trabajo futuro"]
    cw, ch, gx, gy = 14.0, 2.65, 1.3, 0.55
    for i, item in enumerate(agenda):
        col, row = divmod(i, 4)
        x = L0 + col * (cw + gx)
        y = T0 + 0.3 + row * (ch + gy)
        box(slide=s, x=x, y=y, w=cw, h=ch, fill=ACCENT_SOFT if col == 0 else VIOLET_SOFT)
        badge(s, x + 0.45, y + (ch - 1.6) / 2, 1.6, str(i + 1), fill=ACCENT if col == 0 else VIOLET, size=18)
        text(s, x + 2.4, y, cw - 2.7, ch, item, size=18, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "La presentación sigue el orden del artículo. Primero el problema y la motivación cuántica; luego "
             "el capítulo 15, que es nuestra referencia, y las cuatro preguntas de investigación. Después el método, "
             "los resultados de cada pregunta, la comparación entre Qiskit y Cirq, una demostración y, al final, "
             "las amenazas a la validez y las conclusiones.")

    # ---- 3. problem ----------------------------------------------------------------------
    s = new("Problema: predecir defectos de software")
    text(s, L0, T0 + 0.2, 13.6, 13.0, [
        "Un defecto cuesta más cuanto más tarde se detecta",
        "No hay tiempo para probar todo con la misma profundidad",
        "**Predicción de defectos (SDP):** estimar qué módulos son propensos a fallar a partir de métricas estáticas",
        ("LOC, complejidad ciclomática de McCabe, métricas de Halstead", 1),
        "Clases **desbalanceadas**: la exactitud engaña → MCC como métrica principal",
    ], size=18, bullets=True, space_after=10)
    rows = [["CM1", "327", "37", "42", "12.8 %"],
            ["KC1", "1 162", "21", "294", "25.3 %"],
            ["PC1", "679", "37", "55", "8.1 %"]]
    text(s, 16.8, T0 + 0.2, 14.8, 1.0, "NASA MDP, versión limpia D'' (Shepperd et al., 2013)",
         size=15, bold=True, color=ACCENT)
    table(s, ["Conjunto", "Módulos", "Métricas", "Defectuosos", "%"], rows, 16.8, T0 + 1.4, 14.8,
          col_w=[2.9, 2.8, 2.7, 3.7, 2.7], size=14, row_h=1.15)
    box(s, 16.8, 10.6, 14.8, 4.2, fill=VIOLET_SOFT)
    text(s, 17.3, 10.9, 13.8, 3.6, [
        "En PC1, predecir siempre “sin defecto” daría **92 % de exactitud** con MCC = 0.",
        "KC1 proviene de código C++: por eso la demo acepta funciones C/C++."],
        size=15, space_after=8)
    notes(s, "La predicción de defectos permite enfocar las pruebas en los módulos de mayor riesgo usando métricas "
             "estáticas como líneas de código, complejidad de McCabe y Halstead. Usamos tres conjuntos de NASA MDP en "
             "su versión limpia, sin duplicados. Están desbalanceados: en PC1 solo el 8 % de los módulos es defectuoso, "
             "así que un clasificador trivial tendría 92 % de exactitud. Por eso usamos MCC, F1, AUC y recall.")

    # ---- 4. why quantum ---------------------------------------------------------------------
    s = new("¿Por qué cuántica? De Feynman a la era NISQ")
    card(s, L0, T0 + 0.2, 14.0, 7.6, "Feynman (1982): la motivación",
         ["La naturaleza es cuántica: simularla con computadoras clásicas crece de forma exponencial",
          "Propone usar sistemas cuánticos controlables para computar",
          "Origen de la idea de computadora cuántica"], size=17, bullets=True)
    card(s, L0 + 15.3, T0 + 0.2, 14.0, 7.6, "Preskill (2018): la realidad NISQ",
         ["Noisy Intermediate-Scale Quantum: decenas a cientos de qubits con ruido",
          "El ruido limita la profundidad de los circuitos",
          "Ruta práctica: algoritmos **híbridos** clásico-cuánticos variacionales"],
         fill=VIOLET_SOFT, head_color=VIOLET, size=17, bullets=True)
    box(s, L0, 11.6, W0 - 0.0, 3.3, fill=LIGHT)
    badge(s, L0 + 0.5, 12.25, 2.0, "→", fill=ACCENT, size=22)
    text(s, L0 + 3.0, 11.6, W0 - 3.5, 3.3,
         "Implicación para este trabajo: un **circuito pequeño (4 qubits)** entrenado por un optimizador clásico, "
         "evaluado en simulador y en **hardware IBM real**, comparado contra modelos clásicos del mismo tamaño.",
         size=17, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "Feynman, en 1982, planteó que simular la naturaleza cuántica con computadoras clásicas tiene un costo "
             "exponencial y propuso usar sistemas cuánticos para computar. Cuarenta años después, Preskill describe "
             "la era NISQ: equipos con decenas o cientos de qubits ruidosos, donde lo viable son circuitos cortos "
             "dentro de algoritmos híbridos variacionales. Nuestro modelo está exactamente en ese régimen: un "
             "circuito de 4 qubits entrenado por un optimizador clásico.")

    # ---- 5. chapter 15 ----------------------------------------------------------------------------
    s = new("Referencia: capítulo 15 (Springer, 2022)")
    text(s, L0, T0 + 0.1, 13.4, 13.4, [
        "Ramos Ferreira, Fernandes y Abreu (Springer, 2022)",
        "Perspectiva de un **desarrollador de deep learning clásico**",
        "Compara **Qiskit + PyTorch** frente a **Cirq + TensorFlow Quantum**",
        "Implementa una **qGAN** (distribución log-normal) y una **qCNN** (MNIST y Olivetti, 4×4, binaria)",
        "Criterios: legibilidad, expresividad, esfuerzo y documentación",
    ], size=17, bullets=True, space_after=9)
    text(s, 16.2, T0 + 0.1, 15.4, 1.0, "Esfuerzo estimado en horas (Tablas 15.1–15.3)", size=15, bold=True,
         color=ACCENT)
    table(s, ["Etapa", "qGAN Qiskit", "qGAN Cirq", "qCNN Qiskit", "qCNN Cirq"],
          [["Circuito (15.1)", "0.25", "1", "1", "1"],
           ["Modelo (15.2)", "0.5", "1.5", "1.5", "0.5"],
           ["Entrenamiento (15.3)", "0.2", "0.5", "1", "0.2"],
           ["Suma", "0.95", "3.0", "3.5", "1.7"]],
          16.2, T0 + 1.3, 15.4, col_w=[5.4, 2.5, 2.5, 2.5, 2.5], size=14, row_h=1.15, highlight_rows=(3,))
    text(s, 16.2, 10.4, 15.4, 4.4, [
        "Con abstracción disponible (qGAN) Qiskit es mucho más rápido; sin ella (qCNN), Keras/TFQ lo es.",
        "La suma es nuestra; las horas por etapa son las del capítulo."],
        size=13, color=GRAY, space_after=6)
    notes(s, "Nuestra referencia es el capítulo 15. Los autores se ponen en el lugar de un programador de deep "
             "learning clásico y comparan Qiskit con PyTorch frente a Cirq con TensorFlow Quantum. Implementan una "
             "GAN cuántica y una CNN cuántica y las evalúan con cuatro criterios. La tabla resume sus estimaciones "
             "de horas: cuando Qiskit tiene una abstracción lista, como la qGAN, es mucho más rápido; cuando no la "
             "tiene, como en la qCNN, Keras y TensorFlow Quantum ganan. Las sumas las calculamos nosotros.")

    # ---- 6. chapter conclusions -> project ------------------------------------------------------------
    s = new("Del capítulo 15 a nuestro proyecto")
    card(s, L0, T0 + 0.2, 14.2, 11.6, "Lo que concluye el capítulo",
         ["Qiskit facilita la entrada a quien no sabe cuántica; el flujo de **PyTorch** se transfiere sin fricción",
          "Cirq + TFQ: estructura más homogénea y **más legible**",
          "Qiskit: muchas abstracciones, pero **cambios entre versiones**",
          "El esfuerzo depende de las abstracciones disponibles"], size=18, bullets=True)
    card(s, L0 + 15.1, T0 + 0.2, 14.2, 11.6, "Cómo lo seguimos",
         ["Misma perspectiva: equipo de desarrolladores clásicos",
          "Ruta principal: **Qiskit + PyTorch** (EstimatorQNN + TorchConnector)",
          "Contraste: migración del mismo modelo a **Cirq** (RQ4)",
          "Mismos criterios, más **mediciones**: equivalencia numérica, LOC, tiempo por lote",
          "Novedad: un problema real de ingeniería de software (defectos) y hardware IBM"],
         fill=VIOLET_SOFT, head_color=VIOLET, size=18, bullets=True)
    text(s, L0, 15.35, W0, 1.2, "Diferencia: nuestra versión Cirq usa PyTorch con un puente autograd propio, no TensorFlow Quantum.",
         size=13, color=GRAY, italic=True)
    notes(s, "Estas son las conclusiones del capítulo y cómo las usamos. Adoptamos su misma perspectiva y elegimos "
             "Qiskit con PyTorch como ruta principal, porque el capítulo indica que ese flujo se transfiere sin "
             "fricción. Para contrastar, migramos el mismo modelo a Cirq y medimos, en vez de solo opinar: "
             "equivalencia numérica, líneas de código y tiempo. Una diferencia importante: no usamos TensorFlow "
             "Quantum, sino Cirq con PyTorch y un puente de autograd escrito a mano.")

    # ---- 7. RQs ------------------------------------------------------------------------------------
    s = new("Preguntas de investigación")
    rqs = [("RQ1", "Desempeño", "¿Es el híbrido comparable a un MLP y a una regresión logística con la misma entrada y tamaño? ¿Y frente a un Random Forest?"),
           ("RQ2", "Configuración", "¿Cómo cambia el desempeño al variar qubits (4, 6), capas (1, 2) y entrelazamiento?"),
           ("RQ3", "Costo y ruido", "¿Cuánto cuesta entrenarlo y cuánto se degrada con shots, ruido simulado y hardware real?"),
           ("RQ4", "Ingeniería", "¿Qué esfuerzo implica para un desarrollador clásico? ¿Qiskit o Cirq?")]
    cw, ch = 14.2, 5.6
    for i, (k, head, body) in enumerate(rqs):
        col, row = i % 2, i // 2
        x = L0 + col * (cw + 0.9)
        y = T0 + 0.2 + row * (ch + 0.5)
        fill, hc = (ACCENT_SOFT, ACCENT) if i < 3 else (VIOLET_SOFT, VIOLET)
        box(s, x, y, cw, ch, fill=fill)
        badge(s, x + 0.5, y + 0.5, 2.2, k, fill=hc, size=15)
        text(s, x + 3.1, y + 0.6, cw - 3.5, 1.2, head, size=20, bold=True, color=hc)
        text(s, x + 3.1, y + 1.9, cw - 3.5, ch - 2.1, body, size=17)
    text(s, L0, 15.4, W0, 1.2, "Postura: no buscamos demostrar ventaja cuántica, sino medir con una comparación justa.",
         size=15, italic=True, color=GRAY, align=PP_ALIGN.CENTER)
    notes(s, "Planteamos cuatro preguntas. RQ1 compara desempeño con modelos clásicos del mismo tamaño y con un "
             "Random Forest como techo. RQ2 estudia la configuración del circuito. RQ3 mide el costo y el efecto del "
             "ruido, incluido hardware real. RQ4 es la pregunta del capítulo 15: el esfuerzo de ingeniería, "
             "comparando Qiskit con Cirq. La postura es medir de forma justa, no demostrar ventaja.")

    # ---- 8. pipeline ---------------------------------------------------------------------------------
    s = new("Método: pipeline")
    text(s, L0, T0 + 0.2, 15.6, 13.2, [
        "Todo se ajusta **solo con el fold de entrenamiento**",
        "log1p → estandarización → **PCA a 4 componentes**",
        "Escalado a [0, π]: cada componente es un ángulo",
        "Capa cuántica **EstimatorQNN** → ⟨Z₀⟩; **TorchConnector** la vuelve un módulo de PyTorch",
        "Capa lineal 1→1 + sigmoide → probabilidad de defecto",
        "Gradiente por **parameter shift** (2 circuitos por parámetro y ejemplo)",
    ], size=18, bullets=True, space_after=9)
    picture(s, os.path.join(IMG, "fig1_pipeline.png"), 18.6, T0, w=13.0, h=13.6, center_in="x")
    notes(s, "El pipeline sigue el patrón Qiskit más PyTorch del capítulo. Las métricas pasan por logaritmo, "
             "estandarización y PCA a cuatro componentes, todo ajustado solo con el fold de entrenamiento para no "
             "filtrar información. Cada componente se escala a un ángulo entre 0 y pi. El circuito se envuelve en un "
             "EstimatorQNN y TorchConnector lo convierte en una capa más de PyTorch, así que el entrenamiento es el "
             "bucle de siempre. El gradiente se calcula con parameter shift.")

    # ---- 9. circuit ----------------------------------------------------------------------------------
    s = new("El circuito: 4 qubits, 12 parámetros entrenables")
    picture(s, os.path.join(IMG, "fig2_circuit.png"), L0, T0, w=W0, h=8.6, center_in="x")
    parts = [("Codificación", "Ángulos RY(xᵢ): una componente PCA por qubit", ACCENT_SOFT, ACCENT),
             ("Ansatz", "real_amplitudes (RealAmplitudes), reps = 2, CNOT en cadena: 12 parámetros", VIOLET_SOFT, VIOLET),
             ("Medición", "Valor esperado ⟨Z₀⟩ ∈ [−1, 1] → capa lineal → sigmoide (14 parámetros en total)", ACCENT_SOFT, ACCENT)]
    cw = (W0 - 1.2) / 3
    for i, (h_, b_, f_, c_) in enumerate(parts):
        card(s, L0 + i * (cw + 0.6), 12.1, cw, 4.6, h_, b_, fill=f_, head_color=c_, size=16, head_size=18)
    notes(s, "Cada componente principal entra como el ángulo de una rotación RY. Después vienen dos repeticiones "
             "del ansatz RealAmplitudes: rotaciones entrenables y CNOT en cadena que entrelazan los qubits. Medimos el "
             "valor esperado de Z en el qubit 0. Son 12 parámetros cuánticos más 2 clásicos de la capa lineal: 14 en "
             "total, casi lo mismo que el MLP de 13 parámetros con el que lo comparamos.")

    # ---- 10. protocol ------------------------------------------------------------------------------
    s = new("Protocolo experimental")
    table(s, ["Modelo", "Entrada", "Parámetros", "Rol"],
          [["Híbrido (Qiskit)", "4 PCA", "14", "Modelo evaluado"],
           ["MLP 4→2→1", "4 PCA", "13", "Mismo tamaño"],
           ["Regresión logística", "4 PCA", "5", "Lineal simple"],
           ["Random Forest", "Todas las métricas", "300 árboles", "Techo clásico"]],
          L0, T0 + 0.2, 16.2, col_w=[5.1, 3.6, 3.3, 4.2], size=14, row_h=1.25, highlight_rows=(0,))
    text(s, L0, 10.0, 16.2, 6.5, [
        "Híbrido y MLP: misma pérdida ponderada por clase, Adam (0.05), lote 32, 15 épocas",
        "Umbral de decisión fijo en 0.5",
    ], size=16, bullets=True, space_after=8)
    steps = [("5", "folds estratificados, semilla 42 (CM1 además con semillas 7 y 123)"),
             ("MCC", "métrica principal; también F1, AUC, recall y balanced accuracy"),
             ("W", "prueba de Wilcoxon pareada (α = 0.05) + δ de Cliff")]
    for i, (k, t_) in enumerate(steps):
        y = T0 + 0.2 + i * 4.4
        box(s, 19.6, y, 12.0, 3.9, fill=VIOLET_SOFT if i == 1 else ACCENT_SOFT)
        badge(s, 20.0, y + 0.85, 2.2, k, fill=VIOLET if i == 1 else ACCENT, size=15 if len(k) > 1 else 20)
        text(s, 22.6, y, 8.7, 3.9, t_, size=16, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "El principio del protocolo es la equivalencia. El híbrido y el MLP tienen 14 y 13 parámetros, reciben "
             "las mismas cuatro componentes y se entrenan con la misma pérdida, optimizador, lote y épocas. La "
             "regresión logística es la línea base lineal y el Random Forest, que ve todas las métricas, es el techo "
             "clásico. Usamos validación cruzada estratificada de cinco folds, MCC como métrica principal y la prueba "
             "de Wilcoxon con el tamaño del efecto de Cliff.")

    # ---- 11. RQ1 chart --------------------------------------------------------------------------------
    s = new("RQ1: el híbrido empata con clásicos de su tamaño")
    cd = CategoryChartData()
    cd.categories = DS
    for m in MODELS:
        cd.add_series(m, [mcc[(d, m)] for d in DS])
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Cm(L0), Cm(T0), Cm(18.6), Cm(13.6), cd)
    ch = gf.chart
    ch.has_title = True
    ch.chart_title.text_frame.text = "MCC medio (5 folds)"
    tp = ch.chart_title.text_frame.paragraphs[0]
    tp.runs[0].font.size = Pt(15)
    tp.runs[0].font.bold = True
    tp.runs[0].font.color.rgb = DARK
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(13)
    va = ch.value_axis
    va.maximum_scale = 0.45
    va.minimum_scale = 0
    va.major_unit = 0.1
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xDD, 0xDD, 0xDD)
    va.tick_labels.font.size = Pt(12)
    va.tick_labels.font.color.rgb = GRAY
    va.format.line.fill.background()
    va.tick_labels.number_format = "0.0"
    va.tick_labels.number_format_is_linked = False
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(14)
    ca.tick_labels.font.bold = True
    plot = ch.plots[0]
    plot.gap_width = 70
    plot.overlap = -5
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = "0.00"
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(10)
    for ser, m in zip(plot.series, MODELS):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = RGBColor.from_string(MODEL_COLORS[m])
    stat(s, 21.6, T0 + 0.1, 10.0, f"{mcc[('CM1','Híbrido')]:.2f} · {mcc[('KC1','Híbrido')]:.2f} · {mcc[('PC1','Híbrido')]:.2f}",
         "MCC del híbrido en CM1 · KC1 · PC1", color=VIOLET, fill=VIOLET_SOFT, num_size=26)
    text(s, 21.6, 7.4, 10.0, 9.4, [
        "Comparable al MLP y a la regresión logística",
        f"**Random Forest gana** en KC1 ({mcc[('KC1','RF')]:.2f}) y PC1 ({mcc[('PC1','RF')]:.2f})",
        f"En CM1 el RF queda último ({mcc[('CM1','RF')]:.2f})",
        "La desviación entre folds es del orden de las diferencias",
    ], size=16, bullets=True, space_after=8)
    notes(s, "Respuesta a RQ1. El híbrido obtiene un MCC medio de 0.22 en CM1, 0.24 en KC1 y 0.26 en PC1, muy "
             "parecido al MLP y a la regresión logística con la misma entrada. Siendo honestos: el Random Forest, "
             "que usa todas las métricas, es claramente mejor en KC1 y PC1, con 0.30 y 0.37. Solo en CM1, el conjunto "
             "más pequeño, el Random Forest queda último. La variación entre folds es tan grande como las diferencias "
             "entre modelos.")

    # ---- 12. RQ1 folds + Wilcoxon -------------------------------------------------------------------------
    s = new("RQ1: variabilidad entre folds y significancia")
    picture(s, os.path.join(IMG, "fig3b_folds.png"), L0, T0 + 0.2, w=17.6, h=12.6)
    text(s, L0, 14.4, 17.6, 1.4, "MCC por fold; la raya es la media (figura del repositorio)", size=12,
         color=GRAY, italic=True, align=PP_ALIGN.CENTER)
    stat(s, 21.0, T0 + 0.2, 10.6, f"p ≥ {min_p:.4f}".rstrip("0").rstrip("."),
         "p mínimo en las 36 comparaciones de Wilcoxon (n = 5 folds)", num_size=32)
    text(s, 21.0, 7.6, 10.6, 9.0, [
        "Ninguna diferencia es significativa (α = 0.05)",
        "Con n = 5 pares, el p exacto mínimo posible es 2/2⁵ = **0.0625**: la prueba no puede rechazar",
        "Por eso reportamos también el **δ de Cliff**: vs RF en PC1 el efecto es grande (δ = −0.52 en MCC)",
    ], size=16, bullets=True, space_after=8)
    notes(s, "Esta figura muestra cada fold. Las medias se parecen y la dispersión es grande. Ninguna de las 36 "
             "comparaciones de Wilcoxon es significativa, pero hay que decirlo con cuidado: con cinco pares, el p "
             "mínimo alcanzable es 0.0625, así que la prueba nunca podría bajar de 0.05. Por eso usamos también el "
             "delta de Cliff, que sí muestra efectos grandes a favor del Random Forest en PC1.")

    # ---- 13. RQ2 ablation ---------------------------------------------------------------------------------
    s = new("RQ2: más qubits o capas no mejoran")
    picture(s, os.path.join(IMG, "fig4_ablation.png"), L0, T0 + 0.1, w=14.6, h=13.4)
    ab = abl[abl.Modelo.str.startswith("Híbrido")]
    cc = cost[(cost.dataset == "CM1") & (cost.model == "H")].set_index(["k", "L"])
    rows = []
    for r in ab.itertuples():
        name = "sin CNOT" if "sin" in r.Modelo else ""
        t15 = cost[(cost.dataset == "CM1") & (cost.k == r.k) & (cost.L == r.L) &
                   (cost.model == ("H-noEnt" if name else "H"))].train_secs_15ep
        rows.append([f"{r.k} · {r.L}" + (f" ({name})" if name else ""), str(r.Parametros),
                     f"{mean_of(r.MCC):.3f}", f"{float(t15.iloc[0]):.0f} s" if len(t15) else "—"])
    table(s, ["Qubits · capas", "Parám.", "MCC (CM1)", "15 épocas"], rows, 17.6, T0 + 0.2, 14.0,
          col_w=[5.0, 2.4, 3.2, 3.4], size=14, row_h=1.05, highlight_rows=(1,))
    text(s, 17.6, 10.2, 14.0, 6.6, [
        "MCC entre 0.13 y 0.24: diferencias **menores que la variación entre folds**",
        "El costo crece con los parámetros (k = 6, L = 2: 2× el tiempo de 4 · 2)",
        "Quitar el entrelazamiento no empeora: no garantiza ventaja (cf. Bowles et al., 2024)",
    ], size=16, bullets=True, space_after=7)
    notes(s, "En RQ2 variamos qubits y capas en CM1. El MCC se mueve entre 0.13 y 0.24, dentro del ruido entre folds; "
             "la configuración base de 4 qubits y 2 capas es de las mejores. Con 6 qubits empeora y cuesta el doble. "
             "Quitar las CNOT, es decir el entrelazamiento, no empeoró el resultado; coincide con Bowles y colegas: el "
             "entrelazamiento por sí solo no garantiza ventaja.")

    # ---- 14. RQ3 cost ---------------------------------------------------------------------------------------
    s = new("RQ3: el costo de entrenamiento")
    for i, d in enumerate(DS):
        x = L0 + i * 9.95
        stat(s, x, T0 + 0.2, 9.3, f"{tr(d, 'H'):.0f} s", f"{d}: híbrido, 15 épocas", num_size=36)
        text(s, x, T0 + 4.0, 9.3, 1.0, f"MLP: {tr(d, 'M'):.2f} s · ≈ {tr(d, 'H') / tr(d, 'M'):,.0f}× más lento".replace(",", " "),
             size=14, color=GRAY, align=PP_ALIGN.CENTER)
    box(s, L0, 9.2, W0, 6.6, fill=VIOLET_SOFT)
    text(s, L0 + 0.6, 9.5, W0 - 1.2, 6.0, [
        "**¿Por qué?** Parameter shift evalúa 2 circuitos por parámetro y por ejemplo: 2 × 12 × 32 = **768 circuitos por lote**",
        "≈ 1.3–1.4 s por lote de 32 en simulador; un MLP equivalente tarda menos de 1 ms",
        "El costo, no el desempeño, determinó el diseño experimental: 15 épocas, pocas semillas, ablación solo en CM1",
        "Un circuito de 4 qubits se simula en una laptop: **no puede haber ventaja computacional**",
    ], size=17, bullets=True, space_after=8)
    notes(s, "En RQ3 medimos el costo. Entrenar el híbrido toma de tres a diez minutos por fold, mientras que el MLP "
             "toma décimas de segundo: más de mil veces más lento. La causa es el gradiente por parameter shift: 768 "
             "circuitos por lote. Ese costo condicionó todo el diseño experimental. Y como un circuito de 4 qubits se "
             "simula en una laptop, aquí no puede haber ventaja computacional.")

    # ---- 15. RQ3 noise + hardware ---------------------------------------------------------------------------
    s = new("RQ3: ruido y hardware real (ibm_fez)")
    picture(s, os.path.join(IMG, "fig7_noise_hw.png"), L0, T0 + 0.1, w=14.4, h=13.0)
    stats = [(f"{100 * hw_row.Concordancia:.0f} %", "coincide con el simulador (49/50)"),
             (f"{hw_row.MAE_Z:.3f}", "error medio de ⟨Z₀⟩"),
             ("17 s", "de QPU (~25 s en total)")]
    for i, (n_, l_) in enumerate(stats):
        stat(s, 17.6 + i * 4.75, T0 + 0.2, 4.4, n_, l_, num_size=28, lab_size=13, h=4.4,
             color=VIOLET if i == 0 else ACCENT, fill=VIOLET_SOFT if i == 0 else ACCENT_SOFT)
    text(s, 17.6, 8.3, 14.0, 8.4, [
        "IBM Heron r2 (156 qubits), job dcejt7dorb1c738u1q30, 1 024 shots, mitigación por defecto",
        f"Prueba completa (233): shots ideales {100 * full.loc['shots'].Concordancia:.1f} %, ruido fake_fez "
        f"{100 * full.loc['noisy'].Concordancia:.1f} % de coincidencia",
        "Solo inferencia: los pesos se entrenaron en simulador",
        "Con un circuito tan pequeño, **el ruido no es el problema**; el costo y la capacidad sí",
    ], size=15, bullets=True, space_after=7)
    notes(s, "Tomamos el modelo entrenado en el primer fold de KC1 y lo evaluamos con shots finitos, con el modelo "
             "de ruido de fake_fez y en el procesador real ibm_fez. La figura muestra que los valores esperados caen "
             "sobre la diagonal. En hardware real, 49 de 50 predicciones coinciden con el simulador exacto, con un "
             "error medio de 0.025 en Z, usando 17 segundos de QPU. Importante: solo hicimos inferencia, no "
             "entrenamiento en hardware.")

    # ---- 16. RQ4 Qiskit vs Cirq -----------------------------------------------------------------------------
    s = new("RQ4: Qiskit frente a Cirq, mismo modelo")
    st = [("≤ 1.2 × 10⁻¹⁵", "máx. |Δ| en ⟨Z⟩ y en el gradiente: 200 entradas, 5 configuraciones"),
          ("32 vs 79", "líneas de la capa cuántica (sin comentarios ni blancos): Qiskit vs Cirq"),
          ("1 079 vs 41 ms", "paso fwd + bwd, lote 32: Qiskit vs Cirq con lote a mano (por muestra: 2 891 ms)")]
    for i, (n_, l_) in enumerate(st):
        stat(s, L0 + i * 9.95, T0 + 0.1, 9.3, n_, l_, num_size=27, lab_size=12, h=4.2,
             color=VIOLET if i == 0 else ACCENT, fill=VIOLET_SOFT if i == 0 else ACCENT_SOFT)
    table(s, ["Aspecto", "Qiskit + PyTorch", "Cirq + PyTorch"],
          [["Circuito y ansatz", "real_amplitudes de la biblioteca", "RY + CNOT escrito a mano (sympy)"],
           ["QNN, gradiente y PyTorch", "EstimatorQNN + TorchConnector", "QNN, parameter shift y autograd propios"],
           ["Ruido calibrado / hardware", "FakeFez e ibm_fez (IBM Runtime)", "Sin equivalente; Google restringido"],
           ["MCC híbrido, CV (CM1 · KC1 · PC1)", "0.218 · 0.244 · 0.255", "0.223 · 0.247 · 0.246"]],
          L0, 8.0, W0, col_w=[8.5, 10.4, 10.4], size=15, row_h=1.2, highlight_rows=(3,))
    text(s, L0, 14.45, W0, 2.4,
         "Matiz: la velocidad de Cirq viene del **lote escrito a mano** (una unitaria del ansatz para todo el lote), "
         "no de su simulador; el port por muestra era 2.7× más lento que Qiskit. Exigió más pericia: coherente con el "
         "capítulo 15 (Qiskit baja la curva de aprendizaje; Cirq pide más trabajo manual).",
         size=14, color=GRAY)
    notes(s, "En RQ4 migramos la misma capa a Cirq; el pipeline ahora acepta QUANTUM_BACKEND igual a qiskit o cirq. "
             "Primero comprobamos que es el mismo modelo: en 200 entradas y cinco configuraciones, la diferencia máxima "
             "en el valor esperado y en el gradiente es del orden de 10 a la menos 15, precisión de máquina. Escribir "
             "la capa costó más en Cirq: 79 líneas frente a 32, porque el ansatz, la QNN, el parameter shift y el "
             "puente con PyTorch se escriben a mano. En tiempo hay un matiz importante: el port directo por muestra "
             "tardaba 2.9 segundos por paso frente a 1.1 de Qiskit; solo al agrupar el lote a mano, con una unitaria "
             "del ansatz para todo el lote, bajó a 41 milisegundos. Esa ganancia es de la estrategia, no del simulador, "
             "y exigió más experiencia, lo que coincide con el capítulo 15. Ruido calibrado y hardware real siguen "
             "siendo solo de Qiskit. Y en validación cruzada el híbrido con Cirq da prácticamente el mismo MCC: 0.223, "
             "0.247 y 0.246 frente a 0.218, 0.244 y 0.255 con Qiskit, diferencias mucho menores que la variación entre folds.")

    # ---- 17. RQ4 effort + chapter contrast ------------------------------------------------------------------
    s = new("RQ4: esfuerzo de ingeniería y contraste con el capítulo")
    card(s, L0, T0 + 0.1, 14.6, 8.6, "Lo que costó (bitácora)",
         ["El código del capítulo (2022) ya no corre: V1→V2, clase → función",
          "**Valor por defecto oculto**: EstimatorQNN usa precisión 1/64 aun en el simulador “exacto”",
          "Parameter shift dominó el tiempo de cómputo",
          "Runtime local y FakeTorino agotaron memoria: se fue directo al hardware"], size=15, bullets=True)
    text(s, L0, 12.2, 14.6, 1.0, "Esfuerzo medido (en lugar de horas estimadas)", size=14, bold=True, color=ACCENT)
    table(s, ["Medida", "Qiskit", "Cirq"],
          [["Líneas de la capa cuántica", "32", "79"],
           ["Piezas escritas a mano", "Ninguna (biblioteca)", "Ansatz, QNN, gradiente, autograd"]],
          L0, 13.2, 14.6, col_w=[5.0, 4.0, 5.6], size=12, row_h=1.1)
    card(s, L0 + 15.5, T0 + 0.1, 13.8, 13.3, "Frente al capítulo 15",
         ["**Coincide:** con PyTorch, Qiskit se integra sin fricción (TorchConnector)",
          "**Coincide:** las versiones de Qiskit cambian rápido; hay que fijarlas",
          "**Difiere:** Cirq sin TFQ obliga a escribir más código (79 vs 32 líneas); no medimos la ruta TFQ",
          "**Matiz:** Cirq solo fue más rápido con un lote optimizado a mano, lo que exige más pericia",
          "Conclusión práctica: para un equipo PyTorch con hardware IBM, **Qiskit es la ruta más factible**"],
         fill=VIOLET_SOFT, head_color=VIOLET, size=16, bullets=True)
    notes(s, "La bitácora registra lo que nos costó. El código del capítulo de 2022 ya no funciona por los cambios de "
             "API de Qiskit; encontramos un valor por defecto que agrega ruido aun en el simulador exacto; y el "
             "gradiente dominó el tiempo. En lugar de horas estimadas como en el capítulo, medimos el esfuerzo con datos "
             "objetivos: 32 líneas frente a 79, y cuatro piezas que en Cirq hubo que escribir a mano. Frente al capítulo coincidimos en que "
             "Qiskit con PyTorch es fluido y en el problema de versiones. Diferimos en la legibilidad de Cirq, pero "
             "porque usamos Cirq sin TensorFlow Quantum. Y la velocidad que logramos en Cirq dependió de optimizar el "
             "lote a mano, lo que refuerza la idea del capítulo: Qiskit baja la curva; Cirq pide más trabajo manual.")

    # ---- 18. web demo: single-module prediction -------------------------------------------------------------
    s = new("Demostración: predicción de un módulo")
    picture(s, os.path.join(IMG, "demo_predict.png"), L0, T0, w=20.6, h=12.5)
    text(s, 23.3, T0 + 0.2, 8.3, 12.4, [
        "Se elige un módulo de prueba de CM1, KC1 o PC1",
        "Probabilidad de defecto de los **4 modelos**, con acierto o error",
        "Ángulos que entran al circuito y ⟨Z₀⟩",
        "Ejemplo: módulo #1 de KC1, defectuoso: el híbrido da **35.6 %** en simulador y **35.0 %** en ibm_fez",
    ], size=16, bullets=True, space_after=9)
    text(s, L0, 15.9, 20.6, 0.9, "python -m uvicorn demo.app:app → http://127.0.0.1:8000", size=12,
         color=GRAY, font=MONO_FONT, align=PP_ALIGN.CENTER)
    notes(s, "La demo es una aplicación web local con FastAPI que carga los modelos entrenados. Elegimos un módulo "
             "de prueba de KC1 que corrimos en el hardware de IBM. Es un módulo defectuoso: el híbrido le da 35.6 % "
             "en el simulador y 35.0 % en ibm_fez, así que el hardware coincide, pero ambos lo clasifican como sano: "
             "es un falso negativo, igual que el MLP y el Random Forest; solo la regresión logística acierta. A la "
             "derecha se ven los cuatro ángulos que entran al circuito y el valor de Z medido. La demo no envía "
             "trabajos a IBM: muestra los resultados guardados del experimento.")

    # ---- 19. web demo: whole fold -----------------------------------------------------------------------------
    s = new("Demostración: evaluación de todo el fold")
    picture(s, os.path.join(IMG, "demo_fold.png"), L0, T0, w=19.6, h=13.6)
    text(s, 22.4, T0 + 0.2, 9.2, 13.4, [
        "Cada línea vertical es un **módulo**; cada fila, un modelo (fold 1 de KC1, 233 módulos)",
        "Verde: acierto · rojo: defecto no detectado · naranja: falsa alarma",
        "El híbrido y el MLP fallan en **casi los mismos** módulos: el límite está en la entrada de 4 componentes",
        "Fila ibm_fez: 50 módulos, **98 %** de concordancia con el simulador",
    ], size=16, bullets=True, space_after=9)
    notes(s, "El segundo panel evalúa todo el fold de prueba. Cada línea vertical es un módulo y cada fila un modelo; "
             "los defectuosos van a la izquierda y los sanos a la derecha. Lo interesante es que el híbrido y el MLP "
             "fallan en casi los mismos módulos defectuosos: eso sugiere que el límite no es el modelo, sino la "
             "información que queda tras reducir a cuatro componentes. La última fila muestra las 50 muestras "
             "ejecutadas en ibm_fez, que coinciden con el simulador en el 98 % de los casos.")

    # ---- 20. C/C++ demo --------------------------------------------------------------------------------------
    s = new("Demo: de una función C/C++ a un riesgo")
    picture(s, os.path.join(IMG, "demo_code.png"), L0, T0, w=19.8, h=10.8)
    box(s, 22.6, T0 + 0.1, 9.0, 10.6, fill=VIOLET_SOFT)
    text(s, 22.9, T0 + 0.4, 8.4, 10.0, [
        "Búsqueda binaria en C",
        "**13** líneas · ciclomática **4** · volumen **369.21**",
        "21 métricas → log1p, escalado y PCA del fold → **4 modelos de KC1**",
        "Híbrido **52.4 %** · MLP 63.2 % · RegLog 57.4 % · RF 63.7 %",
        "**Riesgo alto en los cuatro: revisar**",
    ], size=15, align=PP_ALIGN.CENTER, space_after=14, anchor=MSO_ANCHOR.MIDDLE)
    box(s, L0, 14.2, W0, 2.6, fill=LIGHT)
    text(s, L0 + 0.4, 14.2, W0 - 0.8, 2.6, [
        "Solo **C/C++**, porque KC1 proviene de código C++. El código se analiza como texto: no se compila ni se ejecuta.",
        "Extractor propio (src/code_metrics.py): **aproximación** de McCabe IQ de NASA; diseño y esencial se estiman."],
        size=15, anchor=MSO_ANCHOR.MIDDLE, space_after=3)
    notes(s, "La novedad de la demo: se pega una función en C o C++ y el extractor calcula las 21 métricas del esquema "
             "de KC1. Aquí, una búsqueda binaria: 13 líneas, complejidad ciclomática 4 y volumen de Halstead 369. "
             "Esas métricas pasan por la misma transformación de cada fold y los cuatro modelos de KC1 devuelven una "
             "probabilidad promediada sobre los cinco folds: todos la marcan como riesgo alto. Es una forma de "
             "priorizar qué revisar, no una prueba de que haya un defecto. Solo aceptamos C y C++ porque KC1 es "
             "código C++, y el extractor es una aproximación de la herramienta McCabe IQ que usó NASA.")

    # ---- 20. threats -------------------------------------------------------------------------------------------
    s = new("Amenazas a la validez")
    th = [("Conclusión estadística", ["Wilcoxon con n = 5: p mínimo **0.0625**, nunca < 0.05",
                                      "Solo CM1 con 3 semillas (15 pares)"]),
          ("Constructo", ["Extractor C/C++: **aproximación** de McCabe IQ; diseño y esencial estimadas",
                          "Entrenamiento con precisión 1/64 por defecto de EstimatorQNN"]),
          ("Interna", ["PCA a 4 componentes descarta información que el RF sí usa",
                       "Umbral fijo 0.5; 15 épocas por costo"]),
          ("Externa", ["NASA MDP: proyectos antiguos en C/C++",
                       "Hardware: 50 muestras, solo inferencia, un backend"])]
    cw, ch = 14.2, 5.9
    for i, (h_, b_) in enumerate(th):
        col, row = i % 2, i // 2
        f_, c_ = (ACCENT_SOFT, ACCENT) if (col + row) % 2 == 0 else (VIOLET_SOFT, VIOLET)
        card(s, L0 + col * (cw + 0.9), T0 + 0.2 + row * (ch + 0.5), cw, ch, h_, b_, fill=f_, head_color=c_,
             size=17, bullets=True)
    notes(s, "Las amenazas más importantes. En conclusión estadística: con cinco folds, Wilcoxon no puede dar p "
             "menor que 0.0625, así que 'no significativo' no significa 'iguales'. En constructo: el extractor de "
             "métricas de la demo es una aproximación, y el entrenamiento usó la precisión por defecto de "
             "EstimatorQNN. En validez interna: la PCA a cuatro componentes limita a todos los modelos con esa "
             "entrada. Y en validez externa: los datos NASA son antiguos y el hardware se probó solo en inferencia.")

    # ---- 21. conclusions ---------------------------------------------------------------------------------------
    s = new("Conclusiones")
    concl = [("RQ1", "El híbrido es **viable y comparable** a un MLP y a una RegLog del mismo tamaño; el **Random Forest es mejor** en KC1 y PC1"),
             ("RQ2", "Más qubits, capas o entrelazamiento **no mejoran** el MCC; sí aumentan el costo"),
             ("RQ3", "Entrenar es **>1 000× más lento** que un MLP; en ibm_fez coincide en el **98 %** de las predicciones"),
             ("RQ4", "Mismo modelo en Cirq (|Δ| ≤ 1.2·10⁻¹⁵); **Qiskit + PyTorch** se escribe con menos código; Cirq solo es más rápido con un lote escrito a mano")]
    for i, (k, t_) in enumerate(concl):
        y = T0 + 0.2 + i * 3.0
        box(s, L0, y, W0, 2.6, fill=ACCENT_SOFT if i % 2 == 0 else VIOLET_SOFT)
        badge(s, L0 + 0.5, y + 0.3, 2.0, k, fill=ACCENT if i % 2 == 0 else VIOLET, size=14)
        text(s, L0 + 3.0, y, W0 - 3.5, 2.6, t_, size=17, anchor=MSO_ANCHOR.MIDDLE)
    text(s, L0, 15.35, W0, 1.3, "Hoy no hay ventaja cuántica práctica para predecir defectos; sí hay un camino de ingeniería claro para experimentar.",
         size=15, italic=True, color=GRAY, align=PP_ALIGN.CENTER)
    notes(s, "En resumen: el modelo híbrido funciona y es comparable a modelos clásicos de su tamaño, pero un Random "
             "Forest es mejor en dos de los tres conjuntos. Cambiar la configuración no ayuda. El costo es mil veces "
             "mayor, aunque el hardware real reproduce casi todas las decisiones del simulador. Y para un equipo que "
             "trabaja en PyTorch, Qiskit es la ruta más simple. Hoy no hay ventaja práctica, pero sí un camino de "
             "ingeniería claro.")

    # ---- 22. future work ----------------------------------------------------------------------------------------
    s = new("Trabajo futuro")
    fut = [("Modelo", "Re-carga de datos (data re-uploading), más qubits y gradientes adjuntos o por combinación lineal"),
           ("Kernels", "Kernels cuánticos (QSVC) con el mismo protocolo y las mismas líneas base"),
           ("Datos", "Métricas de proceso y datos a nivel de commit; más semillas para potencia estadística"),
           ("Hardware", "Entrenar en hardware con mitigación de errores; más backends"),
           ("RQ4", "Registrar horas por etapa y probar la ruta Cirq + TensorFlow Quantum del capítulo"),
           ("Demo", "Validar el extractor C/C++ contra la herramienta original de NASA")]
    cw, ch = 9.4, 6.0
    for i, (h_, b_) in enumerate(fut):
        col, row = i % 3, i // 3
        f_, c_ = (ACCENT_SOFT, ACCENT) if row == 0 else (VIOLET_SOFT, VIOLET)
        card(s, L0 + col * (cw + 0.55), T0 + 0.2 + row * (ch + 0.6), cw, ch, h_, b_, fill=f_, head_color=c_,
             size=17)
    notes(s, "Como trabajo futuro: probar codificaciones más expresivas y gradientes más baratos, comparar con kernels "
             "cuánticos, usar datos más ricos y más semillas, entrenar en hardware con mitigación, completar la "
             "medición de esfuerzo por etapa incluyendo la ruta de TensorFlow Quantum del capítulo, y validar el "
             "extractor de métricas contra la herramienta original.")

    # ---- 23. references ------------------------------------------------------------------------------------------
    s = new("Referencias")
    refs = [
        "F. Ramos Ferreira, J. P. Fernandes y R. Abreu, “Quantum software frameworks for deep learning,” en Quantum Software Engineering, Springer, 2022, cap. 15, pp. 281–302.",
        "R. P. Feynman, “Simulating physics with computers,” Int. J. Theor. Phys., vol. 21, no. 6–7, pp. 467–488, 1982.",
        "J. Preskill, “Quantum computing in the NISQ era and beyond,” Quantum, vol. 2, art. 79, 2018.",
        "M. Shepperd, Q. Song, Z. Sun y C. Mair, “Data quality: Some comments on the NASA software defect datasets,” IEEE TSE, vol. 39, no. 9, 2013.",
        "T. Menzies, J. Greenwald y A. Frank, “Data mining static code attributes to learn defect predictors,” IEEE TSE, vol. 33, no. 1, 2007.",
        "T. J. McCabe, “A complexity measure,” IEEE TSE, vol. SE-2, no. 4, 1976.",
        "M. H. Halstead, Elements of Software Science. Elsevier, 1977.",
        "K. Mitarai, M. Negoro, M. Kitagawa y K. Fujii, “Quantum circuit learning,” Phys. Rev. A, vol. 98, 2018.",
        "M. Schuld, R. Sweke y J. J. Meyer, “Effect of data encoding on the expressive power of variational QML models,” Phys. Rev. A, vol. 103, 2021.",
        "J. Bowles, S. Ahmed y M. Schuld, “Better than classical? The subtle art of benchmarking QML models,” arXiv:2403.07059, 2024.",
        "M. Nadim et al., “Quantum vs. classical machine learning algorithms for software defect prediction,” arXiv:2412.07698, 2024.",
        "M. E. Sahin et al., “Qiskit Machine Learning,” arXiv:2505.17756, 2025.",
        "M. Broughton et al., “TensorFlow Quantum: A software framework for quantum machine learning,” arXiv, 2020.",
        "D. Chicco y G. Jurman, “The advantages of the MCC over F1 score and accuracy,” BMC Genomics, vol. 21, 2020.",
        "F. Wilcoxon, “Individual comparisons by ranking methods,” Biometrics Bull., vol. 1, no. 6, 1945.",
    ]
    half = 8
    for col, chunk in enumerate((refs[:half], refs[half:])):
        start = col * half
        tb = text(s, L0 + col * 15.0, T0, 14.4, 13.6,
                  [f"[{start + i + 1}] {r}" for i, r in enumerate(chunk)], size=12.5, space_after=6)
    notes(s, "Estas son las referencias principales. La lista completa está en el artículo IEEE.")

    # ---- 24. thanks --------------------------------------------------------------------------------------------------
    move_to_end(prs, thanks)
    for sh in thanks.shapes:
        if sh.name == "Subtítulo 2":
            sh.text_frame.paragraphs[0].runs[0].text = SHORT
            for r in sh.text_frame.paragraphs[0].runs[1:]:
                r.text = ""
        if sh.name == "Marcador de contenido 2":
            tf = sh.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            _runs(p, "«La naturaleza no es clásica, maldita sea, y si quieres hacer una simulación de la naturaleza, "
                     "será mejor que la hagas cuántica.»", 22, italic=True)
            _no_bullet(p)
            p2 = tf.add_paragraph()
            p2.alignment = PP_ALIGN.CENTER
            _runs(p2, "— Richard P. Feynman, «Simulating Physics with Computers» (1982)", 16, color=GRAY)
            _no_bullet(p2)
            p3 = tf.add_paragraph()
            p3.alignment = PP_ALIGN.CENTER
            p3.space_before = Pt(18)
            _runs(p3, "Preguntas", 20, color=ACCENT, bold=True)
            _no_bullet(p3)
    notes(thanks, "Cerramos con Feynman: la ventaja cuántica se espera, ante todo, en problemas que son cuánticos por "
                  "naturaleza. Nuestro resultado es coherente con esa idea: para clasificar módulos de software, hoy los "
                  "modelos clásicos siguen siendo la opción práctica. Muchas gracias; quedamos atentos a sus preguntas.")

    for sl in slides[1:9]:
        delete_slide(prs, sl)
    prs.save(OUT)
    print("PPTX:", OUT, "| slides:", len(prs.slides))


if __name__ == "__main__":
    main()
