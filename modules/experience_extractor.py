"""Resume experience extraction using explicit duration evidence."""

import re

_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def extract_experience(text: str) -> float | None:
    pattern = r"(?P<value>\d+(?:\.\d+)?|" + "|".join(_NUMBER_WORDS) + r")\s*(?P<unit>years?|yrs?|months?)"
    values: list[float] = []
    for match in re.finditer(pattern, text.lower()):
        raw = match.group("value")
        value = float(_NUMBER_WORDS.get(raw, raw))
        if match.group("unit").startswith("month"):
            value /= 12
        values.append(value)
    return max(values) if values else None
