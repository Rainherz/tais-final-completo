"""Genera la presentacion (slides/presentacion_TAIS.pptx) sobre la plantilla del curso.

Usa la diapositiva de titulo de la plantilla, clona la diapositiva "Titulo y objetos"
(con logos, linea y pie) para el contenido y deja la de "Gracias..." al final.
Las cifras salen de results/. Cada diapositiva lleva notas del orador.

  python slides/build_slides.py
"""
from __future__ import annotations

import copy
import json
import os

import numpy as np
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, "figures")
RES = os.path.join(ROOT, "results")
TEMPLATE = os.path.join(ROOT, "Plantilla_diapositivas-TAIS-2026.pptx")
OUT = os.path.join(HERE, "presentacion_TAIS.pptx")

TITLE = ("Clasificación híbrida clásico-cuántica de defectos de software: "
         "evaluación empírica con circuitos cuánticos parametrizados")
SHORT = "IA híbrida clásico-cuántica para predecir defectos de software"
TEAM = ["Cordova Sellerico, James Seus", "Huayhua Mayta, Ivan Rodrigo",
        "Salhua Apfata, Cristian Roberto", "Vilca Quispe, Frank’s Javier"]
ACCENT = RGBColor(0x7A, 0x1F, 0x2B)   # granate del logo UNSA
GRAY = RGBColor(0x55, 0x55, 0x55)

# area util de las diapositivas de contenido (segun la plantilla)
L0, T0, W0, H0 = Cm(2.3), Cm(3.1), Cm(29.2), Cm(14.0)


# --------------------------------------------------------------------------- #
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
        for blip in el.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
            rid = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
            if rid in rid_map:
                blip.set("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed", rid_map[rid])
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
            lst.remove(sid); lst.append(sid); return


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


def set_title(slide, text):
    t = shape(slide, "Título 1")
    t.text_frame.text = text
    for p in t.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(34)


def bullets(slide, items, size=22, box=None):
    """items: str o (str, nivel). Usa el marcador de contenido de la plantilla."""
    body = shape(slide, "Marcador de contenido 2")
    if box:
        body.left, body.top, body.width, body.height = box
    tf = body.text_frame
    tf.clear()
    first = True
    for it in items:
        txt, lvl = (it, 0) if isinstance(it, str) else it
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = lvl
        _rich(p, txt, size - 3 * lvl)
    return body


def _rich(p, txt, size):
    import re
    for tok in re.split(r"(\*\*[^*]+\*\*)", txt):
        if not tok:
            continue
        r = p.add_run()
        if tok.startswith("**"):
            r.text = tok[2:-2]; r.font.bold = True; r.font.color.rgb = ACCENT
        else:
            r.text = tok
        r.font.size = Pt(size)


def remove_body(slide):
    b = shape(slide, "Marcador de contenido 2")
    b._element.getparent().remove(b._element)


def picture(slide, path, left, top, width=None, height=None):
    """Inserta la imagen escalada para que quepa dentro del margen derecho e inferior de la diapositiva."""
    from PIL import Image
    prs_ = slide.part.package.presentation_part.presentation
    max_w = prs_.slide_width - left - Cm(0.8)
    max_h = prs_.slide_height - top - Cm(2.2)          # deja libre el pie con logos
    if width is not None:
        max_w = min(max_w, width)
    if height is not None:
        max_h = min(max_h, height)
    with Image.open(path) as im:
        ar = im.width / im.height
    w = min(max_w, int(max_h * ar))
    return slide.shapes.add_picture(path, left, top, width=w, height=int(w / ar))


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def caption(slide, text, left, top, width, size=12):
    tb = slide.shapes.add_textbox(left, top, width, Cm(1))
    p = tb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text; r.font.size = Pt(size); r.font.italic = True
    r.font.color.rgb = GRAY
    tb.text_frame.word_wrap = True
    return tb


def table(slide, header, rows, left, top, width, col_w=None, size=14, row_h=0.9):
    tb = slide.shapes.add_table(len(rows) + 1, len(header), left, top, width,
                                Cm(row_h * (len(rows) + 1))).table
    for j, h in enumerate(header):
        c = tb.cell(0, j); c.text = h
        for p in c.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = RGBColor(255, 255, 255)
        c.fill.solid(); c.fill.fore_color.rgb = ACCENT
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = tb.cell(i + 1, j); c.text = str(v)
            c.fill.solid(); c.fill.fore_color.rgb = RGBColor(0xF4, 0xF1, 0xF1) if i % 2 == 0 else RGBColor(255, 255, 255)
            for p in c.text_frame.paragraphs:
                if j > 0:
                    p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(size); r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
                    if v and str(v).startswith("**"):
                        pass
    if col_w:
        for j, w in enumerate(col_w):
            tb.columns[j].width = Cm(w)
    return tb


# --------------------------------------------------------------------------- #
def fig_qubit(path):
    """Figura simple para explicar el qubit: rotacion RY y <Z> = cos(theta)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    th = 1.05
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(np.sin(t), np.cos(t), color="#999", lw=1)
    ax.axhline(0, color="#ccc", lw=0.8); ax.axvline(0, color="#ccc", lw=0.8)
    ax.annotate("", xy=(np.sin(th), np.cos(th)), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color="#7A1F2B", lw=2.2))
    ax.plot([np.sin(th), 0], [np.cos(th), np.cos(th)], ls="--", color="#4b3f8f", lw=1.2)
    ax.plot(0, np.cos(th), "o", color="#4b3f8f")
    a = np.linspace(0, th, 30)
    ax.plot(0.32 * np.sin(a), 0.32 * np.cos(a), color="#7A1F2B", lw=1)
    ax.text(0.16, 0.42, "θ", fontsize=15, color="#7A1F2B")
    ax.text(0.02, 1.08, "|0⟩", fontsize=15, ha="center")
    ax.text(0.02, -1.2, "|1⟩", fontsize=15, ha="center")
    ax.text(-0.08, np.cos(th), "⟨Z⟩ = cos θ", fontsize=13, ha="right", va="center", color="#4b3f8f")
    ax.text(np.sin(th) + 0.05, np.cos(th) + 0.05, "R$_Y$(θ)|0⟩", fontsize=13, color="#7A1F2B")
    ax.set_xlim(-1.35, 1.45); ax.set_ylim(-1.3, 1.25); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig(path, dpi=200, bbox_inches="tight", transparent=True)
    plt.close(fig)


# --------------------------------------------------------------------------- #
def main():
    import sys
    sys.path.insert(0, ROOT)
    from src.data import load_dataset
    main_df = pd.concat([pd.read_csv(os.path.join(RES, "raw", f)) for f in os.listdir(os.path.join(RES, "raw"))
                         if f.startswith("main_")])
    seeds = pd.concat([pd.read_csv(os.path.join(RES, "raw", f)) for f in os.listdir(os.path.join(RES, "raw"))
                       if f.startswith("seeds_")])
    abl = pd.concat([pd.read_csv(os.path.join(RES, "raw", f)) for f in os.listdir(os.path.join(RES, "raw"))
                     if f.startswith("ablation_")])
    cost = pd.read_csv(os.path.join(RES, "tables", "cost_clean.csv"))
    tag = "KC1_k4_L2_s42_f0"
    noise = pd.read_csv(os.path.join(RES, "noise_hw", f"summary_{tag}.csv")).set_index(["Alcance", "Condicion"])
    meta = json.load(open(os.path.join(RES, "noise_hw", f"meta_{tag}.json"), encoding="utf-8"))
    from src.evaluate import stats_tests
    st15 = stats_tests(pd.concat([main_df[main_df.dataset == "CM1"], seeds])).query("Metrica == 'MCC'").set_index("Comparacion")
    mean = lambda ds, m, met: main_df[(main_df.dataset == ds) & (main_df.model == m)][met].mean()
    DS = ["CM1", "PC1", "KC1"]
    os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
    qubit_png = os.path.join(HERE, "img", "qubit.png")
    fig_qubit(qubit_png)

    prs = Presentation(TEMPLATE)
    slides = list(prs.slides)
    cover, model_slide, thanks = slides[0], slides[1], slides[9]

    # ---- 1. portada ---------------------------------------------------------
    runs = cover.shapes[0].text_frame.paragraphs[0].runs
    runs[3].text = f"“{TITLE}”"
    runs[3].font.size = Pt(28)
    runs[4].text = "Presentado por: " + " · ".join(TEAM[:2])
    runs[4].font.size = Pt(20)
    # segunda linea de autores: <a:br/> + run con el mismo formato
    r_el = runs[4]._r
    br = copy.deepcopy(r_el.getnext()) if r_el.getnext() is not None and r_el.getnext().tag.endswith("}br") else None
    from pptx.oxml.ns import qn
    br = r_el.makeelement(qn("a:br"), {}) if br is None else br
    r2 = copy.deepcopy(r_el)
    r2.find(qn("a:t")).text = " · ".join(TEAM[2:])
    r_el.addnext(br); br.addnext(r2)
    runs[5].text = "Diciembre, 2026"
    notes(cover, "Buenos días. Presentamos nuestro trabajo final del curso TAIS: un clasificador híbrido "
                 "clásico-cuántico para predecir qué módulos de software tienen defectos, y una evaluación "
                 "honesta de si hoy tiene sentido usar computación cuántica para esta tarea.")

    def new(title):
        s = clone_slide(prs, model_slide)
        set_title(s, title); set_footer(s)
        return s

    # ---- 2. agenda ------------------------------------------------------------
    s = new("Agenda")
    bullets(s, ["Problema: defectos de software", "Aprendizaje automático cuántico en 5 minutos",
                "Preguntas de investigación y revisión de literatura", "Propuesta: datos, pipeline y circuito",
                "Resultados: desempeño, configuración, costo y hardware real", "Demostración",
                "Discusión y conclusiones"], size=24)
    notes(s, "Seguimos la estructura del artículo: primero el problema y los conceptos cuánticos mínimos, "
             "luego qué preguntamos y qué dice la literatura, después la propuesta y los resultados, una "
             "demostración corta y, al final, qué concluimos.")

    # ---- 3. problema ----------------------------------------------------------
    s = new("Problema: defectos de software")
    bullets(s, ["Un defecto cuesta más cuanto más tarde se encuentra",
                "No alcanza el tiempo para probar todo con la misma profundidad",
                "**Predicción de defectos (SDP):** estimar qué módulos son propensos a fallar a partir de métricas del código",
                ("LOC, complejidad ciclomática de McCabe, métricas de Halstead", 1),
                ("Los defectuosos son pocos: 8 % a 25 % de los módulos", 1),
                "Pregunta del trabajo: **¿aporta algo un modelo cuántico a esta tarea hoy?**"], size=22)
    notes(s, "La predicción de defectos permite enfocar las pruebas en los módulos de mayor riesgo. Se usan "
             "métricas estáticas como líneas de código, complejidad de McCabe y Halstead. Un detalle clave: "
             "los datos están desbalanceados, así que la exactitud engaña; por eso usamos MCC, F1, AUC y recall.")

    # ---- 4. QML --------------------------------------------------------------
    s = new("¿Qué es el aprendizaje automático cuántico?")
    bullets(s, ["**Qubit:** superposición α|0⟩ + β|1⟩; al medir da 0 o 1 con cierta probabilidad",
                "**Compuertas:** rotaciones R<sub>Y</sub>(θ) y CNOT (entrelazamiento)".replace("<sub>", "").replace("</sub>", ""),
                "**Circuito parametrizado:** los ángulos θ se entrenan como pesos de una red",
                "Salida: valor esperado ⟨Z⟩ ∈ [−1, 1]",
                "Hoy: hardware **NISQ** (pocos qubits, con ruido)"], size=21,
            box=(L0, T0, Cm(17.5), H0))
    picture(s, qubit_png, Cm(20.3), Cm(3.6), height=Cm(12.2))
    notes(s, "Un qubit puede estar en superposición de 0 y 1. Una rotación RY de ángulo theta cambia esa "
             "superposición, y el valor esperado de Z es el coseno de theta. Si los ángulos son parámetros "
             "entrenables, el circuito se comporta como una capa de una red neuronal. Los equipos actuales "
             "tienen pocos qubits y ruido: es la era NISQ.")

    # ---- 5. modelo hibrido ------------------------------------------------------
    s = new("Modelo híbrido: una capa cuántica dentro de una red")
    bullets(s, ["Entrada: 4 componentes PCA de las métricas → 4 ángulos",
                "Capa cuántica: **EstimatorQNN** (Qiskit) → ⟨Z₀⟩",
                "**TorchConnector** la convierte en un módulo de PyTorch",
                "Capa lineal 1→1 + sigmoide → probabilidad de defecto",
                "Entrenamiento de extremo a extremo con Adam",
                "Gradiente por **parameter shift**: 2 circuitos por parámetro y ejemplo"], size=21)
    notes(s, "Seguimos el patrón del capítulo 15 del libro de referencia, del lado Qiskit más PyTorch. El "
             "circuito se envuelve en un EstimatorQNN y TorchConnector lo convierte en una capa más de "
             "PyTorch, así que el bucle de entrenamiento es el de siempre. El costo está en el gradiente: "
             "parameter shift evalúa dos circuitos por cada parámetro y cada ejemplo.")

    # ---- 6. RQs -------------------------------------------------------------
    s = new("Preguntas de investigación")
    bullets(s, ["**RQ1 – Desempeño:** ¿el híbrido es comparable a un MLP y a una regresión logística con la misma entrada y tamaño? ¿Y frente a un Random Forest?",
                "**RQ2 – Configuración:** ¿qué cambia con más qubits (4, 6) y más capas (1, 2)?",
                "**RQ3 – Costo y ruido:** ¿cuánto cuesta entrenarlo y cuánto se degrada con shots, ruido y hardware real?",
                "**RQ4 – Ingeniería:** ¿qué esfuerzo implica para un desarrollador clásico?",
                "Postura: **no buscamos demostrar ventaja cuántica**, sino medirla con honestidad"], size=21)
    notes(s, "Estas son las cuatro preguntas. Quiero remarcar la postura: el objetivo no es demostrar que lo "
             "cuántico gana, sino comparar de forma justa, con la misma entrada, la misma pérdida y una "
             "cantidad de parámetros similar.")

    # ---- 7. literatura --------------------------------------------------------
    s = new("Revisión de literatura")
    remove_body(s)
    table(s, ["Estudio", "Técnica", "Hallazgo"],
          [["Nadim et al., 2024", "QSVC, VQC (simulado)", "QSVC F1 0.76 vs RF 0.73; VQC 0.55; >100 h"],
           ["Nadim et al., 2025", "QSVC (simulado)", "Comparable a SVC solo en algunos casos"],
           ["Mandal et al., 2024", "Recocido D-Wave (real)", "Selección de características competitiva"],
           ["Zhou et al., 2022", "QNN, vulnerabilidades", "Accuracy media máx. 86.3 %"],
           ["Bowles et al., 2024", "12 modelos QML", "Modelos clásicos simples ganan"],
           ["Este trabajo", "Red híbrida + hardware IBM", "Comparación controlada y medición de costo"]],
          L0, Cm(3.3), W0, col_w=[6.5, 8.2, 14.5], size=15, row_h=1.25)
    caption(s, "Búsqueda: arXiv (API) + Google Scholar + snowballing, 2018–2026 → 9 estudios incluidos",
            L0, Cm(13.0), W0, size=14)
    notes(s, "Encontramos muy pocos estudios de QML en predicción de defectos; casi todos son del mismo grupo. "
             "Los kernels cuánticos son lo que mejor rinde; el clasificador variacional, que es el más parecido "
             "al nuestro, queda por debajo de los clásicos. Ninguno evalúa una red híbrida con línea base del "
             "mismo tamaño ni en hardware de compuertas: esa es nuestra brecha.")

    # ---- 8. datos ------------------------------------------------------------------
    s = new("Datos: NASA MDP (versión limpia D'')")
    drows = []
    for ds in DS:
        X, y, _ = load_dataset(ds)
        drows.append([ds, f"{len(y)}", f"{X.shape[1]}", f"{int(y.sum())}", f"{100 * y.mean():.1f} %"])
    bullets(s, ["Versión limpia de Shepperd et al. (2013): sin duplicados ni inconsistencias",
                "Validación cruzada estratificada de 5 folds; CM1 con 3 semillas",
                "Métricas: **MCC**, F1, AUC, recall (no accuracy)"], size=20,
            box=(L0, Cm(10.6), W0, Cm(5.5)))
    table(s, ["Dataset", "Módulos", "Métricas", "Defectuosos", "% defectuosos"], drows,
          Cm(5.0), Cm(3.4), Cm(23.8), size=17, row_h=1.3)
    notes(s, "Usamos tres conjuntos NASA en su versión limpia, porque los originales tienen duplicados que "
             "inflan los resultados. Están desbalanceados: en PC1 solo el 8 % de los módulos tiene defectos, "
             "así que predecir siempre 'sin defecto' daría 92 % de exactitud. Por eso la métrica principal es MCC.")

    # ---- 9. pipeline -------------------------------------------------------------
    s = new("Pipeline del método")
    bullets(s, ["Todo se ajusta **solo con el fold de entrenamiento**",
                "log1p → estandarización → PCA a 4 componentes",
                "Híbrido: escalado a [0, π] para usar cada componente como ángulo",
                "MLP (4→2→1) y RegLog reciben la **misma entrada**",
                "MLP con la **misma pérdida ponderada**, Adam, lote 32 y 15 épocas",
                "Random Forest con todas las métricas: techo clásico"], size=20,
            box=(L0, T0, Cm(16.5), H0))
    picture(s, os.path.join(FIG, "fig1_pipeline.png"), Cm(19.3), Cm(3.2), height=Cm(13.6))
    notes(s, "El principio es la equivalencia: el híbrido y el MLP tienen 14 y 13 parámetros, la misma entrada, "
             "la misma pérdida ponderada por clase y el mismo optimizador. Así, si hay diferencias, se deben al "
             "componente cuántico y no al diseño del experimento.")

    # ---- 10. circuito --------------------------------------------------------------
    s = new("El circuito: 4 qubits, 12 parámetros entrenables")
    remove_body(s)
    picture(s, os.path.join(FIG, "fig2_circuit.png"), Cm(4.0), Cm(3.2), width=Cm(25.8))
    caption(s, "Codificación por ángulos R_Y(x) → ansatz real_amplitudes (L = 2, CNOT en cadena) → medición de ⟨Z⟩ del qubit 0",
            L0, Cm(15.4), W0, size=15)
    notes(s, "Cada componente principal entra como el ángulo de una rotación RY. Después vienen dos capas del "
             "ansatz real_amplitudes: rotaciones entrenables y CNOT que entrelazan los qubits. Medimos el valor "
             "esperado de Z en el qubit 0. En total, 12 parámetros cuánticos más 2 clásicos.")

    # ---- 11. resultados ---------------------------------------------------------
    s = new("Resultados (RQ1): comparable al MLP, por debajo del RF")
    rr = []
    for ds in DS:
        rr.append([ds] + [f"{mean(ds, m, 'MCC'):.2f}" for m in ["H", "M", "LR", "RF"]])
    table(s, ["MCC", "Híbrido", "MLP", "RegLog", "RF"], rr, L0, Cm(3.4), Cm(15.5), size=17, row_h=1.3)
    bullets(s, [f"Wilcoxon en CM1 (15 pares): Híb. vs MLP p = {st15.loc['H vs M'].p_valor:.2f}; vs RegLog p = {st15.loc['H vs LR'].p_valor:.2f}",
                "**Sin diferencias significativas** con los clásicos de igual tamaño",
                "RF gana en PC1 y KC1 (usa todas las métricas)"], size=18,
            box=(L0, Cm(9.4), Cm(15.8), Cm(7.0)))
    picture(s, os.path.join(FIG, "fig3_mcc_f1.png"), Cm(19.5), Cm(3.0), height=Cm(14.0))
    notes(s, "Respuesta a RQ1: el híbrido logra un MCC parecido al del MLP y la regresión logística con la "
             "misma entrada; las diferencias son pequeñas, cambian de signo y no son significativas. El Random "
             "Forest, que ve todas las métricas, es mejor en PC1 y KC1. La variación entre folds es grande, "
             "del mismo orden que las diferencias entre modelos.")

    # ---- 12. ablacion --------------------------------------------------------------
    s = new("Configuración del circuito (RQ2)")
    hm = pd.concat([abl, main_df[main_df.dataset == "CM1"]])
    hh = hm[hm.model == "H"].groupby(["k", "L"]).MCC.mean()
    ne = abl[abl.model == "H-noEnt"].MCC.mean()
    bullets(s, [f"MCC del híbrido en CM1 entre **{hh.min():.2f} y {hh.max():.2f}** según la configuración",
                "Diferencias menores que la variación entre folds",
                "Más qubits o capas → **más costo**, sin mejora clara",
                f"Sin CNOT: MCC {ne:.2f} (con CNOT {hh.loc[(4, 2)]:.2f})",
                "No se observaron *barren plateaus*: el gradiente no se anuló".replace("*", "")], size=20,
            box=(L0, T0, Cm(16.0), H0))
    picture(s, os.path.join(FIG, "fig4_ablation.png"), Cm(19.0), Cm(3.6), height=Cm(12.5))
    notes(s, "Variamos el número de qubits y de capas en CM1. El desempeño cambia poco y dentro del ruido "
             "entre folds; el costo, en cambio, crece con el número de parámetros. Quitar el entrelazamiento "
             "tampoco empeoró el resultado, lo que coincide con lo que reportan Bowles y colegas: el "
             "entrelazamiento no garantiza ventaja.")

    # ---- 13. costo y hardware ----------------------------------------------------------
    s = new("Costo y hardware real (RQ3)")
    c42 = cost[(cost.k == 4) & (cost.L == 2)]
    cvv = lambda ds, m: c42[(c42.dataset == ds) & (c42.model == m)].train_secs_15ep.iloc[0]
    hwr = noise.loc[("subconjunto hardware", "hardware")]
    bullets(s, [f"Entrenar el híbrido: **{cvv('CM1','H'):.0f} s** (CM1) a **{cvv('KC1','H'):.0f} s** (KC1); el MLP: {cvv('KC1','M'):.2f} s",
                f"≈ {round(min(cvv(d,'H')/cvv(d,'M') for d in DS), -2):,.0f}–{round(max(cvv(d,'H')/cvv(d,'M') for d in DS), -2):,.0f} veces más lento que el MLP".replace(",", " "),
                f"Hardware IBM real: **{meta['hardware']['backend']}**, 50 muestras, 1 024 shots, {meta['hardware'].get('qpu_seconds', 17)} s de QPU",
                f"Coincide con el simulador en **{100 * hwr.Concordancia:.0f} %** de las predicciones",
                f"Error medio de ⟨Z⟩: {hwr.MAE_Z:.3f} (con mitigación por defecto)"], size=19,
            box=(L0, T0, Cm(17.0), H0))
    picture(s, os.path.join(FIG, "fig7_noise_hw.png"), Cm(19.8), Cm(3.4), height=Cm(12.8))
    notes(s, "El híbrido es unas mil veces más lento de entrenar que un MLP del mismo tamaño, por el gradiente "
             "con parameter shift. Ejecutamos la inferencia de 50 muestras de KC1 en el procesador real ibm_fez: "
             "consumió 17 segundos de QPU y coincidió con el simulador en casi todas las predicciones. Con un "
             "circuito tan pequeño, el ruido no es el problema; el costo y la capacidad sí.")

    # ---- 14. demo ----------------------------------------------------------------------------
    s = new("Demostración: web local")
    remove_body(s)
    picture(s, os.path.join(FIG, "demo_web.png"), Cm(4.4), Cm(3.0), height=Cm(13.6))
    caption(s, "python -m uvicorn demo.app:app  →  compara los cuatro modelos para un módulo de prueba",
            L0, Cm(16.6), W0, size=13)
    notes(s, "La web carga el modelo híbrido entrenado y los modelos clásicos. Elegimos un módulo de prueba y "
             "vemos la probabilidad de defecto de cada modelo, los cuatro ángulos que entran al circuito y el "
             "valor de Z. Para las muestras que corrimos en IBM, muestra también el resultado del hardware real.")

    # ---- 14b. demo: aciertos y errores en todo el fold ------------------------------------------
    s = new("Demostración: ¿dónde se equivoca cada modelo?")
    remove_body(s)
    picture(s, os.path.join(FIG, "demo_web_fold.png"), Cm(2.2), Cm(3.4), width=Cm(29.5))
    caption(s, "Cada columna es un módulo de prueba de KC1 · verde oscuro: defecto detectado · rojo: no detectado · "
               "naranja: falsa alarma", L0, Cm(16.6), W0, size=13)
    notes(s, "Este panel evalúa todo el fold de prueba. Cada columna es un módulo y cada fila un modelo; el color "
             "dice si acertó o qué tipo de error cometió. Los defectos que el híbrido no detecta son casi los mismos "
             "que no detecta el MLP: 30 de 32 en KC1. Eso indica que el límite está en la entrada de cuatro "
             "componentes, no en el modelo. La última fila es el hardware real de IBM, que repite casi exactamente "
             "las decisiones del simulador.")

    # ---- 15. discusion ------------------------------------------------------------------------
    s = new("Discusión: ¿tiene sentido hoy?")
    bullets(s, ["Con 4 qubits el circuito es una función suave de baja frecuencia: **no más expresiva que un MLP pequeño**",
                "Reducir a 4 componentes pierde información que el RF sí usa",
                "Un circuito de 4 qubits se simula en una laptop: **no puede haber ventaja computacional**",
                "RQ4: TorchConnector integra bien, pero hay costo alto, APIs cambiantes y valores por defecto ocultos",
                ("EstimatorQNN agrega ruido (precisión 1/64) incluso en el simulador “exacto”", 1),
                "Amenazas: pocas semillas, datos NASA en C, umbral fijo, 50 muestras en hardware"], size=19)
    notes(s, "¿Por qué el híbrido queda donde queda? La codificación por ángulos produce funciones suaves de "
             "baja frecuencia, la PCA descarta información y los datos de defectos tienen un techo bajo. Además, "
             "con 4 qubits todo se simula en una laptop, así que no puede haber ventaja de cómputo. En RQ4, la "
             "integración con PyTorch es buena, pero encontramos un valor por defecto que agrega ruido aun en el "
             "simulador exacto. Mencionamos también las amenazas a la validez.")

    # ---- 16. conclusiones -----------------------------------------------------------------------
    s = new("Conclusiones y trabajo futuro")
    bullets(s, ["El híbrido es **viable** y comparable a clásicos del mismo tamaño",
                "**No ofrece ventaja**: un RF o una RegLog rinden igual o mejor en milisegundos",
                "El hardware real reproduce casi todas las decisiones del simulador",
                "Futuro:",
                ("Re-carga de datos, más qubits y gradientes adjuntos", 1),
                ("Kernels cuánticos (QSVC) con el mismo protocolo", 1),
                ("Métricas de proceso y datos a nivel de commit", 1),
                ("Entrenar en hardware con mitigación de errores", 1)], size=21)
    notes(s, "En conclusión: el modelo híbrido funciona y es comparable a modelos clásicos de su tamaño, pero "
             "hoy no aporta ventaja práctica para predecir defectos. Como trabajo futuro proponemos probar otras "
             "codificaciones, kernels cuánticos y datos más ricos.")

    # ---- 17. gracias --------------------------------------------------------------------------------
    move_to_end(prs, thanks)
    for sh in thanks.shapes:
        if sh.name == "Subtítulo 2":
            sh.text_frame.paragraphs[0].runs[0].text = SHORT
            for r in sh.text_frame.paragraphs[0].runs[1:]:
                r.text = ""
        if sh.name == "Marcador de contenido 2":
            tf = sh.text_frame; tf.clear()
            p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = ("«La naturaleza no es clásica, maldita sea, y si quieres hacer una simulación de la "
                      "naturaleza, será mejor que la hagas cuántica.»")
            r.font.size = Pt(22); r.font.italic = True
            p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
            r2 = p2.add_run(); r2.text = "— Richard P. Feynman, «Simulating Physics with Computers» (1982)"
            r2.font.size = Pt(16); r2.font.color.rgb = GRAY
            pPr = p._p.get_or_add_pPr(); pPr.set("indent", "0"); pPr.set("marL", "0")
            for el in pPr.findall("{http://schemas.openxmlformats.org/drawingml/2006/main}buNone"):
                pPr.remove(el)
            from pptx.oxml.ns import qn
            for pp in (p, p2):
                ppr = pp._p.get_or_add_pPr(); ppr.set("indent", "0"); ppr.set("marL", "0")
                ppr.insert(0, ppr.makeelement(qn("a:buNone"), {}))
    notes(thanks, "Cerramos con Feynman, que en 1981 propuso usar computadoras cuánticas para simular la "
                  "naturaleza. Nuestro resultado es coherente con esa idea: la ventaja cuántica se espera en "
                  "problemas cuánticos, no necesariamente en clasificar módulos de software. Muchas gracias; "
                  "quedamos atentos a sus preguntas.")

    # quitar las diapositivas de ejemplo 2-9 de la plantilla
    for sl in slides[1:9]:
        delete_slide(prs, sl)
    prs.save(OUT)
    print("PPTX:", OUT, "| diapositivas:", len(prs.slides))


if __name__ == "__main__":
    main()
