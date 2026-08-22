"""Exact and local semantic job-to-candidate matching."""

from modules.semantic_matcher import semantic_requirement_evidence, semantic_similarity


def match_candidate(job: dict, candidate: dict) -> dict:
    required = set(job.get("required_skills", []))
    candidate_skills = set(candidate.get("skills", []))
    matched = sorted(required & candidate_skills)
    resume_text = candidate.get("anonymized_text", candidate.get("text", ""))
    semantic_matches = []
    semantic_evidence = []
    for requirement in sorted(required - candidate_skills):
        evidence = semantic_requirement_evidence(requirement, resume_text)
        semantic_evidence.append(evidence)
        if evidence["status"] == "Strong semantic match":
            semantic_matches.append(requirement)
    missing = sorted(required - set(matched) - set(semantic_matches))
    relevant_matches = len(matched) + len(semantic_matches)
    skill_score = (relevant_matches / len(required) * 100) if required else 100.0
    preferred = set(job.get("preferred_skills", []))
    preferred_matched = sorted(preferred & candidate_skills)
    project_text = candidate.get("projects", "")
    relevance = semantic_similarity(" ".join(required | preferred), project_text or resume_text) * 100
    return {
        "matched_skills": matched,
        "exact_matches": matched,
        "semantic_matches": semantic_matches,
        "semantic_evidence": semantic_evidence,
        "missing_skills": missing,
        "preferred_matched": preferred_matched,
        "skill_score": round(skill_score, 2),
        "project_score": round(relevance, 2),
        "tfidf_similarity": round(relevance, 2),
    }
