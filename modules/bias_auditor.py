"""Counterfactual sensitivity checks for irrelevant resume attributes."""

from dataclasses import dataclass

from modules.anonymizer import ResumeAnonymizer
from modules.matcher import match_candidate
from modules.scorer import score_candidate


@dataclass
class BiasAuditResult:
    attribute: str
    original_score: float
    modified_score: float
    difference: float
    status: str


def audit_candidate(job: dict, candidate: dict) -> list[BiasAuditResult]:
    original = score_candidate(job, candidate, match_candidate(job, candidate))["final_score"]
    anonymizer = ResumeAnonymizer()
    results = []
    for attribute, replacement in (("Name", "Alex Morgan"), ("Gender", "Female"), ("Location", "Toronto")):
        variant = dict(candidate)
        variant["text"] = candidate.get("text", "") + f"\n{replacement}"
        variant["anonymized_text"] = anonymizer.anonymize(variant["text"], candidate.get("candidate_code", "[CANDIDATE_ID]")).text
        modified = score_candidate(job, variant, match_candidate(job, variant))["final_score"]
        difference = round(modified - original, 2)
        results.append(BiasAuditResult(attribute, original, modified, difference, "Potential bias signal" if difference else "No score change detected under this test"))
    return results
