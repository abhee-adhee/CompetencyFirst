"""Transparent deterministic scoring."""

WEIGHTS = {"skills": 0.40, "experience": 0.25, "project": 0.20, "education": 0.10, "certification": 0.05}


def score_candidate(job: dict, candidate: dict, match: dict | None = None) -> dict:
    match = match or {}
    experience = candidate.get("experience")
    minimum = float(job.get("minimum_experience") or 0)
    experience_score = 100.0 if minimum == 0 and experience is not None else (min(float(experience or 0) / minimum, 1.0) * 100 if minimum else 0.0)
    education_required = bool(job.get("education"))
    education_score = 100.0 if not education_required else (100.0 if candidate.get("education") == job["education"] or candidate.get("education") == "phd" and job["education"] in {"master", "bachelor"} else 0.0)
    required_certs = set(job.get("certifications", []))
    candidate_certs = set(candidate.get("certifications", []))
    certifications_required = bool(required_certs)
    certification_score = 100.0 if not certifications_required else len(required_certs & candidate_certs) / len(required_certs) * 100
    components = {
        "skills_score": float(match.get("skill_score", 0)),
        "experience_score": round(experience_score, 2),
        "project_score": float(match.get("project_score", 0)),
        "education_score": round(education_score, 2),
        "certification_score": round(certification_score, 2),
    }
    categories = [("skills", "skills_score", True), ("experience", "experience_score", minimum > 0), ("project", "project_score", bool(job.get("required_skills") or job.get("preferred_skills") or match.get("project_score", 0))), ("education", "education_score", education_required), ("certification", "certification_score", certifications_required)]
    active = [(name, key) for name, key, enabled in categories if enabled]
    if not active:
        active = [("skills", "skills_score")]
    active_weight = sum(WEIGHTS[name] for name, _ in active)
    final = sum(components[key] * (WEIGHTS[name] / active_weight) for name, key in active)
    score = round(max(0.0, min(100.0, final)), 2)
    profile_label = recommendation_for(score)
    return {**components, "final_score": score, "profile_label": profile_label, "recommendation": profile_label}


def recommendation_for(score: float) -> str:
    if score >= 90:
        return "Excellent Profile Match"
    if score >= 75:
        return "Strong Profile Match"
    if score >= 60:
        return "Moderate Profile Match"
    return "Low Profile Match"
