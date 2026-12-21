# -*- coding: utf-8 -*-
"""Сборка пояснительной записки в формате DOCX.

Запуск:
    python docs/build_pz.py --out docs/ПЗ.docx
    python docs/build_pz.py --out docs/ПЗ.docx --pages docs/toc_pages.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import (WD_ALIGN_PARAGRAPH, WD_LINE_SPACING,
                            WD_TAB_ALIGNMENT, WD_TAB_LEADER)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DIAGRAMS = DOCS / "diagrams"
SCREENSHOTS = DOCS / "screenshots"
sys.path.insert(0, str(ROOT))

import pz_content_1  # noqa: E402
import pz_content_2  # noqa: E402
import pz_content_3  # noqa: E402
import pz_content_4  # noqa: E402
import pz_content_5  # noqa: E402

BLOCKS = (pz_content_1.BLOCKS + pz_content_2.BLOCKS +
          pz_content_3.BLOCKS + pz_content_4.BLOCKS +
          pz_content_5.BLOCKS)

TITLE = "АРМ инспектора по опасным грузам"
CODE = "КП.ИИ-28.240163-03 81-00"
STUDENT = "Шумский Игорь Николаевич"
TEACHER = "Якимук А.В."
YEAR = "2026"

FONT = "Times New Roman"
CODE_FONT = "Courier New"
BODY_SIZE = 13
TABLE_SIZE = 11
CAPTION_SIZE = 12


# ---------------------------------------------------------------------------
# Служебные функции
# ---------------------------------------------------------------------------
def set_run_font(run, name: str = FONT, size: int = BODY_SIZE, bold: bool = False,
                 italic: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:cs"), name)


def set_style_font(style, name: str, size: int, bold: bool = False) -> None:
    style.font.name = name
    style.font.size = Pt(size)
    style.font.bold = bold
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:cs"), name)
    lang = rpr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rpr.append(lang)
    lang.set(qn("w:val"), "ru-RU")
    lang.set(qn("w:eastAsia"), "ru-RU")
    lang.set(qn("w:bidi"), "ar-SA")


def add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "2"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)
    set_run_font(run, FONT, 12)


def set_cell_margins(table) -> None:
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, width in (("top", 20), ("left", 70), ("bottom", 20), ("right", 70)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(width))
        element.set(qn("w:type"), "dxa")
        mar.append(element)
    tbl_pr.append(mar)


def set_table_width(table, width_cm: float) -> None:
    tbl_pr = table._tbl.tblPr
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), str(int(width_cm * 567)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_w)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def suppress_hyphenation(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    sh = OxmlElement("w:suppressAutoHyphens")
    p_pr.append(sh)


def keep_table_together(table) -> None:
    rows = table.rows
    for idx, row in enumerate(rows):
        tr_pr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        tr_pr.append(cant)
        if idx < len(rows) - 1:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_with_next = True


def replace_bad_chars(doc) -> None:
    replacements = {
        "\u2014": "-", "\u2013": "-", "\u2192": "-", "\u2190": "-",
        "\u2191": "-", "\u2193": "-", "\u21d2": "-", "\u2026": "...",
        "\u00a0": " ",
    }

    def clean(text: str) -> str:
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text

    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            if run._r.find(qn("w:fldChar")) is not None:
                continue
            if run._r.find(qn("w:instrText")) is not None:
                continue
            if run.text:
                run.text = clean(run.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        if run._r.find(qn("w:fldChar")) is not None:
                            continue
                        if run.text:
                            run.text = clean(run.text)
    for section in doc.sections:
        for part in (section.footer, section.header):
            for paragraph in part.paragraphs:
                for run in paragraph.runs:
                    if run._r.find(qn("w:fldChar")) is not None:
                        continue
                    if run._r.find(qn("w:instrText")) is not None:
                        continue
                    if run.text:
                        run.text = clean(run.text)


# ---------------------------------------------------------------------------
# Документ
# ---------------------------------------------------------------------------
class PzBuilder:
    def __init__(self, toc_pages: dict[str, int] | None = None,
                 total_pages: int | str = "00"):
        self.toc_pages = toc_pages or {}
        self.total_pages = total_pages
        self.doc = Document()
        self.at_page_start = True
        self._body_started = False
        self.setup_styles()
        self.setup_section(self.doc.sections[0])
        self.build_title()
        self.build_toc_section()
        self.build_body()

    # --- настройки -----------------------------------------------------
    def setup_styles(self) -> None:
        styles = self.doc.styles
        normal = styles["Normal"]
        set_style_font(normal, FONT, BODY_SIZE)
        normal.font.color.rgb = RGBColor(0, 0, 0)
        pf = normal.paragraph_format
        pf.line_spacing = 1.2
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.first_line_indent = Cm(1.5)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        h1 = styles["Heading 1"]
        set_style_font(h1, FONT, BODY_SIZE, bold=True)
        h1.font.color.rgb = RGBColor(0, 0, 0)
        h1.paragraph_format.line_spacing = 1.2
        h1.paragraph_format.space_before = Pt(0)
        h1.paragraph_format.space_after = Pt(26)
        h1.paragraph_format.first_line_indent = Cm(1.5)
        h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h1.paragraph_format.keep_with_next = True

        for name in ("Heading 2", "Heading 3"):
            style = styles[name]
            set_style_font(style, FONT, BODY_SIZE, bold=True)
            style.font.color.rgb = RGBColor(0, 0, 0)
            style.paragraph_format.line_spacing = 1.2
            style.paragraph_format.space_before = Pt(39)
            style.paragraph_format.space_after = Pt(39)
            style.paragraph_format.first_line_indent = Cm(1.5)
            style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            style.paragraph_format.keep_with_next = True

        # Автоперенос
        settings = self.doc.settings.element
        auto = OxmlElement("w:autoHyphenation")
        auto.set(qn("w:val"), "true")
        settings.append(auto)
        zone = OxmlElement("w:hyphenationZone")
        zone.set(qn("w:val"), "357")
        settings.append(zone)
        no_caps = OxmlElement("w:doNotHyphenateCaps")
        no_caps.set(qn("w:val"), "false")
        settings.append(no_caps)

        # Язык документа
        lang = OxmlElement("w:themeFontLang")
        lang.set(qn("w:val"), "ru-RU")
        settings.append(lang)

    @staticmethod
    def setup_section(section) -> None:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(1.5)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.header_distance = Cm(1.0)
        section.footer_distance = Cm(1.0)

    def add_page_number_footer(self, section) -> None:
        section.footer.is_linked_to_previous = False
        footer = section.footer
        paragraph = footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        add_page_field(paragraph)

    # --- титульный лист -------------------------------------------------
    def title_paragraph(self, text: str, size: int = 14, bold: bool = False,
                        space_after: int = 0, align=WD_ALIGN_PARAGRAPH.CENTER):
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = align
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(space_after)
        run = paragraph.add_run(text)
        set_run_font(run, FONT, size, bold)
        run.font.color.rgb = RGBColor(0, 0, 0)
        suppress_hyphenation(paragraph)
        return paragraph

    def build_title(self) -> None:
        self.title_paragraph("МИНИСТЕРСТВО ОБРАЗОВАНИЯ РЕСПУБЛИКИ БЕЛАРУСЬ",
                             size=13, bold=True)
        self.title_paragraph("УЧРЕЖДЕНИЕ ОБРАЗОВАНИЯ", size=13)
        self.title_paragraph("«БРЕСТСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ»",
                             size=15, bold=True, space_after=12)
        self.title_paragraph("Кафедра «Интеллектуальные информационные технологии»",
                             size=13)
        for _ in range(5):
            self.title_paragraph("", size=12)
        self.title_paragraph("ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", size=18, bold=True,
                             space_after=4)
        self.title_paragraph("К КУРСОВОМУ ПРОЕКТУ ПО ДИСЦИПЛИНЕ", size=13,
                             space_after=2)
        self.title_paragraph("«Проектирование баз данных»", size=13,
                             space_after=14)
        self.title_paragraph("Тема: «" + TITLE + "»", size=14, bold=True,
                             space_after=14)
        self.title_paragraph(CODE, size=13, space_after=6)
        self.title_paragraph(f"Листов: {self.total_pages}", size=12,
                             space_after=24)
        for text in ("Выполнил:", "студент 3-го курса,", "ФЭИС,",
                     "группы ИИ-28,", STUDENT, "", "Проверил:", TEACHER):
            paragraph = self.doc.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.left_indent = Cm(8.5)
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(text)
            set_run_font(run, FONT, 13)
        for _ in range(4):
            self.title_paragraph("", size=12)
        self.title_paragraph(f"Брест {YEAR}", size=13)
        self.at_page_start = False

    # --- содержание -----------------------------------------------------
    def build_toc_section(self) -> None:
        section = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self.setup_section(section)
        self.add_page_number_footer(section)
        pg = OxmlElement("w:pgNumType")
        pg.set(qn("w:start"), "2")
        section._sectPr.append(pg)

        heading = self.doc.add_paragraph()
        heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        heading.paragraph_format.first_line_indent = Cm(0)
        heading.paragraph_format.space_before = Pt(0)
        heading.paragraph_format.space_after = Pt(18)
        run = heading.add_run("СОДЕРЖАНИЕ")
        set_run_font(run, FONT, 14, bold=True)
        run.font.color.rgb = RGBColor(0, 0, 0)
        suppress_hyphenation(heading)

        for kind, text in self.toc_entries():
            paragraph = self.doc.add_paragraph()
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.paragraph_format.left_indent = Cm(0 if kind == "h1" else 0.75)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(2 if kind == "h1" else 0)
            paragraph.paragraph_format.tab_stops.add_tab_stop(
                Cm(16.5), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            run = paragraph.add_run(text)
            set_run_font(run, FONT, 11, bold=(kind == "h1"))
            run.add_tab()
            page = self.toc_pages.get(text, "00")
            run2 = paragraph.add_run(str(page))
            set_run_font(run2, FONT, 11, bold=(kind == "h1"))
            suppress_hyphenation(paragraph)
        self.at_page_start = False

    def toc_entries(self):
        for kind, text in self._iter_headings():
            yield kind, text

    def _iter_headings(self):
        for block in BLOCKS:
            if block[0] in ("h1", "h2"):
                yield block[0], block[1]

    # --- тело -----------------------------------------------------------
    def build_body(self) -> None:
        previous_was_heading = False
        for block in BLOCKS:
            kind = block[0]
            if kind == "h1":
                self.add_heading(block[1], 1, previous_was_heading)
                previous_was_heading = True
            elif kind == "h2":
                self.add_heading(block[1], 2, previous_was_heading)
                previous_was_heading = True
            elif kind == "h3":
                self.add_heading(block[1], 3, previous_was_heading)
                previous_was_heading = True
            elif kind == "p":
                self.add_paragraph(block[1])
                previous_was_heading = False
            elif kind == "bullets":
                for item in block[1]:
                    self.add_list_item("- " + item)
                previous_was_heading = False
            elif kind == "numbers":
                for idx, item in enumerate(block[1], start=1):
                    self.add_list_item(f"{idx}) " + item)
                previous_was_heading = False
            elif kind == "table":
                self.add_table(block[1], block[2], block[3], block[4], block[5],
                               block[6] if len(block) > 6 else 10)
                previous_was_heading = False
            elif kind == "figure":
                self.add_figure(block[1], block[2], block[3], block[4])
                previous_was_heading = False
            elif kind == "landscape_figure":
                self.add_landscape_figure(block[1], block[2], block[3], block[4])
                previous_was_heading = False
            elif kind == "code":
                self.add_code(block[1])
                previous_was_heading = False
            elif kind == "formula":
                self.add_formula(block[1], block[2])
                previous_was_heading = False

    def add_heading(self, text: str, level: int, previous_heading: bool) -> None:
        if level > 1:
            text = text[:1].upper() + text[1:] if text else text
        paragraph = self.doc.add_paragraph(style=f"Heading {level}")
        paragraph.paragraph_format.first_line_indent = Cm(1.5)
        paragraph.paragraph_format.line_spacing = 1.2
        if level == 1:
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(26)
            if not self.at_page_start:
                paragraph.paragraph_format.page_break_before = True
        else:
            paragraph.paragraph_format.space_before = Pt(0 if previous_heading else 39)
            paragraph.paragraph_format.space_after = Pt(39)
            paragraph.paragraph_format.page_break_before = False
        run = paragraph.add_run(text)
        set_run_font(run, FONT, BODY_SIZE, bold=True)
        run.font.color.rgb = RGBColor(0, 0, 0)
        suppress_hyphenation(paragraph)
        if level == 1 and text == "ВВЕДЕНИЕ" and not self._body_started:
            p = paragraph._p
            start = OxmlElement("w:bookmarkStart")
            start.set(qn("w:id"), "100")
            start.set(qn("w:name"), "BODY_START")
            end = OxmlElement("w:bookmarkEnd")
            end.set(qn("w:id"), "100")
            p.insert(1 if p.pPr is not None else 0, start)
            p.append(end)
            self._body_started = True
        self.at_page_start = False

    def add_paragraph(self, text: str) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(1.5)
        paragraph.paragraph_format.line_spacing = 1.2
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = paragraph.add_run(text)
        set_run_font(run, FONT, BODY_SIZE)
        self.at_page_start = False

    def add_list_item(self, text: str) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(1.5)
        paragraph.paragraph_format.left_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.2
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = paragraph.add_run(text)
        set_run_font(run, FONT, BODY_SIZE)
        self.at_page_start = False

    def add_code(self, text: str) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.left_indent = Cm(1.5)
        paragraph.paragraph_format.line_spacing = 1.2
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        suppress_hyphenation(paragraph)
        lines = text.split("\n")
        for idx, line in enumerate(lines):
            run = paragraph.add_run(line)
            set_run_font(run, CODE_FONT, BODY_SIZE)
            if idx < len(lines) - 1:
                run.add_break()
        self.at_page_start = False

    def add_formula(self, text: str, number: str) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.left_indent = Cm(1.5)
        paragraph.paragraph_format.line_spacing = 1.2
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.paragraph_format.space_after = Pt(6)
        paragraph.paragraph_format.tab_stops.add_tab_stop(
            Cm(16.5), WD_TAB_ALIGNMENT.RIGHT)
        run = paragraph.add_run(text)
        set_run_font(run, FONT, BODY_SIZE)
        run.add_tab()
        run2 = paragraph.add_run(f"({number})")
        set_run_font(run2, FONT, BODY_SIZE)
        self.at_page_start = False

    def add_empty_line(self, size: int = 11) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run("")
        set_run_font(run, FONT, size)

    def add_caption(self, text: str, bold: bool = True,
                    keep_with_next: bool = False) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.keep_with_next = keep_with_next
        run = paragraph.add_run(text)
        set_run_font(run, FONT, CAPTION_SIZE, bold=bold)
        suppress_hyphenation(paragraph)

    def add_table(self, number: str, title: str, headers: list[str],
                  rows: list[list[str]], widths: list[float],
                  chunk_size: int = 10) -> None:
        chunks = [rows[i:i + chunk_size] for i in range(0, len(rows), chunk_size)]
        for idx, chunk in enumerate(chunks):
            self.add_empty_line()
            if idx == 0:
                self.add_caption(f"Таблица {number} - {title}",
                                 keep_with_next=True)
            else:
                self.add_caption(f"Продолжение таблицы {number}",
                                 keep_with_next=True)
            self._add_table_grid(headers, chunk, widths)
            self.add_empty_line()

    def _add_table_grid(self, headers: list[str], rows: list[list[str]],
                        widths: list[float]) -> None:
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        set_table_width(table, 16.5)
        set_cell_margins(table)
        total = sum(widths) or 16.5
        scaled = [w * 16.5 / total for w in widths]
        header_cells = table.rows[0].cells
        for idx, (header, width) in enumerate(zip(headers, scaled)):
            cell = header_cells[idx]
            cell.width = Cm(width)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(header)
            set_run_font(run, FONT, TABLE_SIZE, bold=True)
            shade_cell(cell, "E8EEF3")
        for row_data in rows:
            row = table.add_row()
            for idx, value in enumerate(row_data):
                cell = row.cells[idx]
                cell.width = Cm(scaled[idx])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                paragraph = cell.paragraphs[0]
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
                paragraph.paragraph_format.first_line_indent = Cm(0)
                paragraph.paragraph_format.line_spacing = 1.0
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
                text = str(value).strip() if value is not None else ""
                if not text:
                    text = "-"
                run = paragraph.add_run(text)
                set_run_font(run, FONT, TABLE_SIZE)
        keep_table_together(table)

    def add_figure(self, filename: str, number: str, title: str,
                   width_cm: float) -> None:
        path = DIAGRAMS / filename if (DIAGRAMS / filename).exists() else SCREENSHOTS / filename
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.keep_with_next = True
        run = paragraph.add_run()
        run.add_picture(str(path), width=Cm(width_cm))
        self.add_caption(f"Рисунок {number} - {title}", bold=False)
        self.at_page_start = False

    def add_landscape_figure(self, filename: str, number: str, title: str,
                             width_cm: float) -> None:
        landscape = self.doc.add_section(WD_SECTION.NEW_PAGE)
        landscape.orientation = WD_ORIENT.LANDSCAPE
        landscape.page_width = Cm(29.7)
        landscape.page_height = Cm(21.0)
        landscape.left_margin = Cm(2.0)
        landscape.right_margin = Cm(2.0)
        landscape.top_margin = Cm(2.0)
        landscape.bottom_margin = Cm(2.0)
        landscape.footer.is_linked_to_previous = True
        self.add_figure(filename, number, title, width_cm)

        portrait = self.doc.add_section(WD_SECTION.NEW_PAGE)
        portrait.orientation = WD_ORIENT.PORTRAIT
        portrait.page_width = Cm(21.0)
        portrait.page_height = Cm(29.7)
        portrait.left_margin = Cm(3.0)
        portrait.right_margin = Cm(1.5)
        portrait.top_margin = Cm(2.0)
        portrait.bottom_margin = Cm(2.0)
        portrait.footer.is_linked_to_previous = True
        self.at_page_start = True


def build(out_path: Path, toc_pages: dict[str, int] | None = None,
          total_pages: int | str = "00") -> Path:
    builder = PzBuilder(toc_pages=toc_pages, total_pages=total_pages)
    doc = builder.doc
    replace_bad_chars(doc)
    doc.core_properties.title = TITLE
    doc.core_properties.author = STUDENT
    doc.core_properties.subject = "Курсовой проект по дисциплине «Проектирование баз данных»"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(DOCS / "ПЗ_АРМ_инспектора_по_опасным_грузам.docx"))
    parser.add_argument("--pages", default="")
    parser.add_argument("--total", default="00")
    args = parser.parse_args()
    pages = {}
    if args.pages and Path(args.pages).exists():
        pages = json.loads(Path(args.pages).read_text(encoding="utf-8"))
    out = build(Path(args.out), pages, args.total)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
