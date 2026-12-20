from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import ebooklib
import pypdf
from bs4 import BeautifulSoup
from ebooklib import epub
from markdownify import markdownify as html_to_md


@dataclass
class ConversionResult:
    markdown: str
    section_count: int
    empty_sections: int = 0
    warnings: list[str] = field(default_factory=list)


def _clean_markdown(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n" if text.strip() else ""


def convert_pdf_to_md(file_bytes: bytes) -> ConversionResult:
    """Convert PDF bytes to Markdown with scanned/image-only page warnings."""
    pdf_file = io.BytesIO(file_bytes)
    reader = pypdf.PdfReader(pdf_file)
    sections: list[str] = []
    empty_pages = 0

    for idx, page in enumerate(reader.pages, start=1):
        raw = (page.extract_text() or "").strip()
        if not raw:
            empty_pages += 1
            continue
        # Repair soft end-of-line hyphenation common in book PDFs
        cleaned = re.sub(r"(\w)-\n(\w)", r"\1\2", raw)
        sections.append(f"## Page {idx}\n\n{cleaned}")

    warnings: list[str] = []
    total_pages = len(reader.pages)
    if total_pages == 0:
        warnings.append("PDF contains zero pages.")
    elif empty_pages == total_pages:
        warnings.append(
            "No extractable text found (PDF appears to be scanned/image-only). Consider running OCR first."
        )
    elif empty_pages > 0:
        warnings.append(f"{empty_pages} of {total_pages} page(s) had no extractable text.")

    md = _clean_markdown("\n\n".join(sections))
    return ConversionResult(
        markdown=md,
        section_count=total_pages,
        empty_sections=empty_pages,
        warnings=warnings,
    )


def _ordered_epub_documents(book: epub.EpubBook) -> list:
    """Return EPUB document items strictly in spine reading order."""
    ordered = []
    seen_ids: set[str] = set()
    for spine_entry in book.spine:
        item_id = spine_entry[0] if isinstance(spine_entry, tuple) else spine_entry
        if item_id == "nav":
            continue
        item = book.get_item_with_id(item_id)
        if item is not None and item.get_type() == ebooklib.ITEM_DOCUMENT:
            ordered.append(item)
            seen_ids.add(item_id)

    # Only fall back to all ITEM_DOCUMENT entries when spine produced nothing
    if not ordered:
        for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
            if item.get_id() != "nav" and not isinstance(item, epub.EpubNav):
                ordered.append(item)
    return ordered


def convert_epub_to_md(file_bytes: bytes) -> ConversionResult:
    """Convert EPUB bytes to Markdown preserving spine order and full HTML structure."""
    epub_file = io.BytesIO(file_bytes)
    book = epub.read_epub(epub_file)
    docs = _ordered_epub_documents(book)

    sections: list[str] = []
    empty = 0
    for item in docs:
        soup = BeautifulSoup(item.get_content(), "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        body = soup.body or soup
        md_chunk = html_to_md(str(body), heading_style="ATX", bullets="-").strip()
        if md_chunk:
            sections.append(md_chunk)
        else:
            empty += 1

    warnings: list[str] = []
    if not sections:
        warnings.append("EPUB contained no readable document content.")

    md = _clean_markdown("\n\n---\n\n".join(sections))
    return ConversionResult(
        markdown=md,
        section_count=len(docs),
        empty_sections=empty,
        warnings=warnings,
    )


def convert_bytes(filename: str, file_bytes: bytes) -> ConversionResult:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return convert_pdf_to_md(file_bytes)
    if ext == ".epub":
        return convert_epub_to_md(file_bytes)
    raise ValueError(f"Unsupported file type: {ext!r} (expected .pdf or .epub)")


def unique_markdown_names(source_names: list[str]) -> dict[str, str]:
    """Map source filenames to collision-free .md archive names."""
    mapping: dict[str, str] = {}
    used: set[str] = set()
    for src in source_names:
        p = Path(src)
        stem = p.stem or "document"
        ext_tag = p.suffix.lstrip(".").lower()
        candidate = f"{stem}.md"
        if candidate.lower() in used and ext_tag:
            candidate = f"{stem}_{ext_tag}.md"
        counter = 2
        while candidate.lower() in used:
            candidate = f"{stem}_{counter}.md"
            counter += 1
        used.add(candidate.lower())
        mapping[src] = candidate
    return mapping


def build_zip_archive(converted_books: dict[str, str]) -> bytes:
    """Bundle converted Markdown strings into a collision-free in-memory ZIP archive."""
    names = unique_markdown_names(list(converted_books.keys()))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src_name, content in converted_books.items():
            zf.writestr(names[src_name], content)
    return buf.getvalue()
