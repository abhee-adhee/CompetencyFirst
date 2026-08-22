"""Project section extraction."""

import re


def extract_projects(text: str) -> str:
    match = re.search(r"(?:projects?|selected projects?)\s*[:\n](.*?)(?=\n\s*(?:education|experience|skills|certifications?|employment)\s*[:\n]|$)", text, re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else ""
