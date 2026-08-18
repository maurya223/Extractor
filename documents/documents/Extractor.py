import pymupdf
from docx import Document as DocxDocument


def extract_pdf(file_path):
    text = []

    document = pymupdf.open(file_path)

    for page in document:
        text.append(page.get_text())

    document.close()

    return "\n".join(text).strip()


def extract_docx(file_path):
    document = DocxDocument(file_path)

    text = []

    for paragraph in document.paragraphs:
        text.append(paragraph.text)

    return "\n".join(text).strip()


def extract_txt(file_path):
    with open(
        file_path,
        "r",
        encoding="utf-8",
        errors="ignore"
    ) as file:
        return file.read().strip()


def extract_text(file_path, file_type):

    if file_type == "pdf":
        return extract_pdf(file_path)

    if file_type == "docx":
        return extract_docx(file_path)

    if file_type == "txt":
        return extract_txt(file_path)

    raise ValueError("Unsupported file type")