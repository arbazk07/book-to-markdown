from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from book_to_markdown.converter import (
    ConversionResult,
    build_zip_archive,
    convert_bytes,
    unique_markdown_names,
)

st.set_page_config(page_title="Book to Markdown Converter", page_icon="📚", layout="wide")
st.title("📚 Book to Markdown (.md) Converter")
st.write(
    "Upload `.pdf` or `.epub` files to convert them in spine/page order with preserved Markdown structure, "
    "preview results, or download everything as a single ZIP."
)

if "converted_books" not in st.session_state:
    st.session_state.converted_books = {}  # filename -> ConversionResult

uploaded_files = st.file_uploader(
    "Choose PDF or EPUB files",
    type=["pdf", "epub"],
    accept_multiple_files=True,
)

# Evict stale entries whenever files are removed from the uploader
active_names = {f.name for f in (uploaded_files or [])}
for stale in list(st.session_state.converted_books.keys()):
    if stale not in active_names:
        del st.session_state.converted_books[stale]

if uploaded_files:
    st.subheader(f"Processed Files ({len(uploaded_files)})")
    name_map = unique_markdown_names([f.name for f in uploaded_files])

    for uploaded_file in uploaded_files:
        file_name = uploaded_file.name
        if file_name not in st.session_state.converted_books:
            with st.spinner(f"Converting {file_name}..."):
                try:
                    result = convert_bytes(file_name, uploaded_file.getvalue())
                    st.session_state.converted_books[file_name] = result
                except Exception as exc:
                    st.error(f"Error processing {file_name}: {exc}")
                    continue

        result: ConversionResult = st.session_state.converted_books[file_name]
        st.success(f"Converted `{file_name}` -> `{name_map[file_name]}` ({result.section_count} section(s))")
        for warn in result.warnings:
            st.warning(f"{file_name}: {warn}")

        col1, col2 = st.columns([4, 1])
        with col1:
            with st.expander(f"Preview {name_map[file_name]}"):
                st.markdown(result.markdown[:4000] + ("\n\n...(preview truncated)" if len(result.markdown) > 4000 else ""))
        with col2:
            st.download_button(
                label="Download .md",
                data=result.markdown.encode("utf-8"),
                file_name=name_map[file_name],
                mime="text/markdown",
                key=f"dl_{file_name}",
            )

    if st.session_state.converted_books:
        st.divider()
        zip_bytes = build_zip_archive(
            {name: res.markdown for name, res in st.session_state.converted_books.items()}
        )
        st.download_button(
            label="Download All Converted Files (.zip)",
            data=zip_bytes,
            file_name="converted_markdown_books.zip",
            mime="application/zip",
            use_container_width=True,
        )
