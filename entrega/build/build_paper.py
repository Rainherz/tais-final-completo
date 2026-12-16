"""Genera el articulo IEEE (paper/articulo_IEEE.docx) sobre la plantilla del curso.

- Usa los estilos originales de la plantilla (paper title, Author, Abstract, Keywords,
  Heading 1-5, Body Text, bullet list, equation, figure caption, table head,
  table col head, table copy, references).
- Las citas [@clave] se numeran por orden de primera aparicion (estilo IEEE).
- Las cifras de resultados se leen de results/ (ver content.py).
- Con --pdf exporta el PDF con LibreOffice y cuenta las paginas con pdfinfo.

  python build_paper.py --pdf   (requiere python-docx, pandas, numpy, scipy, scikit-learn)
"""
from __future__ import annotations

import argparse
import copy
import os
import re
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "snapshot")
sys.path.insert(0, HERE)
from references import REFS  # noqa: E402

TEMPLATE = os.path.join(HERE, "template_IEEE_transitional.docx")
OUT = os.path.join(os.path.dirname(HERE), "articulo_IEEE_final.docx")


# --------------------------------------------------------------------------- #
class Builder:
    def __init__(self, fig_order, tab_order):
        self.doc = Document(TEMPLATE)
        self.cites: list[str] = []
        self.F = {k: i + 1 for i, k in enumerate(fig_order)}
        self.T = {k: i + 1 for i, k in enumerate(tab_order)}
        self._prepare()

    # ---- limpieza de la plantilla ----------------------------------------
    def _prepare(self):
        d = self.doc
        body = d.element.body
        paras = d.paragraphs
        self.title_p = paras[0]
        # quitar la nota de subtitulos y el parrafo vacio
        for p in (paras[1], paras[2]):
            p._p.getparent().remove(p._p)
        paras = d.paragraphs
        # paras[1] = fin de la seccion del titulo (sectPr); autores = paras[2..5]; paras[6] = sectPr autores
        self.author_ps = paras[2:6]
        self.author_sect_p = paras[6]
        # quitar la seccion vacia de 3 columnas (segunda fila de autores)
        paras[7]._p.getparent().remove(paras[7]._p)
        # el cuerpo: todo entre el Abstract y el parrafo con el sectPr de 2 columnas
        elems = list(body)
        start = elems.index(d.paragraphs[7]._p)            # Abstract
        end = None
        for i, el in enumerate(elems):
            if i > start and el.tag == qn("w:p") and el.find(".//" + qn("w:sectPr")) is not None:
                end = i
                break
        for el in elems[start:end]:
            body.remove(el)
        self.anchor = elems[end]                            # parrafo con sectPr (2 columnas)
        for el in elems[end + 1:]:                          # texto guia final de la plantilla
            if el.tag == qn("w:p") and el.find(".//" + qn("w:sectPr")) is None:
                body.remove(el)
        for r in self.anchor.findall(qn("w:r")):
            self.anchor.remove(r)
        # tabla de la plantilla: se toma su tblPr como modelo de bordes
        self.tbl_model = None
        tpl = Document(TEMPLATE)
        if tpl.tables:
            self.tbl_model = copy.deepcopy(tpl.tables[0]._tbl.tblPr)
        # pies de pagina de la plantilla ("XXX-X-XXXX-XXXX-X/XX/$XX.00 ©20XX IEEE")
        for sec in d.sections:
            for hf in (sec.footer, sec.first_page_footer, sec.even_page_footer,
                       sec.header, sec.first_page_header, sec.even_page_header):
                for par in hf.paragraphs:
                    if "XX" in par.text or "IEEE" in par.text:
                        for r in par.runs:
                            r.text = ""
        # numeracion de tablas en espanol ("TABLA I")
        numbering = d.part.numbering_part.element
        for lvl in numbering.iter(qn("w:lvlText")):
            v = lvl.get(qn("w:val"))
            if v and "TABLE" in v:
                lvl.set(qn("w:val"), v.replace("TABLE", "TABLA"))

    # ---- utilidades -------------------------------------------------------
    def _new_p(self, style):
        p = self.doc.add_paragraph(style=style)
        self.anchor.addprevious(p._p)
        return p

    def cite(self, keys):
        nums = []
        for k in keys:
            k = k.strip().lstrip("@")
            if k not in REFS:
                raise KeyError(f"referencia desconocida: {k}")
            if k not in self.cites:
                self.cites.append(k)
            nums.append(self.cites.index(k) + 1)
        nums = sorted(set(nums))
        # rangos: [3]–[5]
        out, i = [], 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                j += 1
            out.append(f"[{nums[i]}]" if j - i < 2 else f"[{nums[i]}]–[{nums[j]}]")
            if j - i == 1:
                out[-1] = f"[{nums[i]}], [{nums[j]}]"
            i = j + 1
        return ", ".join(out)

    def _expand(self, text):
        text = re.sub(r"\[(@[^\]]+)\]", lambda m: self.cite(m.group(1).split(";")), text)
        text = re.sub(r"\{fig:(\w+)\}", lambda m: f"Fig. {self.F[m.group(1)]}", text)
        text = re.sub(r"\{tab:(\w+)\}", lambda m: f"Tabla {roman(self.T[m.group(1)])}", text)
        return text

    def _runs(self, p, text, base_italic=False, size=None):
        text = self._expand(text)
        for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|<sub>[^<]+</sub>|<sup>[^<]+</sup>)", text):
            if not tok:
                continue
            r = None
            if tok.startswith("**"):
                r = p.add_run(tok[2:-2]); r.bold = True
            elif tok.startswith("*"):
                r = p.add_run(tok[1:-1]); r.italic = not base_italic
            elif tok.startswith("<sub>"):
                r = p.add_run(tok[5:-6]); r.font.subscript = True
            elif tok.startswith("<sup>"):
                r = p.add_run(tok[5:-6]); r.font.superscript = True
            else:
                r = p.add_run(tok)
            if base_italic and not tok.startswith("*"):
                r.italic = True
            if size:
                r.font.size = size
        return p

    # ---- bloques ------------------------------------------------------------
    def title(self, text):
        p = self.title_p
        for r in list(p.runs):
            r._r.getparent().remove(r._r)
        p.add_run(text)

    def authors(self, people):
        """people: lista de (nombre, [lineas de afiliacion]). Una columna por autor."""
        for p in self.author_ps[1:]:
            p._p.getparent().remove(p._p)
        first = self.author_ps[0]
        for r in list(first._p.findall(qn("w:r"))):
            first._p.remove(r)
        cur = first
        for i, (name, lines) in enumerate(people):
            if i > 0:
                newp = copy.deepcopy(first._p)
                for r in list(newp.findall(qn("w:r"))):
                    newp.remove(r)
                cur._p.addnext(newp)
                from docx.text.paragraph import Paragraph
                cur = Paragraph(newp, first._parent)
            if i > 0:
                cur.add_run().add_break(WD_BREAK.COLUMN)
            r = cur.add_run(name); r.font.size = Pt(11)
            for ln in lines:
                r.add_break()
                r2 = cur.add_run(ln); r2.font.size = Pt(9)
                r2.italic = ln.startswith("(")
                r = r2
        cols = self.author_sect_p._p.find(".//" + qn("w:cols"))
        cols.set(qn("w:num"), str(len(people)))
        cols.set(qn("w:space"), "216")

    def abstract(self, text):
        p = self._new_p("Abstract")
        r = p.add_run("Resumen—"); r.bold = True; r.italic = True
        self._runs(p, text)
        for r in p.runs:
            r.bold = True

    def keywords(self, text):
        p = self._new_p("Keywords")
        r = p.add_run("Palabras clave—"); r.italic = True; r.bold = True
        r2 = p.add_run(text); r2.italic = True; r2.bold = True

    def h1(self, t): self._new_p("Heading 1").add_run(t)
    def h2(self, t): self._new_p("Heading 2").add_run(t)
    def h3(self, t): self._new_p("Heading 3").add_run(t)
    def h5(self, t): self._new_p("Heading 5").add_run(t)

    def p(self, text):
        return self._runs(self._new_p("Body Text"), text)

    def bullets(self, items):
        for it in items:
            self._runs(self._new_p("bullet list"), it)

    def code(self, lines, caption=None):
        """Listado de codigo en monoespaciado, con borde fino (no numerado)."""
        for i, ln in enumerate(lines):
            p = self._new_p("Normal")
            pf = p.paragraph_format
            pf.space_before = Pt(4 if i == 0 else 0)
            pf.space_after = Pt(4 if i == len(lines) - 1 else 0)
            pf.keep_with_next = i < len(lines) - 1
            pf.left_indent = Cm(0.1)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            pf.first_line_indent = Cm(0)
            r = p.add_run(ln if ln else " ")
            r.font.name = "Courier New"
            r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Courier New")
            r.font.size = Pt(6.5)
            pPr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:fill"), "F2F2F2")
            pPr.append(shd)
        if caption:
            cp = self._new_p("Body Text")
            self._runs(cp, caption)

    def eq(self, text, n):
        p = self._new_p("equation")
        p.add_run("\t")
        self._runs(p, text)
        p.add_run(f"\t({n})")
        for r in p.runs:
            r.font.name = "Times New Roman"
            rf = r._r.get_or_add_rPr().get_or_add_rFonts()
            for att in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                rf.set(qn(att), "Times New Roman")

    def fig(self, key, path, caption, width_cm=8.4):
        assert self.F[key] == self._next_fig(), f"figura fuera de orden: {key}"
        p = self._new_p("Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(path, width=Cm(width_cm))
        self._runs(self._new_p("figure caption"), caption)

    _fig_counter = 0
    _tab_counter = 0

    def _next_fig(self):
        self._fig_counter += 1
        return self._fig_counter

    def _next_tab(self):
        self._tab_counter += 1
        return self._tab_counter

    def table(self, key, caption, header, rows, widths_cm=None, font_pt=7.5):
        assert self.T[key] == self._next_tab(), f"tabla fuera de orden: {key}"
        cap = self._new_p("table head")
        self._runs(cap, caption)
        cap.paragraph_format.keep_with_next = True
        t = self.doc.add_table(rows=len(rows) + 1, cols=len(header))
        self.anchor.addprevious(t._tbl)
        if self.tbl_model is not None:
            t._tbl.remove(t._tbl.tblPr)
            t._tbl.insert(0, copy.deepcopy(self.tbl_model))
        t.alignment = 1
        for j, h in enumerate(header):
            c = t.rows[0].cells[j]
            c.paragraphs[0].style = self.doc.styles["table col head"]
            self._runs(c.paragraphs[0], h, size=Pt(font_pt))
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                c = t.rows[i + 1].cells[j]
                c.paragraphs[0].style = self.doc.styles["table copy"]
                self._runs(c.paragraphs[0], str(v), size=Pt(font_pt))
                if j > 0:
                    c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        if widths_cm:
            # LibreOffice respeta la rejilla (gridCol) y el ancho de tabla, no solo el de celda
            t.autofit = False
            tblPr = t._tbl.tblPr
            for tag in ("w:tblW", "w:tblLayout"):
                old = tblPr.find(qn(tag))
                if old is not None:
                    tblPr.remove(old)
            tw = OxmlElement("w:tblW"); tw.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
            tw.set(qn("w:type"), "dxa"); tblPr.append(tw)
            lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
            for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
                gc.set(qn("w:w"), str(int(widths_cm[j] * 567)))
            for row in t.rows:
                for j, w in enumerate(widths_cm):
                    row.cells[j].width = Cm(w)
        for row in t.rows:          # no partir filas entre columnas
            trPr = row._tr.get_or_add_trPr()
            cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        sp = self._new_p("Normal")   # espacio despues de la tabla
        sp.paragraph_format.space_after = Pt(4)

    def references(self):
        self.h5("Referencias")
        for k in self.cites:
            p = self._new_p("references")
            txt = REFS[k]
            for tok in re.split(r"(<i>[^<]+</i>)", txt):
                if tok.startswith("<i>"):
                    p.add_run(tok[3:-4]).italic = True
                elif tok:
                    p.add_run(tok)

    def save(self):
        unused = [k for k in REFS if k not in self.cites]
        if unused:
            print("AVISO: referencias no citadas:", unused)
        self.doc.save(OUT)
        return OUT


def roman(n):
    vals = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s; n -= v
    return out


def export_pdf(docx_path):
    """Exporta a PDF con LibreOffice (soffice --headless) y cuenta las paginas con pdfinfo."""
    import subprocess
    outdir = os.path.dirname(os.path.abspath(docx_path))
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", outdir,
                    os.path.abspath(docx_path)], check=True, capture_output=True)
    pdf = os.path.splitext(docx_path)[0] + ".pdf"
    info = subprocess.run(["pdfinfo", pdf], check=True, capture_output=True, text=True).stdout
    pages = int(next(l.split()[-1] for l in info.splitlines() if l.startswith("Pages:")))
    return pages, pdf


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()
    import content
    b = Builder(content.FIG_ORDER, content.TAB_ORDER)
    content.build(b)
    out = b.save()
    print("DOCX:", out, "| referencias citadas:", len(b.cites))
    if a.pdf:
        pages, pdf = export_pdf(out)
        print(f"PDF: {pdf} | paginas: {pages}")
