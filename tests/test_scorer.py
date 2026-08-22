from modules.scorer import score_candidate


def test_score_uses_transparent_weights_and_thresholds():
    job = {"minimum_experience": 2, "education": "bachelor", "certifications": []}
    candidate = {"experience": 3, "education": "bachelor"}
    match = {"skill_score": 100, "project_score": 50}
    result = score_candidate(job, candidate, match)
    assert result["final_score"] == 89.47
    assert result["recommendation"] == "Strong Profile Match"
