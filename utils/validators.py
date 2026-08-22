"""Input validation helpers."""


def validate_job_description(text: str) -> tuple[bool, str]:
    if not text or len(text.strip()) < 20:
        return False, "Add a job description with at least 20 characters."
    return True, ""


def validate_pdf_name(name: str) -> tuple[bool, str]:
    if not name.lower().endswith(".pdf"):
        return False, f"{name} is not a PDF file."
    return True, ""
