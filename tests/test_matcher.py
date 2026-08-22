from modules.job_parser import parse_job_description
from modules.matcher import match_candidate
from modules.skill_extractor import extract_skills


def test_matching_is_case_insensitive_and_reports_gaps():
    job = parse_job_description("Data Analyst\nRequired Skills:\nPython\nSQL\nPandas")
    candidate = {"skills": extract_skills("python and SQL experience"), "projects": "Python reporting", "text": "python and SQL experience"}
    result = match_candidate(job, candidate)
    assert result["matched_skills"] == ["python", "sql"]
    assert result["missing_skills"] == ["pandas"]
    assert result["skill_score"] == 66.67
