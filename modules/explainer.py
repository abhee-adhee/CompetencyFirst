"""Evidence-based score explanations."""


def explain_candidate(job: dict, candidate: dict, match: dict, score: dict) -> dict:
    strengths = [f"{skill.title()} skill matched" for skill in match.get("matched_skills", [])]
    if candidate.get("experience") is not None and candidate.get("experience", 0) >= job.get("minimum_experience", 0):
        strengths.append(f"{candidate['experience']:.1f} years of experience meets the minimum")
    if match.get("project_score", 0) >= 40:
        strengths.append("Relevant project evidence found")
    gaps = [f"{skill.title()} was required but not detected" for skill in match.get("missing_skills", [])]
    if job.get("education") and candidate.get("education") != job["education"]:
        gaps.append(f"Required education level ({job['education']}) was not detected")
    if job.get("minimum_experience", 0) and (candidate.get("experience") or 0) < job["minimum_experience"]:
        gaps.append("Minimum experience was not met or was not detected")
    return {"strengths": strengths, "gaps": gaps}
