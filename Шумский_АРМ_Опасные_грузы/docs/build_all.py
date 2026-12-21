# -*- coding: utf-8 -*-
"""Двухпроходная сборка ПЗ: содержание, номера страниц, PDF."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import win32com.client as win32

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
sys.path.insert(0, str(DOCS))

import build_pz  # noqa: E402


def open_word():
    word = win32.gencache.EnsureDispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    return word


def analyze(word, path: Path):
    doc = word.Documents.Open(str(path))
    try:
        doc.Fields.Update()
        for i in range(1, doc.Sections.Count + 1):
            section = doc.Sections(i)
            for j in range(1, 4):
                try:
                    section.Footers(j).Range.Fields.Update()
                except Exception:
                    pass
        doc.Repaginate()
        pages = int(doc.ComputeStatistics(2))
        toc = {}
        try:
            start = int(doc.Bookmarks("BODY_START").Range.Start)
        except Exception:
            start = 0
        headings = [block[1] for block in build_pz.BLOCKS
                    if block[0] in ("h1", "h2")]
        cursor = start
        for text in headings:
            rng = doc.Range(cursor, doc.Content.End)
            find = rng.Find
            find.ClearFormatting()
            find.Text = text
            find.Forward = True
            find.Wrap = 0
            find.MatchCase = True
            if find.Execute():
                toc[text] = int(rng.Information(3))
                cursor = rng.End
        return pages, toc
    finally:
        doc.Close(False)


def export_pdf(word, docx_path: Path, pdf_path: Path) -> None:
    doc = word.Documents.Open(str(docx_path))
    try:
        doc.Fields.Update()
        for i in range(1, doc.Sections.Count + 1):
            section = doc.Sections(i)
            for j in range(1, 4):
                try:
                    section.Footers(j).Range.Fields.Update()
                except Exception:
                    pass
        doc.Repaginate()
        doc.ExportAsFixedFormat(OutputFileName=str(pdf_path), ExportFormat=17)
    finally:
        doc.Close(False)


def main() -> int:
    draft = DOCS / "ПЗ_draft.docx"
    final = DOCS / "ПЗ_АРМ_инспектора_по_опасным_грузам.docx"
    pdf = DOCS / "ПЗ_АРМ_инспектора_по_опасным_грузам.pdf"
    pages_json = DOCS / "toc_pages.json"

    build_pz.build(draft, {}, "00")
    word = open_word()
    try:
        pages, toc = analyze(word, draft)
        print("draft", pages, len(toc))
        build_pz.build(final, toc, pages)
        pages2, toc2 = analyze(word, final)
        print("final", pages2, len(toc2))
        if pages2 != pages or toc2 != toc:
            build_pz.build(final, toc2, pages2)
            pages3, toc3 = analyze(word, final)
            print("verify", pages3, len(toc3))
            pages2, toc2 = pages3, toc3
        pages_json.write_text(
            json.dumps(toc2, ensure_ascii=False, indent=1), encoding="utf-8")
        export_pdf(word, final, pdf)
        print("pdf", pdf, pdf.stat().st_size)
        print("pages", pages2)
    finally:
        word.Quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
