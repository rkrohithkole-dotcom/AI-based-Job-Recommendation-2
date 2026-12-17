import re
import unicodedata
from io import BytesIO

import pymupdf
from docx import Document


class ResumeParsingError(ValueError):
    """Raised when an uploaded resume cannot be read or contains no text."""


def clean_resume_text(text: str) -> str:
    """Normalize Unicode and whitespace without discarding useful skill symbols."""
    normalized = unicodedata.normalize("NFKC", text).replace("\x00", " ")
    return re.sub(r"\s+", " ", normalized).strip()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract selectable text from all pages in a PDF."""
    try:
        with pymupdf.open(stream=file_bytes, filetype="pdf") as document:
            return "\n".join(page.get_text("text") for page in document)
    except Exception as exc:
        raise ResumeParsingError("Could not read this PDF. Check that it is not damaged or password-protected.") from exc


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract paragraph and table text from a DOCX document."""
    try:
        document = Document(BytesIO(file_bytes))
        parts = [paragraph.text for paragraph in document.paragraphs]
        parts.extend(
            cell.text
            for table in document.tables
            for row in table.rows
            for cell in row.cells
        )
        return "\n".join(parts)
    except Exception as exc:
        raise ResumeParsingError("Could not read this DOCX file. Check that it is a valid Word document.") from exc


def parse_resume(file_name: str, file_bytes: bytes) -> tuple[str, str]:
    """Return original and normalized text from a PDF or DOCX resume."""
    normalized_name = file_name.lower()
    if normalized_name.endswith(".pdf"):
        raw_text = extract_text_from_pdf(file_bytes)
    elif normalized_name.endswith(".docx"):
        raw_text = extract_text_from_docx(file_bytes)
    else:
        raise ResumeParsingError("Unsupported file format. Upload a PDF or DOCX resume.")

    cleaned_text = clean_resume_text(raw_text)
    if not cleaned_text:
        raise ResumeParsingError(
            "No selectable text was found. Scanned or image-only PDFs are not supported yet."
        )
    return raw_text, cleaned_text
