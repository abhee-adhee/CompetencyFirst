"""SQLite persistence for the screening session."""

import json
import hashlib
import sqlite3
from pathlib import Path

DB_PATH = Path("fairhire.db")
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    columns = {row[1] for row in connection.execute("PRAGMA table_info(applications)").fetchall()}
    migrations = {
        "technical_score": "ALTER TABLE applications ADD COLUMN technical_score REAL",
        "scenario_score": "ALTER TABLE applications ADD COLUMN scenario_score REAL",
        "assessment_score": "ALTER TABLE applications ADD COLUMN assessment_score REAL",
        "assessment_feedback": "ALTER TABLE applications ADD COLUMN assessment_feedback TEXT NOT NULL DEFAULT ''",
    }
    for column, statement in migrations.items():
        if column not in columns:
            connection.execute(statement)
    return connection


def _password_hash(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def ensure_demo_users() -> None:
    """Keep the original local demo accounts available after migration."""
    with get_connection() as connection:
        for username, password, role in (("manager", "manager123", "Manager"), ("applicant", "applicant123", "Applicant")):
            connection.execute("INSERT OR IGNORE INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, datetime('now'))", (username, _password_hash(password), role))


def create_user(username: str, password: str, role: str) -> bool:
    """Create a local account; return False when the username already exists."""
    with get_connection() as connection:
        try:
            connection.execute("INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, datetime('now'))", (username.strip().lower(), _password_hash(password), role))
        except sqlite3.IntegrityError:
            return False
    return True


def authenticate_user(username: str, password: str, role: str) -> bool:
    ensure_demo_users()
    with get_connection() as connection:
        row = connection.execute("SELECT 1 FROM users WHERE username = ? AND password_hash = ? AND role = ?", (username.strip().lower(), _password_hash(password), role)).fetchone()
    return row is not None


def save_candidate(candidate: dict) -> int:
    with get_connection() as connection:
        cursor = connection.execute("INSERT OR REPLACE INTO candidates (candidate_code, resume_filename, raw_text, anonymized_text, skills, experience, education, projects, certifications, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))", (candidate["candidate_code"], candidate["resume_filename"], candidate["text"], candidate["anonymized_text"], json.dumps(candidate["skills"]), candidate.get("experience"), candidate.get("education"), candidate.get("projects", ""), json.dumps(candidate.get("certifications", []))))
        return cursor.lastrowid


def fetch_audit_rows() -> list[sqlite3.Row]:
    with get_connection() as connection:
        return connection.execute("SELECT c.candidate_code, s.final_score, s.recommendation AS profile_label, b.attribute_tested, b.score_difference, d.recruiter_decision AS manager_decision, d.override_reason AS manager_notes, COALESCE(d.created_at, s.created_at) AS timestamp FROM candidates c LEFT JOIN scores s ON s.candidate_id = c.id LEFT JOIN bias_audits b ON b.candidate_id = c.id LEFT JOIN recruiter_decisions d ON d.candidate_id = c.id ORDER BY timestamp DESC").fetchall()


def save_application(username: str, name: str, email: str, filename: str, resume_text: str) -> int:
    """Persist an applicant submission so every role sees the same record."""
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO applications (applicant_username, applicant_name, email, resume_filename, resume_text, created_at, updated_at) VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))",
            (username, name, email, filename, resume_text),
        )
        return cursor.lastrowid


def fetch_applications(username: str | None = None) -> list[sqlite3.Row]:
    with get_connection() as connection:
        if username:
            return connection.execute("SELECT * FROM applications WHERE applicant_username = ? ORDER BY created_at DESC", (username,)).fetchall()
        return connection.execute("SELECT * FROM applications ORDER BY created_at DESC").fetchall()


def fetch_application_analytics() -> list[sqlite3.Row]:
    """Return persisted applicant outcomes for the manager analytics view."""
    with get_connection() as connection:
        return connection.execute("SELECT applicant_name, email, resume_filename, status, created_at, updated_at FROM applications ORDER BY updated_at DESC").fetchall()


def update_application_status(application_id: int, status: str) -> None:
    with get_connection() as connection:
        connection.execute("UPDATE applications SET status = ?, updated_at = datetime('now') WHERE id = ?", (status, application_id))


def save_assessments(application_id: int, technical: str, scenario: str) -> None:
    with get_connection() as connection:
        connection.execute("UPDATE applications SET technical_assessment = ?, scenario_assessment = ?, updated_at = datetime('now') WHERE id = ?", (technical, scenario, application_id))


def save_single_assessment(application_id: int, assessment_type: str, response: str, evaluation: dict | None = None) -> None:
    """Save one applicant assessment without overwriting the other assessment."""
    columns = {"technical": "technical_assessment", "scenario": "scenario_assessment"}
    column = columns.get(assessment_type)
    if column is None:
        raise ValueError("Unknown assessment type")
    with get_connection() as connection:
        if evaluation:
            connection.execute(f"UPDATE applications SET {column} = ?, technical_score = ?, scenario_score = ?, assessment_score = ?, assessment_feedback = ?, updated_at = datetime('now') WHERE id = ?", (response, evaluation.get("technical_score"), evaluation.get("scenario_score"), evaluation.get("assessment_score"), json.dumps(evaluation.get("feedback", {})), application_id))
        else:
            connection.execute(f"UPDATE applications SET {column} = ?, updated_at = datetime('now') WHERE id = ?", (response, application_id))


def save_job(job: dict, description: str) -> int:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO jobs (job_title, job_description, required_skills, preferred_skills, minimum_experience, education_requirement, certifications, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))",
            (job["job_title"], description, json.dumps(job.get("required_skills", [])), json.dumps(job.get("preferred_skills", [])), job.get("minimum_experience", 0), job.get("education"), json.dumps(job.get("certifications", []))),
        )
        return cursor.lastrowid


def save_manager_decision(candidate_id: int, profile_score: float, decision: str, notes: str) -> None:
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO manager_decisions (candidate_id, profile_score, manager_decision, manager_notes, created_at) VALUES (?, ?, ?, ?, datetime('now'))",
            (candidate_id, profile_score, decision, notes),
        )
