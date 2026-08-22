"""Deterministic removal of common irrelevant personal identifiers."""

import re
from dataclasses import dataclass, field

try:
    import spacy
except ImportError:  # pragma: no cover - optional runtime fallback
    spacy = None


@dataclass
class AnonymizationResult:
    text: str
    detected: list[str] = field(default_factory=list)


class ResumeAnonymizer:
    """Masks identifiers without removing qualification-bearing content."""

    def __init__(self) -> None:
        self.nlp = None
        if spacy:
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except (OSError, ImportError):
                self.nlp = spacy.blank("en")

    def anonymize(self, text: str, candidate_code: str = "[CANDIDATE_ID]") -> AnonymizationResult:
        detected: list[str] = []
        patterns = [
            (r"[\w.+-]+@[\w-]+\.[\w.-]+", "[EMAIL REMOVED]", "email"),
            (r"(?<!\d)(?:\+?\d[\d ()-]{8,}\d)(?!\d)", "[PHONE REMOVED]", "phone"),
            (r"\b(?:male|female|man|woman|non-binary|nonbinary|he/him|she/her|they/them)\b", "[GENDER REMOVED]", "gender"),
            (r"\b(?:date of birth|dob|born)\s*[:/-]?\s*[^\n]+", "[AGE INFORMATION REMOVED]", "age"),
        ]
        anonymized = text
        for pattern, replacement, label in patterns:
            anonymized, count = re.subn(pattern, replacement, anonymized, flags=re.IGNORECASE)
            if count:
                detected.append(label)

        if self.nlp:
            doc = self.nlp(anonymized)
            spans = [(entity.start_char, entity.end_char, entity.label_) for entity in doc.ents if entity.label_ in {"PERSON", "GPE", "LOC", "FAC"}]
            for start, end, label in reversed(spans):
                anonymized = anonymized[:start] + f"[{label} REMOVED]" + anonymized[end:]
                detected.append(label.lower())

        lines = anonymized.splitlines()
        if lines and len(lines[0].split()) <= 4 and not re.search(r"resume|curriculum|profile", lines[0], re.I):
            lines[0] = candidate_code
            detected.append("person")
        return AnonymizationResult("\n".join(lines), sorted(set(detected)))
