"""Local MiniLM semantic evidence with caching and a deterministic fallback."""

from functools import lru_cache
import hashlib
import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MODEL_NAME = "all-MiniLM-L6-v2"
STRONG_THRESHOLD = float(os.getenv("FAIRHIRE_SEMANTIC_STRONG_THRESHOLD", "0.75"))
POSSIBLE_THRESHOLD = float(os.getenv("FAIRHIRE_SEMANTIC_POSSIBLE_THRESHOLD", "0.60"))


@lru_cache(maxsize=1)
def load_semantic_model():
    """Load the local model once. A fallback keeps non-model test runs usable."""
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(MODEL_NAME)
    except Exception:
        return None


@lru_cache(maxsize=2048)
def _cached_embedding(text: str) -> tuple[float, ...] | None:
    model = load_semantic_model()
    if model is None or not text.strip():
        return None
    values = model.encode(text, normalize_embeddings=True, convert_to_numpy=True)
    return tuple(float(value) for value in values)


def _tfidf_similarity(left: str, right: str) -> float:
    if not left.strip() or not right.strip():
        return 0.0
    matrix = TfidfVectorizer(stop_words="english").fit_transform([left, right])
    return float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])


def semantic_similarity(left: str, right: str) -> float:
    """Return cosine similarity in 0-1 using MiniLM, with TF-IDF fallback."""
    left_embedding = _cached_embedding(left)
    right_embedding = _cached_embedding(right)
    if left_embedding is not None and right_embedding is not None:
        return float(np.dot(np.asarray(left_embedding), np.asarray(right_embedding)))
    return _tfidf_similarity(left, right)


def semantic_status(similarity: float) -> str:
    if similarity >= STRONG_THRESHOLD:
        return "Strong semantic match"
    if similarity >= POSSIBLE_THRESHOLD:
        return "Potential semantic match"
    return "Weak/no semantic match"


def evidence_excerpt(text: str, requirement: str, limit: int = 180) -> str:
    """Return a short job-relevant excerpt without exposing identity fields."""
    sentences = [sentence.strip() for sentence in text.replace("\n", ". ").split(".") if sentence.strip()]
    requirement_terms = set(requirement.lower().split())
    ranked = sorted(sentences, key=lambda sentence: sum(term in sentence.lower() for term in requirement_terms), reverse=True)
    return (ranked[0] if ranked else text.strip())[:limit]


def semantic_requirement_evidence(requirement: str, resume_text: str) -> dict:
    similarity = round(semantic_similarity(requirement, resume_text), 4)
    return {
        "requirement": requirement,
        "exact_match": False,
        "similarity": similarity,
        "status": semantic_status(similarity),
        "evidence": evidence_excerpt(resume_text, requirement),
    }


def text_cache_key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
