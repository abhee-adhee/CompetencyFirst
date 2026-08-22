"""Text normalization helpers used throughout the local pipeline."""

import re


def clean_text(text: str) -> str:
    """Normalize whitespace while preserving useful line boundaries."""
    text = text.replace("\\x00", " ")
    text = re.sub(r"[ \\t]+", " ", text)
    text = re.sub(r"\\n{3,}", "\\n\\n", text)
    return text.strip()


def normalize_term(value: str) -> str:
    """Return a case-insensitive, punctuation-light comparison form."""
    return re.sub(r"[^a-z0-9+#.]", " ", value.lower()).strip()
