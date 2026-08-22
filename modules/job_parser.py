"""Structured extraction of job requirements from plain text."""

import re

from modules.education_extractor import extract_education
from modules.experience_extractor import extract_experience
from modules.skill_extractor import extract_skills


def _section(text: str, labels: str) -> str:
    headings = r"required skills?|must[- ]have|qualifications?|preferred skills?|nice[- ]to[- ]have|bonus skills?|experience|required experience|minimum experience|education|degree|certifications?|certificates?"
    match = re.search(r"(?:" + labels + r")\s*:?\s*(.*?)(?=\n\s*(?:" + headings + r")\s*:?\s*(?:\n|$)|$)", text, re.IGNORECASE | re.DOTALL)
    return match.group(1) if match else ""


def parse_job_description(text: str) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    title = lines[0] if lines else "Untitled role"
    required_text = _section(text, r"required skills?|must[- ]have|qualifications?")
    preferred_text = _section(text, r"preferred skills?|nice[- ]to[- ]have|bonus skills?")
    required = extract_skills(required_text or text)
    preferred = [skill for skill in extract_skills(preferred_text) if skill not in required]
    experience = extract_experience(_section(text, r"experience|required experience|minimum experience") or text)
    education = extract_education(_section(text, r"education|degree") or text)
    certification_text = _section(text, r"certifications?|certificates?")
    certifications = [item.strip().lower() for item in re.split(r"[,\n;]", certification_text) if item.strip()]
    return {
        "job_title": title,
        "required_skills": required,
        "preferred_skills": preferred,
        "minimum_experience": experience or 0.0,
        "education": education,
        "certifications": certifications,
        "other_requirements": text,
    }
