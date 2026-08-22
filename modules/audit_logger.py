"""SQLite-backed audit event helpers."""

from datetime import datetime, timezone

from database.database import get_connection


def log_screening(candidate_id: int, score: dict, bias_results: list) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    with get_connection() as connection:
        connection.execute("INSERT INTO scores (candidate_id, skills_score, experience_score, project_score, education_score, certification_score, final_score, recommendation, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (candidate_id, score["skills_score"], score["experience_score"], score["project_score"], score["education_score"], score["certification_score"], score["final_score"], score["recommendation"], timestamp))
        for result in bias_results:
            connection.execute("INSERT INTO bias_audits (candidate_id, attribute_tested, original_score, modified_score, score_difference, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (candidate_id, result.attribute, result.original_score, result.modified_score, result.difference, result.status, timestamp))


def save_decision(candidate_id: int, ai_recommendation: str, decision: str, reason: str = "") -> None:
    with get_connection() as connection:
        connection.execute("INSERT INTO recruiter_decisions (candidate_id, ai_recommendation, recruiter_decision, override_reason, created_at) VALUES (?, ?, ?, ?, ?)", (candidate_id, ai_recommendation, decision, reason, datetime.now(timezone.utc).isoformat()))
