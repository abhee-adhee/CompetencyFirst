"""Education normalization."""

import re

_LEVELS = [
    ("phd", r"\b(?:ph\.?d|doctorate|doctoral)\b"),
    ("master", r"\b(?:master'?s?|m\.?tech|m\.?e\.?|m\.?sc|mba|postgraduate)\b"),
    ("bachelor", r"\b(?:bachelor'?s?|b\.?tech|b\.?e\.?|b\.?sc|undergraduate)\b"),
    ("diploma", r"\b(?:diploma|associate)\b"),
]


def extract_education(text: str) -> str | None:
    lowered = text.lower()
    for level, pattern in _LEVELS:
        if re.search(pattern, lowered):
            return level
    return None
