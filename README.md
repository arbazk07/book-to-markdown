# Book to Markdown (`book-to-markdown`)

A lightweight Streamlit utility for batch-converting `.pdf` and `.epub` books into `.md` files and downloading the results as a single `.zip` archive.

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Current Features
- Multi-file `.pdf` and `.epub` upload
- In-memory batch conversion to Markdown
- Single-click `.zip` export

## Planned Improvements

### P0 — Bug Fixes & Markdown Fidelity
- [ ] Fix `st.session_state.converted_books` eviction when files are removed from the uploader, prevent ZIP filename collisions (`book.pdf` + `book.epub` -> `book.md`), and open `ZipFile` with mode `"w"` instead of `"a"`
- [ ] Fix `convert_epub_to_md()` to follow `book.spine` reading order and convert full HTML structure via `markdownify` (preserving headings, lists, tables, blockquotes, links, and code blocks instead of only `<p>`)

### P1 — Layout-Aware PDF, CLI & Tests
- [ ] Upgrade PDF extraction from raw `pypdf` page dumps to layout-aware Markdown extraction (`pymupdf4llm` or `markitdown`) with a clear UI warning for scanned/image-only PDFs
- [ ] Extract reusable conversion logic into `src/converter.py`, add a CLI entrypoint (`book2md input.pdf -o out/`) via `pyproject.toml`, and add `pytest` unit tests using small fixture PDF/EPUB files

### P2 — UX & Deployment
- [ ] Add side-by-side Markdown preview, per-file download buttons, optional chapter splitting, `Dockerfile`, and GitHub Actions CI (`pytest` + `ruff`)
