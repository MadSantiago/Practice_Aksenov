"""Библиотека сборки отчёта: использует стили и разметку страниц эталонного .docx."""
import copy
import re
import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm
from lxml import etree

NS = nsdecls("w", "m")
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


class Report:
    def __init__(self, template, labels=None, pages=None):
        self.doc = Document(template)
        self.body = self.doc.element.body
        kids = list(self.body)
        sects = [e.find(qn("w:pPr")).find(qn("w:sectPr")) for e in kids
                 if e.tag == qn("w:p") and e.find(qn("w:pPr")) is not None
                 and e.find(qn("w:pPr")).find(qn("w:sectPr")) is not None]
        self.sect_portrait = copy.deepcopy(sects[0])      # с колонтитулом
        self.sect_landscape = copy.deepcopy(sects[1])
        self.final_sect = kids[-1]
        for e in kids[:-1]:
            self.body.remove(e)
        for rid, rel in list(self.doc.part.rels.items()):  # убрать рисунки эталона
            if rel.reltype.endswith("/image"):
                del self.doc.part.rels[rid]
        self.numbering = self.doc.part.numbering_part.element
        self.next_num = 100
        self.labels, self.known = {}, labels or {}
        self.counters, self.sources, self.src_order = {}, {}, []
        self.pages, self.toc = pages or {}, []
        self.toc_anchor = None
        self.math_cache = {}
        self.chapter = "0"

    # ---------- служебное ----------
    def emit(self, el):
        self.final_sect.addprevious(el)
        return el

    def x(self, xml):
        return parse_xml(xml.replace("<w:", "<w:", 1).replace(">", " %s>" % NS, 1) if NS not in xml else xml)

    def para(self, inner, ppr=""):
        xml = f'<w:p {NS}>' + (f"<w:pPr>{ppr}</w:pPr>" if ppr else "") + inner + "</w:p>"
        return parse_xml(xml)

    # ---------- ссылки и источники ----------
    def define_sources(self, d):
        self.sources = d

    def _cite(self, m):
        keys = [k.strip().lstrip("@") for k in m.group(1).split(",")]
        nums = []
        for k in keys:
            if k not in self.sources:
                raise KeyError("нет источника " + k)
            if k not in self.src_order:
                self.src_order.append(k)
            nums.append(self.src_order.index(k) + 1)
        nums = sorted(set(nums))
        return "[" + ", ".join(map(str, nums)) + "]"

    def resolve(self, text):
        text = re.sub(r"\[(@[a-z0-9_@, ]+)\]", self._cite, text)

        def ref(m):
            key = m.group(1) + ":" + m.group(2)
            return self.known.get(key, "?")
        return re.sub(r"\{(tab|fig|lst|eq|app):([a-z0-9_]+)\}", ref, text)

    # ---------- текст ----------
    def runs(self, text, base_rpr=""):
        text = self.resolve(text)
        out = []
        for tok in re.split(r"(\*\*.+?\*\*|_\{.+?\}|\^\{.+?\}|\[\[.+?\]\])", text):
            if not tok:
                continue
            rpr = base_rpr
            if tok.startswith("**"):
                tok, rpr = tok[2:-2], rpr + "<w:b/>"
            elif tok.startswith("_{"):
                tok, rpr = tok[2:-1], rpr + '<w:vertAlign w:val="subscript"/>'
            elif tok.startswith("^{"):
                tok, rpr = tok[2:-1], rpr + '<w:vertAlign w:val="superscript"/>'
            elif tok.startswith("[["):
                tok, rpr = tok[2:-2], rpr + '<w:highlight w:val="yellow"/>'
            r = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
            out.append(f'<w:r>{r}<w:t xml:space="preserve">{escape(tok)}</w:t></w:r>')
        return "".join(out)

    def p(self, text, ppr="", keep=False):
        if keep:
            ppr = "<w:keepNext/>" + ppr
        return self.emit(self.para(self.runs(text), ppr))

    def p0(self, text):          # без абзацного отступа
        return self.p(text, '<w:ind w:firstLine="0"/>')

    def bullets(self, items):
        for t in items:
            self.p(t, '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="10"/></w:numPr>')

    def new_num(self):
        self.next_num += 1
        n = self.next_num
        self.numbering.append(parse_xml(
            f'<w:num {NS} w:numId="{n}"><w:abstractNumId w:val="9"/>'
            f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'))
        return n

    def numbered(self, items, num=None):
        n = num or self.new_num()
        for t in items:
            self.p(t, f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{n}"/></w:numPr>')
        return n

    # ---------- заголовки ----------
    def _heading(self, style, text, toc_level):
        el = self.emit(self.para(self.runs(text), f'<w:pStyle w:val="{style}"/>'))
        if toc_level:
            self.toc.append((toc_level, self.resolve(text)))
        return el

    def h1(self, text):
        self.chapter = text.split()[0]
        return self._heading("1", text, 1)

    def h2(self, text):
        return self._heading("21", text, 2)

    def h3(self, text):
        return self._heading("31", text, 0)

    def hstruct(self, text):
        return self._heading("aff8", text, 1)

    def hplain(self, text):
        return self._heading("aff9", text, 0)

    def happ(self, text):
        return self._heading("affa", text, 0)

    # ---------- нумерация объектов ----------
    def label(self, kind, key, prefix=None):
        pre = prefix or self.chapter
        c = self.counters.get((kind, pre), 0) + 1
        self.counters[(kind, pre)] = c
        num = f"{pre}.{c}"
        self.labels[f"{kind}:{key}"] = num
        return num

    # ---------- таблицы ----------
    def table(self, key, caption, headers, rows, widths, center_cols=()):
        assert sum(widths) == 9638, (key, sum(widths))
        num = self.label("tab", key)
        self.emit(self.para(self.runs(f"Таблица {num} – {caption}"), '<w:pStyle w:val="affb"/>'))
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        long_tbl = len(rows) > 14

        def cell(w, text, bold, center, keep):
            jc = '<w:jc w:val="center"/>' if center else ""
            kn = "<w:keepNext/>" if keep else ""
            rpr = "<w:b/>" if bold else ""
            return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/></w:tcPr>'
                    f'<w:p><w:pPr><w:pStyle w:val="affe"/>{kn}{jc}</w:pPr>{self.runs(text, rpr)}</w:p></w:tc>')
        trs = ['<w:tr><w:trPr><w:cantSplit/><w:tblHeader/><w:jc w:val="center"/></w:trPr>'
               + "".join(cell(w, h, True, True, True) for w, h in zip(widths, headers)) + "</w:tr>"]
        for i, row in enumerate(rows):
            keep = (i < 2) if long_tbl else (i < len(rows) - 1)
            bold = isinstance(row, tuple) and row and row[0] == "__b__"
            cells = row[1:] if bold else row
            trs.append('<w:tr><w:trPr><w:cantSplit/><w:jc w:val="center"/></w:trPr>' + "".join(
                cell(w, c, bold, j in center_cols, keep) for j, (w, c) in enumerate(zip(widths, cells))) + "</w:tr>")
        xml = (f'<w:tbl {NS}><w:tblPr><w:tblStyle w:val="aff0"/><w:tblW w:w="0" w:type="auto"/><w:jc w:val="center"/>'
               '<w:tblLayout w:type="fixed"/><w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" '
               f'w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>' + "".join(trs) + "</w:tbl>")
        self.emit(parse_xml(xml))
        self.emit(self.para("", '<w:spacing w:after="0"/>'))   # отступ после таблицы
        return num

    # ---------- листинги ----------
    def listing(self, key, caption, text, prefix=None, keep=None):
        num = self.label("lst", key, prefix)
        self.emit(self.para(self.runs(f"Листинг {num} – {caption}"), '<w:pStyle w:val="affd"/>'))
        lines = text.rstrip("\n").split("\n")
        keep = (len(lines) <= 45) if keep is None else keep
        ps = []
        for i, ln in enumerate(lines):
            kn = "<w:keepNext/>" if keep and i < len(lines) - 1 else ""
            if ln.startswith("[[") and ln.endswith("]]"):
                run = f'<w:r><w:rPr><w:highlight w:val="yellow"/></w:rPr><w:t xml:space="preserve">{escape(ln[2:-2])}</w:t></w:r>'
            else:
                run = (f'<w:r><w:t xml:space="preserve">{escape(ln)}</w:t></w:r>' if ln else "")
            ps.append(f'<w:p><w:pPr><w:pStyle w:val="afff"/>{kn}</w:pPr>{run}</w:p>')
        xml = (f'<w:tbl {NS}><w:tblPr><w:tblStyle w:val="aff0"/><w:tblW w:w="0" w:type="auto"/>'
               '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" '
               'w:noHBand="0" w:noVBand="1"/></w:tblPr><w:tblGrid><w:gridCol w:w="9638"/></w:tblGrid>'
               '<w:tr>' + ('<w:trPr><w:cantSplit/></w:trPr>' if keep else "") +
               '<w:tc><w:tcPr><w:tcW w:w="9638" w:type="dxa"/></w:tcPr>' + "".join(ps) + "</w:tc></w:tr></w:tbl>")
        self.emit(parse_xml(xml))
        self.emit(self.para("", '<w:spacing w:after="0"/>'))
        return num

    # ---------- рисунки ----------
    def sect_break(self, landscape_after=False, closing_landscape=False):
        sect = copy.deepcopy(self.sect_landscape if closing_landscape else self.sect_portrait)
        if not closing_landscape and sect.find(qn("w:footerReference")) is None:
            pass
        p = parse_xml(f'<w:p {NS}><w:pPr><w:spacing w:line="20" w:lineRule="exact"/><w:ind w:firstLine="0"/>'
                      '<w:rPr><w:sz w:val="2"/></w:rPr></w:pPr></w:p>')
        p.find(qn("w:pPr")).append(sect)
        self.emit(p)

    def figure(self, key, caption, path, width_cm, landscape=False):
        num = self.label("fig", key)
        if landscape:
            self.sect_break(closing_landscape=False)       # закрыть книжную секцию
        par = self.doc.add_paragraph()
        par._p.getparent().remove(par._p)
        par = self.doc.add_paragraph()
        ppr = par._p.get_or_add_pPr()
        ppr.append(parse_xml(f'<w:pStyle {NS} w:val="afff0"/>'))
        par.add_run().add_picture(str(path), width=Cm(width_cm))
        self.emit(par._p) if par._p.getparent() is None else None
        self.emit(self.para(self.runs(f"Рисунок {num} – {caption}"), '<w:pStyle w:val="affc"/>'))
        if landscape:
            self.sect_break(closing_landscape=True)         # закрыть альбомную секцию
        return num

    # ---------- формулы ----------
    def omml(self, latex):
        if latex in self.math_cache:
            return copy.deepcopy(self.math_cache[latex])
        latex_in = latex
        latex = re.sub(r"([А-Яа-яЁё][А-Яа-яЁё,]*)", r"\\mathrm{\1}", latex)
        latex = re.sub(r"\b(MSS|RTT|TLS|TCP|CDN)\b", r"\\mathrm{\1}", latex)
        with tempfile.TemporaryDirectory() as t:
            src, out = Path(t, "m.md"), Path(t, "m.docx")
            src.write_text(f"$${latex}$$\n", encoding="utf8")
            subprocess.run(["pandoc", str(src), "-o", str(out)], check=True)
            import zipfile
            xml = zipfile.ZipFile(out).read("word/document.xml")
        root = etree.fromstring(xml)
        node = root.find(".//{%s}oMath" % M_NS)
        order = ["begChr", "sepChr", "endChr", "grow", "shp", "ctrlPr"]
        for dpr in node.iter("{%s}dPr" % M_NS):
            kids = sorted(list(dpr), key=lambda e: order.index(etree.QName(e).localname) if etree.QName(e).localname in order else 99)
            for k in kids:
                dpr.remove(k)
            for k in kids:
                dpr.append(k)
        self.math_cache[latex_in] = node
        return copy.deepcopy(node)

    def formula(self, key, latex):
        num = self.label("eq", key)
        p = self.para("", '<w:keepNext/><w:tabs><w:tab w:val="center" w:pos="4819"/><w:tab w:val="right" w:pos="9638"/></w:tabs>'
                          '<w:ind w:firstLine="0"/><w:jc w:val="left"/>')
        p.append(parse_xml(f'<w:r {NS}><w:tab/></w:r>'))
        p.append(self.omml(latex))
        p.append(parse_xml(f'<w:r {NS}><w:tab/><w:t>({num})</w:t></w:r>'))
        self.emit(p)

    def where(self, items):
        for i, t in enumerate(items):
            ind = '<w:ind w:firstLine="0"/>' if i == 0 else '<w:ind w:left="510" w:firstLine="0"/>'
            self.p(("где " if i == 0 else "") + t, ind)

    # ---------- оглавление ----------
    def toc_placeholder(self):
        self.toc_anchor = self.emit(self.para(""))

    def fill_toc(self):
        anchor = self.toc_anchor
        items = self.toc
        for i, (lvl, text) in enumerate(items):
            style = "110" if lvl == 1 else "210"
            pg = self.pages.get(text, 0)
            pre = ""
            if i == 0:
                pre = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \\o "1-2" \\h \\z \\u </w:instrText></w:r>'
                       '<w:r><w:fldChar w:fldCharType="separate"/></w:r>')
            post = '<w:r><w:fldChar w:fldCharType="end"/></w:r>' if i == len(items) - 1 else ""
            el = self.para(pre + f'<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r><w:r><w:tab/><w:t>{pg}</w:t></w:r>' + post,
                           f'<w:pStyle w:val="{style}"/>')
            anchor.addprevious(el)
        anchor.getparent().remove(anchor)

    def save(self, path):
        cp = self.doc.core_properties
        cp.author = "Студент"
        cp.title = "Отчёт по учебной практике. Вариант 2, ОКВЭД 58.29"
        self.doc.save(path)
