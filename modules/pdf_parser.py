"""Local PDF text extraction via PyMuPDF."""

from pathlib import Path
from typing import BinaryIO

import fitz

from utils.text_cleaner import clean_text


def extract_text_from_pdf(source: bytes | bytearray | BinaryIO | str | Path) -> str:
    """Extract text from a PDF. Raises ValueError for unreadable/empty input."""
    try:
        if isinstance(source, (str, Path)):
            document = fitz.open(str(source))
        else:
            raw = source.read() if hasattr(source, "read") else bytes(source)
            document = fitz.open(stream=raw, filetype="pdf")
        with document:
            text = "\n".join(page.get_text("text") for page in document)
    except Exception as exc:
        raise ValueError(f"Could not read PDF: {exc}") from exc
    text = clean_text(text)
    text = text.replace("Py hon", "Python")
    if not text:
        raise ValueError("The PDF contains no extractable text.")
    return text
