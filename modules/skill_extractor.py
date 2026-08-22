"""Dictionary-backed skill extraction."""

import json
import re
from pathlib import Path


def load_skills(path: str | Path = "data/skills.json") -> list[str]:
    with Path(path).open(encoding="utf-8") as file:
        return json.load(file)


def extract_skills(text: str, skill_dictionary: list[str] | None = None) -> list[str]:
    skills = skill_dictionary or load_skills()
    found: list[str] = []
    for skill in skills:
        pattern = r"(?<![A-Za-z0-9+#])" + re.escape(skill) + r"(?![A-Za-z0-9+#])"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(skill.lower())
    return sorted(set(found))
