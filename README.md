# Book to Markdown (`book-to-markdown`)

Batch converter for `.pdf` and `.epub` books into clean `.md` files with both a **Streamlit Web UI** and a **CLI (`book2md`)**.

## Quick Start

```bash
pip install -e ".[test]"

# Web UI
streamlit run app.py

# CLI
book2md book.epub report.pdf -o out_md/ --zip books.zip
```

Run via Docker:

```bash
docker build -t book-to-markdown .
docker run -p 8501:8501 book-to-markdown
```

## Features
- **Spine-ordered EPUB parsing** with full HTML-to-Markdown conversion via `markdownify` (headings, lists, tables, emphasis, links)
- **PDF conversion** with soft-hyphen repair and automatic warnings for scanned/image-only PDFs
- **Collision-free ZIP export** (`book.pdf` + `book.epub` -> `book.md` & `book_epub.md`)
- **Streamlit UI** with live Markdown previews, per-file download buttons, and clean `session_state` eviction

## Planned Improvements

### P0 — Bug Fixes & Markdown Fidelity
- [x] Fix `st.session_state.converted_books` eviction when files are removed from the uploader, prevent ZIP filename collisions (`book.pdf` + `book.epub` -> `book.md` & `book_epub.md`), and open `ZipFile` with mode `"w"`
- [x] Fix `convert_epub_to_md()` to follow `book.spine` reading order and convert full HTML structure via `markdownify`

### P1 — Reusable Package, CLI & Tests
- [x] Surface clear scanned/image-only PDF warnings and repair end-of-line hyphenation
- [x] Extract reusable conversion logic into `src/book_to_markdown/converter.py`, add CLI entrypoint (`book2md`) via `pyproject.toml`, and add `pytest` unit tests (`tests/test_converter.py`)

### P2 — UX & Deployment
- [x] Add Markdown preview expanders, per-file download buttons, `Dockerfile`, and GitHub Actions CI (`pytest` + `ruff`)
