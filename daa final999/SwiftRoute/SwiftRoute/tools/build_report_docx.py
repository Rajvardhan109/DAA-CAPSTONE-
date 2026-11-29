"""Builds a professionally formatted Word report from docs/REPORT.md
(cover page, contents, styled tables, centred figures, header/footer with page numbers)."""
import copy
import re
import subprocess
import sys
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

NAVY, ACCENT, ZEBRA = "1F3864", RGBColor(0x1F, 0x38, 0x64), "F2F5FA"
SRC, OUT = "docs/REPORT.md", "docs/SwiftRoute_Report.docx"
TITLE = dict(name="Rajvardhan Singh", roll="2501010132", prog="B.Tech CSE (2nd year)", uni="K.R. Mangalam University",
             date="27 November 2026")


def shade(cell, hex_):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_)
    tcPr.append(shd)


def borders(tbl):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:space"), "0"); e.set(qn("w:color"), "B7C0D0")
        b.append(e)
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    tblPr.append(b)
    w = tblPr.find(qn("w:tblW"))
    if w is None:
        w = OxmlElement("w:tblW"); tblPr.append(w)
    w.set(qn("w:type"), "pct"); w.set(qn("w:w"), "5000")


def field(par, instr):
    for t, txt in (("begin", None), (None, instr), ("end", None)):
        r = par.add_run()
        if t:
            f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t); r._r.append(f)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)
        r.font.size = Pt(9)


def main():
    md = open(SRC, encoding="utf-8").read()
    toc = re.findall(r"^\d+\. \[(.+?)\]\(#", md, flags=re.M)
    body = md[md.index("## 1. Abstract"):]
    body = re.sub(r"!\[[^\]]*\]\(", "![](", body)      # no auto-caption from alt text; our own italic captions are used
    open("/tmp/report_body.md", "w", encoding="utf-8").write(body)
    subprocess.run(["pandoc", "/tmp/report_body.md", "-o", "/tmp/report_raw.docx", "--resource-path=docs"], check=True)
    doc = Document("/tmp/report_raw.docx")

    # ---- base styles
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Inches(1); sec.top_margin = sec.bottom_margin = Inches(0.9)
    for name, size, color in (("Normal", 10.5, None), ("Body Text", 10.5, None), ("First Paragraph", 10.5, None),
                              ("Compact", 10, None), ("Heading 1", 17, ACCENT), ("Heading 2", 13.5, ACCENT),
                              ("Heading 3", 11.5, ACCENT)):
        try:
            st = doc.styles[name]
        except KeyError:
            continue
        st.font.name = "Calibri"; st.font.size = Pt(size)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        if color:
            st.font.color.rgb = color; st.font.bold = True
    for name in ("Body Text", "First Paragraph"):
        try:
            doc.styles[name].paragraph_format.space_after = Pt(6)
        except KeyError:
            pass
    try:
        h1 = doc.styles["Heading 1"].paragraph_format
        h1.space_before = Pt(18); h1.space_after = Pt(6)
    except KeyError:
        pass

    # ---- paragraphs: figures, captions, code
    for p in doc.paragraphs:
        if p.runs and len(p.text) < 45 and all(r.bold for r in p.runs if r.text.strip()):
            p.paragraph_format.keep_with_next = True
        if p._p.xpath(".//pic:pic"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
        elif p.text.startswith("Figure ") and p.runs and p.runs[0].italic:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.font.size = Pt(9); r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
        if p.style.name in ("Source Code", "Verbatim Char"):
            pass
    for shape in doc.inline_shapes:
        max_w = Inches(6.3)
        if shape.width > max_w:
            ratio = max_w / shape.width
            shape.height = int(shape.height * ratio); shape.width = max_w
    for p in doc.paragraphs:
        if p.style.name == "Source Code":
            pPr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:fill"), "F4F4F4"); pPr.append(shd)
            for r in p.runs:
                r.font.name = "Consolas"; r.font.size = Pt(8)

    # ---- tables
    for tbl in doc.tables:
        borders(tbl); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(tbl.rows):
            trPr = row._tr.get_or_add_trPr()
            cs = OxmlElement("w:cantSplit"); trPr.append(cs)
            if i == 0:
                th = OxmlElement("w:tblHeader"); trPr.append(th)
            for cell in row.cells:
                if i == 0:
                    shade(cell, NAVY)
                elif i % 2 == 0:
                    shade(cell, ZEBRA)
                for par in cell.paragraphs:
                    par.paragraph_format.space_after = Pt(1); par.paragraph_format.space_before = Pt(1)
                    for r in par.runs:
                        r.font.size = Pt(9)
                        if i == 0:
                            r.font.bold = True; r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # ---- header / footer
    sec.different_first_page_header_footer = True
    hp = sec.header.paragraphs[0]
    hp.text = "SwiftRoute - Intelligent Courier Planning System  |  Capstone Report"
    hp.runs[0].font.size = Pt(9); hp.runs[0].font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("Page "); r.font.size = Pt(9)
    field(fp, "PAGE")
    r = fp.add_run(" of "); r.font.size = Pt(9)
    field(fp, "NUMPAGES")

    # ---- cover page + contents (inserted before first body paragraph)
    first = doc.paragraphs[0]

    def add(text="", size=11, bold=False, color=None, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=4):
        p = first.insert_paragraph_before()
        p.alignment = align
        p.paragraph_format.space_before = Pt(before); p.paragraph_format.space_after = Pt(after)
        if text:
            r = p.add_run(text); r.font.size = Pt(size); r.font.bold = bold; r.font.name = "Calibri"
            if color:
                r.font.color.rgb = color
        return p

    C = WD_ALIGN_PARAGRAPH.CENTER
    add("", before=90)
    add("SwiftRoute", 40, True, ACCENT, C, 0, 2)
    add("Intelligent Courier Planning System", 20, False, RGBColor(0x44, 0x44, 0x44), C, 0, 18)
    add("Sorting  |  Dynamic Programming  |  Graph Algorithms  |  Approximation", 12, False, RGBColor(0x66, 0x66, 0x66), C, 0, 40)
    add("Capstone Project Report (100 marks)", 15, True, None, C, 0, 36)
    for label, val in (("Submitted by", TITLE["name"]), ("Roll No.", TITLE["roll"]), ("Programme", TITLE["prog"]),
                       ("University", TITLE["uni"]), ("Date", TITLE["date"])):
        p = add("", align=C, after=2)
        a = p.add_run(f"{label}:  "); a.font.size = Pt(12); a.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
        b = p.add_run(val); b.font.size = Pt(12); b.font.bold = True
    add("", before=40)
    add("Source code, datasets, charts and screenshots are provided in the accompanying repository (SwiftRoute.zip).", 9.5,
        False, RGBColor(0x66, 0x66, 0x66), C)
    p = first.insert_paragraph_before(); p.add_run().add_break(WD_BREAK.PAGE)

    add("Contents", 18, True, ACCENT, before=0, after=10)
    for i, t in enumerate(toc, 1):
        add(f"{i}.  {t}", 12, False, None, after=5)
    p = first.insert_paragraph_before(); p.add_run().add_break(WD_BREAK.PAGE)

    doc.core_properties.title = "SwiftRoute - Capstone Report"; doc.core_properties.author = TITLE["name"]
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    sys.exit(main())
