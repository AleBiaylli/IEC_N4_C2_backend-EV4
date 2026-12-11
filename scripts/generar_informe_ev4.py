#!/usr/bin/env python
"""Genera el informe EV4 en Word usando la plantilla académica de INACAP.

El contenido se toma de ``docs/INFORME_EV4.md`` y se vuelca en
``docs/plantillas/Carta-1-60-vert.docx`` conservando la portada, el encabezado,
el pie y el sello institucional de la plantilla.

Uso:
    .venv\\Scripts\\python.exe scripts\\generar_informe_ev4.py

Después de generar el .docx conviene abrirlo en Word y actualizar el índice
(Ctrl+A, F9) para que el campo TOC muestre los números de página definitivos.
"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = ROOT / "docs" / "plantillas" / "Carta-1-60-vert.docx"
DEFAULT_INPUT = ROOT / "docs" / "INFORME_EV4.md"
DEFAULT_OUTPUT = ROOT / "docs" / "INFORME_EV4.docx"

FONT = "Tahoma"
CODE_FONT = "Consolas"
RED = RGBColor(0xEE, 0x00, 0x00)
INK = RGBColor(0x26, 0x26, 0x26)
GRAY = RGBColor(0x59, 0x59, 0x59)
LINK = RGBColor(0x05, 0x63, 0xC1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

USABLE_WIDTH_IN = 7.25
TABLE_HEADER_FILL = "EE0000"
TABLE_ALT_FILL = "F7F7F7"
CODE_FILL = "F7F7F7"

COVER_TITLE = "BuildCorp: gestión de flota y arriendos de equipos de obra"
COVER_SUBTITLE = "Informe técnico — Evaluación N.º 4"
COVER_FIELDS = [
    ("NOMBRE", "Alexander Biaylli Lagos Allilef"),
    ("CARRERA", "Ingeniería en Informática"),
    ("ASIGNATURA", "Programación Backend"),
    ("SECCIÓN", "IEC_N4_C2"),
    ("PROFESOR", "Marcelo Alvarado"),
    ("FECHA", "10 de diciembre de 2026"),
]

INLINE_RE = re.compile(
    r"(\*\*.+?\*\*|`[^`]+`|\*[^*\n]+\*|\[[^\]]+\]\([^)]+\)|<https?://[^>]+>)"
)
LIST_RE = re.compile(r"^(\s*)[-*+] (.*)$")
NUMBERED_RE = re.compile(r"^(\s*)(\d+)\.\s+(.*)$")
TABLE_SEPARATOR_RE = re.compile(r"^:?-{2,}:?$")


# ---------------------------------------------------------------------------
# Utilidades XML
# ---------------------------------------------------------------------------
PPR_ORDER = (
    "w:shd",
    "w:tabs",
    "w:suppressAutoHyphens",
    "w:kinsoku",
    "w:wordWrap",
    "w:overflowPunct",
    "w:topLinePunct",
    "w:autoSpaceDE",
    "w:autoSpaceDN",
    "w:bidi",
    "w:adjustRightInd",
    "w:snapToGrid",
    "w:spacing",
    "w:ind",
    "w:contextualSpacing",
    "w:mirrorIndents",
    "w:suppressOverlap",
    "w:jc",
    "w:textDirection",
    "w:textAlignment",
    "w:textboxTightWrap",
    "w:outlineLvl",
    "w:divId",
    "w:cnfStyle",
    "w:rPr",
    "w:sectPr",
    "w:pPrChange",
)


def _insert_pPr_child(pPr, child, tag):
    """Inserta un hijo de pPr respetando el orden del esquema OOXML."""
    if tag == "w:pBdr":
        successors = PPR_ORDER
    else:
        successors = PPR_ORDER[PPR_ORDER.index(tag) + 1 :]
    pPr.insert_element_before(child, *successors)


def shade_paragraph(paragraph: Paragraph, fill: str) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    if pPr.find(qn("w:shd")) is not None:
        return
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    _insert_pPr_child(pPr, shd, "w:shd")


def left_border(paragraph: Paragraph, color: str = "EE0000", size: int = 18) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    if pPr.find(qn("w:pBdr")) is not None:
        return
    pBdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), str(size))
    left.set(qn("w:space"), "8")
    left.set(qn("w:color"), color)
    pBdr.append(left)
    _insert_pPr_child(pPr, pBdr, "w:pBdr")


def shade_cell(cell, fill: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "CFCFCF")
        borders.append(el)
    tblPr.insert_element_before(
        borders,
        "w:shd",
        "w:tblLayout",
        "w:tblCellMar",
        "w:tblLook",
        "w:tblCaption",
        "w:tblDescription",
        "w:tblPrChange",
    )


def set_table_layout(table, widths_in: list[float]) -> None:
    tbl = table._tbl
    tblPr = tbl.tblPr

    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(USABLE_WIDTH_IN * 1440)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.insert_element_before(
        tblW,
        "w:jc",
        "w:tblCellSpacing",
        "w:tblInd",
        "w:tblBorders",
        "w:shd",
        "w:tblLayout",
        "w:tblCellMar",
        "w:tblLook",
        "w:tblCaption",
        "w:tblDescription",
        "w:tblPrChange",
    )

    for old in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(old)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.insert_element_before(
        layout,
        "w:tblCellMar",
        "w:tblLook",
        "w:tblCaption",
        "w:tblDescription",
        "w:tblPrChange",
    )

    for old in tblPr.findall(qn("w:tblCellMar")):
        tblPr.remove(old)
    margins = OxmlElement("w:tblCellMar")
    for edge, value in (("top", 35), ("left", 85), ("bottom", 35), ("right", 85)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(value))
        el.set(qn("w:type"), "dxa")
        margins.append(el)
    tblPr.insert_element_before(
        margins,
        "w:tblLook",
        "w:tblCaption",
        "w:tblDescription",
        "w:tblPrChange",
    )

    grid = tbl.tblGrid
    for grid_col, width in zip(grid.gridCol_lst, widths_in):
        grid_col.set(qn("w:w"), str(int(width * 1440)))
    for row in table.rows:
        for cell, width in zip(row.cells, widths_in):
            cell.width = Inches(width)


def mark_header_row(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    trPr.append(header)
    cant_split = OxmlElement("w:cantSplit")
    trPr.append(cant_split)


def outline_level(paragraph: Paragraph, level: int) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    outline = OxmlElement("w:outlineLvl")
    outline.set(qn("w:val"), str(level))
    _insert_pPr_child(pPr, outline, "w:outlineLvl")


def set_run_font(run, name: str, size: float, color: RGBColor | None = None) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), name)


# ---------------------------------------------------------------------------
# Texto enriquecido (negritas, código, enlaces)
# ---------------------------------------------------------------------------
def _add_text_run(
    paragraph: Paragraph,
    text: str,
    *,
    size: float,
    color: RGBColor | None = None,
    bold: bool = False,
    italic: bool = False,
    code: bool = False,
) -> None:
    if not text:
        return
    run = paragraph.add_run(text)
    set_run_font(run, CODE_FONT if code else FONT, size, color)
    run.bold = bold or None
    run.italic = italic or None


def _add_hyperlink(paragraph: Paragraph, text: str, url: str, size: float) -> None:
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rFonts.set(qn(attr), FONT)
    rPr.append(rFonts)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rPr.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    rPr.append(underline)
    half_points = OxmlElement("w:sz")
    half_points.set(qn("w:val"), str(int(round(size * 2))))
    rPr.append(half_points)
    run.append(rPr)

    text_el = OxmlElement("w:t")
    text_el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    text_el.text = text
    run.append(text_el)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_rich_text(
    paragraph: Paragraph,
    text: str,
    *,
    size: float = 11,
    color: RGBColor | None = INK,
    bold: bool = False,
    italic: bool = False,
) -> None:
    position = 0
    for match in INLINE_RE.finditer(text):
        if match.start() > position:
            _add_text_run(
                paragraph,
                text[position : match.start()],
                size=size,
                color=color,
                bold=bold,
                italic=italic,
            )
        token = match.group(0)
        if token.startswith("**") and token.endswith("**"):
            _add_text_run(
                paragraph,
                token[2:-2],
                size=size,
                color=color,
                bold=True,
                italic=italic,
            )
        elif token.startswith("`") and token.endswith("`"):
            _add_text_run(
                paragraph,
                token[1:-1],
                size=max(size - 1.0, 7.5),
                color=color,
                bold=bold,
                italic=italic,
                code=True,
            )
        elif token.startswith("*") and token.endswith("*"):
            _add_text_run(
                paragraph,
                token[1:-1],
                size=size,
                color=color,
                bold=bold,
                italic=True,
            )
        elif token.startswith("["):
            label, url = re.match(r"\[([^\]]+)\]\(([^)]+)\)", token).groups()
            if url.startswith(("http://", "https://")):
                _add_hyperlink(paragraph, label, url, size)
            else:
                _add_text_run(
                    paragraph, label, size=size, color=color, bold=True, italic=italic
                )
        elif token.startswith("<http"):
            url = token[1:-1]
            _add_hyperlink(paragraph, url, url, size)
        position = match.end()
    if position < len(text):
        _add_text_run(
            paragraph,
            text[position:],
            size=size,
            color=color,
            bold=bold,
            italic=italic,
        )


# ---------------------------------------------------------------------------
# Construcción del documento
# ---------------------------------------------------------------------------
class ReportBuilder:
    def __init__(self, document: Document, anchor: Paragraph):
        self.doc = document
        self.anchor = anchor
        self.figure_number = 0

    def paragraph(self) -> Paragraph:
        paragraph = self.doc.add_paragraph()
        self.anchor._p.addprevious(paragraph._p)
        return paragraph

    def table(self, rows: int, cols: int):
        table = self.doc.add_table(rows=rows, cols=cols)
        self.anchor._p.addprevious(table._tbl)
        return table

    # -- bloques ---------------------------------------------------------
    def add_cover(self) -> None:
        title = self.doc.paragraphs[1]
        title.style = self.doc.styles["Normal"]
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title.paragraph_format.space_before = Pt(0)
        title.paragraph_format.space_after = Pt(6)
        for run in list(title.runs):
            run._r.getparent().remove(run._r)
        run = title.add_run(COVER_TITLE)
        set_run_font(run, FONT, 20, RED)
        run.bold = True

        subtitle = self.doc.paragraphs[2]
        subtitle.style = self.doc.styles["Normal"]
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        subtitle.paragraph_format.space_before = Pt(0)
        subtitle.paragraph_format.space_after = Pt(0)
        for run in list(subtitle.runs):
            run._r.getparent().remove(run._r)
        run = subtitle.add_run(COVER_SUBTITLE)
        set_run_font(run, FONT, 20, RED)

        fields = self.doc.paragraphs[7]
        fields.style = self.doc.styles["Normal"]
        fields.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fields.paragraph_format.line_spacing = 1.15
        fields.paragraph_format.space_after = Pt(0)
        for run in list(fields.runs):
            run._r.getparent().remove(run._r)
        for index, (label, value) in enumerate(COVER_FIELDS):
            run = fields.add_run(f"{label}: {value}")
            set_run_font(run, FONT, 11, INK)
            if index < len(COVER_FIELDS) - 1:
                run.add_break()

    def add_index_heading(self) -> None:
        paragraph = self.paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.page_break_before = True
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(12)
        run = paragraph.add_run("Índice")
        set_run_font(run, FONT, 18, RED)

    def add_toc(self) -> None:
        paragraph = self.paragraph()
        paragraph.paragraph_format.space_after = Pt(6)
        paragraph.paragraph_format.line_spacing = 1.1

        begin_run = paragraph.add_run()
        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        begin.set(qn("w:dirty"), "true")
        begin_run._r.append(begin)

        instr_run = paragraph.add_run()
        instr = OxmlElement("w:instrText")
        instr.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        instr.text = ' TOC \\o "1-2" \\h \\z \\u '
        instr_run._r.append(instr)

        separator_run = paragraph.add_run()
        separator = OxmlElement("w:fldChar")
        separator.set(qn("w:fldCharType"), "separate")
        separator_run._r.append(separator)

        placeholder = paragraph.add_run(
            "El índice se actualiza automáticamente al abrir el documento en Word "
            "(Ctrl+A y F9)."
        )
        set_run_font(placeholder, FONT, 9, GRAY)
        placeholder.italic = True

        end_run = paragraph.add_run()
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        end_run._r.append(end)

    def add_note(self, text: str) -> None:
        paragraph = self.paragraph()
        left_border(paragraph, "EE0000", 18)
        shade_paragraph(paragraph, "FDF2F2")
        paragraph.paragraph_format.left_indent = Inches(0.18)
        paragraph.paragraph_format.right_indent = Inches(0.08)
        paragraph.paragraph_format.space_before = Pt(10)
        paragraph.paragraph_format.space_after = Pt(8)
        paragraph.paragraph_format.line_spacing = 1.1
        add_rich_text(paragraph, text, size=9.5, color=GRAY, italic=True)

    def add_heading(self, text: str, level: int) -> None:
        paragraph = self.paragraph()
        paragraph.paragraph_format.keep_with_next = True
        paragraph.paragraph_format.keep_together = True
        paragraph.paragraph_format.space_before = Pt(0 if level == 1 else 12)
        paragraph.paragraph_format.space_after = Pt(12 if level == 1 else 6)
        paragraph.paragraph_format.line_spacing = 1.0

        if level == 1:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.page_break_before = True
            size, color, bold = 18, RED, False
            outline_level(paragraph, 0)
        elif level == 2:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            size, color, bold = 14, RED, False
            outline_level(paragraph, 1)
        else:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            size, color, bold = 12, RED, True
            outline_level(paragraph, 2)

        run = paragraph.add_run(text)
        set_run_font(run, FONT, size, color)
        run.bold = bold or None

    def add_body(self, text: str) -> None:
        paragraph = self.paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(6)
        paragraph.paragraph_format.line_spacing = 1.15
        add_rich_text(paragraph, text, size=11, color=INK)

    def add_bullet(self, text: str, marker: str = "•") -> None:
        paragraph = self.paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph.paragraph_format.left_indent = Inches(0.32)
        paragraph.paragraph_format.first_line_indent = Inches(-0.2)
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.line_spacing = 1.12
        run = paragraph.add_run(f"{marker}  ")
        set_run_font(run, FONT, 11, RED)
        add_rich_text(paragraph, text, size=11, color=INK)

    def add_numbered(self, number: str, text: str) -> None:
        paragraph = self.paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph.paragraph_format.left_indent = Inches(0.38)
        paragraph.paragraph_format.first_line_indent = Inches(-0.26)
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.line_spacing = 1.12
        run = paragraph.add_run(f"{number}.\t")
        set_run_font(run, FONT, 11, RED)
        add_rich_text(paragraph, text, size=11, color=INK)

    def add_quote(self, text: str) -> None:
        paragraph = self.paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        left_border(paragraph, "EE0000", 18)
        shade_paragraph(paragraph, "FDF2F2")
        paragraph.paragraph_format.left_indent = Inches(0.18)
        paragraph.paragraph_format.right_indent = Inches(0.08)
        paragraph.paragraph_format.space_before = Pt(4)
        paragraph.paragraph_format.space_after = Pt(8)
        paragraph.paragraph_format.line_spacing = 1.1
        add_rich_text(paragraph, text, size=10, color=GRAY, italic=True)

    def add_code(self, lines: list[str], language: str = "") -> None:
        if language == "mermaid":
            self._add_mermaid_as_text()
            return
        text = "\n".join(lines).rstrip("\n")
        if not text.strip():
            return
        longest = max((len(line) for line in lines), default=0)
        size = 8.5
        if longest > 120:
            size = 7.4
        elif longest > 95:
            size = 8.0

        paragraph = self.paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        left_border(paragraph, "EE0000", 18)
        shade_paragraph(paragraph, CODE_FILL)
        paragraph.paragraph_format.left_indent = Inches(0.1)
        paragraph.paragraph_format.right_indent = Inches(0.04)
        paragraph.paragraph_format.space_before = Pt(4)
        paragraph.paragraph_format.space_after = Pt(8)
        paragraph.paragraph_format.line_spacing = 1.0
        if len(lines) <= 38:
            paragraph.paragraph_format.keep_together = True

        for index, line in enumerate(lines):
            run = paragraph.add_run(line)
            set_run_font(run, CODE_FONT, size, RGBColor(0x1F, 0x1F, 0x1F))
            if index < len(lines) - 1:
                run.add_break()

    def _add_mermaid_as_text(self) -> None:
        self.figure_number += 1
        caption = self.paragraph()
        caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption.paragraph_format.space_before = Pt(2)
        caption.paragraph_format.space_after = Pt(4)
        run = caption.add_run(
            f"Figura {self.figure_number}. Esquema lógico de la arquitectura BuildCorp EV4"
        )
        set_run_font(run, FONT, 9, GRAY)
        run.italic = True

        diagram = [
            "Usuario / navegador",
            "   |  HTTPS",
            "   +--> CloudFront + OAC --> S3 (SSE, Block Public Access)",
            "   +--> API Gateway (2 req/s, burst 5) --> EC2 Backend",
            "                                             |",
            "                                             +--> Amazon RDS PostgreSQL (TLS 5432, cifrado)",
            "                                             +--> S3 (IAM Role)",
            "                                             +--> CloudWatch (alarma CPU + SNS)",
            "EC2 Frontend (Nginx / portal) --> EC2 Backend",
            "SonarQube (SAST)  - - - -> EC2 Backend",
            "OWASP ZAP (DAST)  - - - -> API Gateway",
        ]
        paragraph = self.paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        shade_paragraph(paragraph, "F7F7F7")
        paragraph.paragraph_format.left_indent = Inches(0.1)
        paragraph.paragraph_format.space_before = Pt(2)
        paragraph.paragraph_format.space_after = Pt(10)
        paragraph.paragraph_format.line_spacing = 1.0
        for index, line in enumerate(diagram):
            run = paragraph.add_run(line)
            set_run_font(run, CODE_FONT, 8.2, RGBColor(0x1F, 0x1F, 0x1F))
            if index < len(diagram) - 1:
                run.add_break()

    def add_table(self, rows: list[list[str]]) -> None:
        if not rows:
            return
        columns = max(len(row) for row in rows)
        normalized = [row + [""] * (columns - len(row)) for row in rows]
        weights = []
        for col in range(columns):
            longest = max(len(_plain(cell)) for cell in (row[col] for row in normalized))
            weights.append(max(6.0, math.sqrt(min(longest, 80))))
        total = sum(weights)
        widths = [max(0.72, USABLE_WIDTH_IN * weight / total) for weight in weights]
        # Ajuste fino si se superó el ancho útil.
        while sum(widths) > USABLE_WIDTH_IN:
            index = widths.index(max(widths))
            widths[index] -= 0.02
            widths = [max(0.72, width) for width in widths]
        delta = USABLE_WIDTH_IN - sum(widths)
        if delta > 0:
            index = widths.index(max(widths))
            widths[index] += delta

        table = self.table(rows=len(normalized), cols=columns)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        set_table_borders(table)
        set_table_layout(table, widths)

        font_size = 9.0 if columns <= 3 else 8.6
        for row_index, cells in enumerate(normalized):
            row = table.rows[row_index]
            if row_index == 0:
                mark_header_row(row)
            for col_index, text in enumerate(cells):
                cell = row.cells[col_index]
                cell.width = Inches(widths[col_index])
                if row_index == 0:
                    shade_cell(cell, TABLE_HEADER_FILL)
                elif row_index % 2 == 0:
                    shade_cell(cell, TABLE_ALT_FILL)
                else:
                    shade_cell(cell, "FFFFFF")

                paragraph = cell.paragraphs[0]
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.0

                clean = _plain(text).strip()
                if row_index == 0:
                    run = paragraph.add_run(clean)
                    set_run_font(run, FONT, font_size, WHITE)
                    run.bold = True
                else:
                    add_rich_text(paragraph, text.strip(), size=font_size, color=INK)

        # Un poco de aire después de la tabla.
        spacer = self.paragraph()
        spacer.paragraph_format.space_before = Pt(0)
        spacer.paragraph_format.space_after = Pt(0)
        spacer.paragraph_format.line_spacing = 1.0
        run = spacer.add_run("")
        set_run_font(run, FONT, 4)


def _plain(text: str) -> str:
    """Quita el marcado inline para calcular anchos o escribir encabezados."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"<https?://[^>]+>", "URL", text)
    return text.replace("**", "").replace("`", "").replace("*", "")


def split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_list_start(line: str) -> bool:
    return bool(LIST_RE.match(line) or NUMBERED_RE.match(line))


def is_block_start(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if stripped.startswith(("```", "#", "|", ">", "---")):
        return True
    return is_list_start(line)


def collect_paragraph(lines: list[str], index: int) -> tuple[str, int]:
    parts: list[str] = []
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            break
        if is_block_start(line):
            break
        parts.append(line.strip())
        index += 1
    return " ".join(parts), index


def collect_list(lines: list[str], index: int, numbered: bool) -> tuple[list[tuple[str, str]], int]:
    items: list[tuple[str, str]] = []
    regex = NUMBERED_RE if numbered else LIST_RE
    while index < len(lines):
        line = lines[index]
        match = regex.match(line)
        if match:
            if numbered:
                items.append((match.group(2), match.group(3).strip()))
            else:
                items.append(("", match.group(2).strip()))
            index += 1
            continue
        if not line.strip():
            lookahead = index + 1
            while lookahead < len(lines) and not lines[lookahead].strip():
                lookahead += 1
            if lookahead < len(lines) and regex.match(lines[lookahead]):
                index = lookahead
                continue
            break
        if line.startswith(("  ", "\t")) and items:
            number, text = items[-1]
            items[-1] = (number, f"{text} {line.strip()}")
            index += 1
            continue
        break
    return items, index


def collect_table(lines: list[str], index: int) -> tuple[list[list[str]], int]:
    rows: list[list[str]] = []
    while index < len(lines):
        line = lines[index]
        if not line.strip().startswith("|"):
            break
        cells = split_table_row(line)
        if not all(TABLE_SEPARATOR_RE.match(cell) for cell in cells):
            rows.append(cells)
        index += 1
    return rows, index


def normalize_heading(text: str, level: int) -> str:
    text = text.strip()
    if level == 1:
        return re.sub(r"^(\d+)\.\s+", r"\1 ", text)
    if level == 2:
        return re.sub(r"^(\d+\.\d+)\.\s+", r"\1 ", text)
    return text


def build(template: Path, source: Path, output: Path) -> None:
    document = Document(str(template))
    lines = source.read_text(encoding="utf-8").splitlines()

    # Conservar portada (párrafos 0..22) y sello institucional (párrafo 64).
    paragraphs = list(document.paragraphs)
    anchor = paragraphs[64]
    for paragraph in paragraphs[23:64] + paragraphs[65:]:
        paragraph._p.getparent().remove(paragraph._p)

    builder = ReportBuilder(document, anchor)
    builder.add_cover()

    # Nota de apoyo tomada del bloque inicial del Markdown.
    preamble_note = ""
    for line in lines[:36]:
        if line.startswith(">"):
            preamble_note = f"{preamble_note} {line.lstrip('>').strip()}".strip()

    builder.add_index_heading()
    builder.add_toc()
    if preamble_note:
        builder.add_note(preamble_note)

    index = 0
    skip_index_section = False
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        if not stripped:
            index += 1
            continue

        if stripped.startswith("```"):
            language = stripped.strip("`").strip().lower()
            index += 1
            code_lines: list[str] = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index].rstrip())
                index += 1
            if index < len(lines):
                index += 1
            if not skip_index_section:
                builder.add_code(code_lines, language)
            continue

        if stripped.startswith("# "):
            index += 1
            continue

        if stripped.startswith("## "):
            text = stripped[3:].strip()
            skip_index_section = text.lower().startswith("índice") or text.lower().startswith("indice")
            if not skip_index_section:
                builder.add_heading(normalize_heading(text, 1), 1)
            index += 1
            continue

        if stripped.startswith("### "):
            text = stripped[4:].strip()
            if not skip_index_section:
                builder.add_heading(normalize_heading(text, 2), 2)
            index += 1
            continue

        if stripped.startswith("#### "):
            text = stripped[5:].strip()
            if not skip_index_section:
                builder.add_heading(normalize_heading(text, 3), 3)
            index += 1
            continue

        if skip_index_section:
            index += 1
            continue

        if stripped.startswith("|"):
            rows, index = collect_table(lines, index)
            builder.add_table(rows)
            continue

        if stripped.startswith(">"):
            quote_lines = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                quote_lines.append(lines[index].strip().lstrip(">").strip())
                index += 1
            builder.add_quote(" ".join(quote_lines))
            continue

        if stripped == "---":
            index += 1
            continue

        if LIST_RE.match(line):
            items, index = collect_list(lines, index, numbered=False)
            for _, item in items:
                builder.add_bullet(item)
            continue

        if NUMBERED_RE.match(line):
            items, index = collect_list(lines, index, numbered=True)
            for number, item in items:
                builder.add_numbered(number, item)
            continue

        text, new_index = collect_paragraph(lines, index)
        if new_index == index:
            index += 1
            continue
        builder.add_body(text)
        index = new_index

    # El sello institucional cierra el documento en su propia página.
    anchor.alignment = WD_ALIGN_PARAGRAPH.CENTER
    anchor.paragraph_format.page_break_before = True
    anchor.paragraph_format.space_before = Pt(0)

    # Metadatos del documento.
    props = document.core_properties
    props.title = "BuildCorp — Informe técnico Evaluación N.º 4"
    props.subject = "Programación Backend — API RESTful, AWS, integración y seguridad"
    props.author = "Alexander Biaylli Lagos Allilef"
    props.keywords = "Django, DRF, JWT, AWS, RDS, S3, CloudWatch, EV4"
    props.comments = "Generado a partir de docs/INFORME_EV4.md y la plantilla Carta-1-60-vert.docx"

    # Forzar la actualización de campos (índice) al abrir en Word.
    settings = document.settings.element
    if settings.find(qn("w:updateFields")) is None:
        update = OxmlElement("w:updateFields")
        update.set(qn("w:val"), "true")
        settings.append(update)

    output.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(output))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plantilla", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--entrada", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--salida", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    build(args.plantilla, args.entrada, args.salida)
    print(f"Informe generado: {args.salida}")


if __name__ == "__main__":
    main()
