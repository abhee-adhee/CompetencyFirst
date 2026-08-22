"""Deterministic local evaluator for applicant assessments."""

import re

TECHNICAL_RUBRICS = [
    ("data cleaning", ("missing", "null", "dropna", "fillna", "duplicate", "drop_duplicates", "pandas")),
    ("sql analysis", ("select", "group by", "order by", "limit", "sum", "join", "aggregate")),
    ("model evaluation", ("accuracy", "precision", "recall", "f1", "auc", "roc", "cross-validation", "validation", "confusion matrix")),
]

SCENARIO_RUBRICS = [
    ("data investigation", ("source", "validate", "check", "reconcile", "query", "compare", "document")),
    ("prioritization", ("priority", "prioritize", "impact", "deadline", "communicate", "stakeholder", "expectation")),
    ("data quality response", ("notify", "report", "quality", "issue", "impact", "correct", "mitigate", "document")),
]


def _section_answers(response: str, labels: tuple[str, ...]) -> list[str]:
    parts = re.split(r"(?:Question|Scenario)\s*[123]\s*:\s*", response, flags=re.IGNORECASE)
    return [part.strip() for part in parts[1:] if part.strip()] if len(parts) > 1 else [response.strip()]


def _score_sections(response: str, rubrics: list[tuple[str, tuple[str, ...]]], labels: tuple[str, ...]) -> tuple[float, list[str]]:
    answers = _section_answers(response, labels)
    scores: list[float] = []
    feedback: list[str] = []
    for index, (topic, keywords) in enumerate(rubrics):
        answer = answers[index] if index < len(answers) else ""
        lowered = answer.lower()
        matched = sorted({keyword for keyword in keywords if keyword in lowered})
        points = min(10.0, len(matched) / 3 * 8 + (2 if len(answer.split()) >= 25 else 0))
        scores.append(round(points, 2))
        if matched:
            feedback.append(f"{topic.title()}: evidence found for {', '.join(matched[:4])}.")
        else:
            feedback.append(f"{topic.title()}: add more concrete technical evidence.")
    return round(sum(scores) / len(scores) * 10, 2), feedback


def evaluate_assessment(technical_response: str, scenario_response: str) -> dict:
    """Return reproducible 0-100 marks and evidence-based feedback."""
    technical_score, technical_feedback = _score_sections(technical_response or "", TECHNICAL_RUBRICS, ("Question 1", "Question 2", "Question 3"))
    scenario_score, scenario_feedback = _score_sections(scenario_response or "", SCENARIO_RUBRICS, ("Scenario 1", "Scenario 2", "Scenario 3"))
    available = [score for score, response in ((technical_score, technical_response), (scenario_score, scenario_response)) if response and response.strip()]
    total = round(sum(available) / len(available), 2) if available else 0.0
    return {
        "technical_score": technical_score if technical_response and technical_response.strip() else None,
        "scenario_score": scenario_score if scenario_response and scenario_response.strip() else None,
        "assessment_score": total,
        "feedback": {"technical": technical_feedback, "scenario": scenario_feedback},
    }
