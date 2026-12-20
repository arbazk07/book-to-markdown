from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pypdf
from ebooklib import epub

from book_to_markdown.cli import main as cli_main
from book_to_markdown.converter import (
    build_zip_archive,
    convert_epub_to_md,
    convert_pdf_to_md,
    unique_markdown_names,
)


def _make_sample_epub() -> bytes:
    book = epub.EpubBook()
    book.set_identifier("id-test-001")
    book.set_title("Test Spine Book")
    book.set_language("en")

    c2 = epub.EpubHtml(title="Second", file_name="chap_02.xhtml", lang="en")
    c2.content = "<html><body><h1>Chapter Two</h1><ul><li>Alpha</li><li>Beta</li></ul></body></html>"

    c1 = epub.EpubHtml(title="First", file_name="chap_01.xhtml", lang="en")
    c1.content = "<html><body><h1>Chapter One</h1><p>Hello <strong>Markdown</strong> world.</p></body></html>"

    # Intentionally add c2 before c1, then set spine order [c1, c2]
    book.add_item(c2)
    book.add_item(c1)
    book.spine = [c1, c2]
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    buf = io.BytesIO()
    epub.write_epub(buf, book)
    return buf.getvalue()


def _make_blank_pdf(pages: int = 2) -> bytes:
    writer = pypdf.PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_epub_respects_spine_order_and_preserves_markdown_structure():
    res = convert_epub_to_md(_make_sample_epub())
    assert res.section_count == 2
    assert not res.warnings
    idx_one = res.markdown.index("# Chapter One")
    idx_two = res.markdown.index("# Chapter Two")
    assert idx_one < idx_two
    assert "**Markdown**" in res.markdown
    assert "- Alpha" in res.markdown
    assert "- Beta" in res.markdown


def test_blank_pdf_surfaces_scanned_warning():
    res = convert_pdf_to_md(_make_blank_pdf(2))
    assert res.section_count == 2
    assert res.empty_sections == 2
    assert any("scanned" in w.lower() for w in res.warnings)


def test_zip_deduplicates_colliding_stems():
    names = unique_markdown_names(["book.pdf", "book.epub", "notes.pdf"])
    assert names["book.pdf"] == "book.md"
    assert names["book.epub"] == "book_epub.md"
    assert names["notes.pdf"] == "notes.md"

    archive = build_zip_archive({"book.pdf": "# PDF", "book.epub": "# EPUB"})
    with zipfile.ZipFile(io.BytesIO(archive), "r") as zf:
        assert set(zf.namelist()) == {"book.md", "book_epub.md"}
        assert zf.read("book_epub.md").decode("utf-8") == "# EPUB"


def test_cli_converts_epub_and_writes_zip(tmp_path: Path):
    epub_path = tmp_path / "sample.epub"
    epub_path.write_bytes(_make_sample_epub())
    out_dir = tmp_path / "md_out"
    zip_out = tmp_path / "bundle.zip"

    rc = cli_main([str(epub_path), "-o", str(out_dir), "--zip", str(zip_out)])
    assert rc == 0
    assert (out_dir / "sample.md").exists()
    assert "# Chapter One" in (out_dir / "sample.md").read_text(encoding="utf-8")
    assert zip_out.exists()
