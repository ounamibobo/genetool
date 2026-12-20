# -*- coding: utf-8 -*-
"""轻量 Markdown -> docx 转换（标题/加粗/列表/表格/代码块/数学块），就地生成同名 .docx。"""
import re
import sys
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn


def style_run(r, size=12, bold=False, font_cn="宋体", mono=False):
    r.font.name = "Consolas" if mono else "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font_cn)
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = RGBColor(0, 0, 0)


def add_para(doc, text, indent=False, size=12, bold=False, mono=False, font_cn="宋体"):
    p = doc.add_paragraph()
    # 处理 **加粗** 与 `代码` 行内标记
    for tok in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            style_run(p.add_run(tok[2:-2]), size=size, bold=True, mono=mono, font_cn=font_cn)
        elif tok.startswith("`") and tok.endswith("`"):
            style_run(p.add_run(tok[1:-1]), size=size, bold=bold, mono=True)
        else:
            style_run(p.add_run(tok), size=size, bold=bold, mono=mono, font_cn=font_cn)
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.4
    return p


def flush_table(doc, rows):
    if not rows:
        return
    ncol = max(len(r) for r in rows)
    t = doc.add_table(rows=len(rows), cols=ncol)
    t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j in range(ncol):
            cell_text = row[j] if j < len(row) else ""
            c = t.cell(i, j)
            c.text = ""
            style_run(c.paragraphs[0].add_run(cell_text), size=10.5, bold=(i == 0))
    doc.add_paragraph()


def convert(md_path):
    with open(md_path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    i = 0
    table_rows = []
    in_code = False
    in_math = False
    while i < len(lines):
        line = lines[i]

        if line.strip().startswith("```"):
            if table_rows:
                flush_table(doc, table_rows); table_rows = []
            in_code = not in_code
            i += 1
            continue
        if in_code:
            add_para(doc, line if line else " ", size=10, mono=True)
            i += 1
            continue

        if line.strip() == "$$":
            in_math = not in_math
            i += 1
            continue
        if in_math:
            add_para(doc, line, size=11, mono=True)
            i += 1
            continue

        # 表格行
        if line.strip().startswith("|") and line.strip().endswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):  # 分隔行
                i += 1
                continue
            table_rows.append(cells)
            i += 1
            continue
        elif table_rows:
            flush_table(doc, table_rows)
            table_rows = []

        s = line.strip()
        if not s or s == "---":
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", s)
        if m:
            level = len(m.group(1))
            add_para(doc, m.group(2), size={1: 16, 2: 14, 3: 13, 4: 12}[level],
                     bold=True, font_cn="黑体")
        elif s.startswith(">"):
            add_para(doc, s.lstrip("> "), size=10.5)
        elif re.match(r"^[-*]\s+", s):
            add_para(doc, "· " + re.sub(r"^[-*]\s+", "", s))
        else:
            add_para(doc, s, indent=not re.match(r"^\d+\.", s))
        i += 1

    if table_rows:
        flush_table(doc, table_rows)

    out = md_path[:-3] + ".docx"
    doc.save(out)
    return out


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print("saved:", convert(path))
