from modules.bias_auditor import audit_candidate


def test_irrelevant_counterfactuals_do_not_change_score():
    job = {"required_skills": ["python"], "minimum_experience": 2, "education": "bachelor", "certifications": []}
    candidate = {"candidate_code": "Candidate #001", "text": "Rahul\nMale\nChennai", "skills": ["python"], "experience": 3, "education": "bachelor", "projects": "Python project", "certifications": []}
    results = audit_candidate(job, candidate)
    assert all(result.difference == 0 for result in results)
