import streamlit as st
import pypdf
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
import io
import zipfile

# ---------------------------------------------------------------------------
# Conversion Functions
# ---------------------------------------------------------------------------


def convert_pdf_to_md(file_bytes):
    pdf_file = io.BytesIO(file_bytes)
    reader = pypdf.PdfReader(pdf_file)
    markdown_content = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            markdown_content.append(f"## Page {i+1}\n\n{text}\n")
    return "\n".join(markdown_content)


def convert_epub_to_md(file_bytes):
    epub_file = io.BytesIO(file_bytes)
    book = epub.read_epub(epub_file)
    markdown_content = []
    for item in book.get_items():
        if item.get_type() == ebooklib.ITEM_DOCUMENT:
            soup = BeautifulSoup(item.get_content(), 'html.parser')
            heading = soup.find(['h1', 'h2', 'h3'])
            chapter_title = heading.get_text().strip() if heading else "Chapter"
            paragraphs = [p.get_text().strip()
                          for p in soup.find_all('p') if p.get_text().strip()]
            if paragraphs:
                markdown_content.append(f"# {chapter_title}\n")
                markdown_content.append("\n\n".join(paragraphs))
                markdown_content.append("\n---\n")
    return "\n".join(markdown_content)

# ---------------------------------------------------------------------------
# Streamlit Web Interface
# ---------------------------------------------------------------------------


st.set_page_config(page_title="Book to Markdown Converter", page_icon="📚")
st.title("📚 Book to Markdown (.md) Converter")
st.write("Upload your books, they convert once, and you can download them all together in a single ZIP file.")

if "converted_books" not in st.session_state:
    st.session_state.converted_books = {}

uploaded_files = st.file_uploader(
    "Choose PDF or EPUB files",
    type=["pdf", "epub"],
    accept_multiple_files=True
)

if uploaded_files:
    st.write(f"### Processed Files ({len(uploaded_files)})")

    # Process files
    for uploaded_file in uploaded_files:
        file_name = uploaded_file.name
        file_extension = file_name.split(".")[-1].lower()

        if file_name not in st.session_state.converted_books:
            with st.spinner(f"Converting {file_name}..."):
                try:
                    file_bytes = uploaded_file.read()
                    if file_extension == "pdf":
                        md_text = convert_pdf_to_md(file_bytes)
                    elif file_extension == "epub":
                        md_text = convert_epub_to_md(file_bytes)
                    else:
                        continue

                    st.session_state.converted_books[file_name] = md_text
                except Exception as e:
                    st.error(f"❌ Error processing {file_name}: {str(e)}")
                    continue

        if file_name in st.session_state.converted_books:
            st.success(f"✅ Processed: {file_name}")

    st.write("---")

    # ---------------------------------------------------------------------------
    # Zip Creation & Bulk Download Button
    # ---------------------------------------------------------------------------
    if st.session_state.converted_books:
        # Create an in-memory zip file
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
            for name, content in st.session_state.converted_books.items():
                new_filename = name.rsplit(".", 1)[0] + ".md"
                zip_file.writestr(new_filename, content)

        st.write("### 🎉 All files ready!")
        st.download_button(
            label="⚡ Download All Converted Files (.zip)",
            data=zip_buffer.getvalue(),
            file_name="converted_markdown_books.zip",
            mime="application/zip",
            use_container_width=True  # Makes the button huge and easy to click
        )
