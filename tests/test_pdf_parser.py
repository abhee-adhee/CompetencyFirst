import fitz

from modules.pdf_parser import extract_text_from_pdf


def test_pdf_text_extraction():
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Python and SQL")
    raw = document.tobytes()
    document.close()
    assert "Python and SQL" in extract_text_from_pdf(raw)
