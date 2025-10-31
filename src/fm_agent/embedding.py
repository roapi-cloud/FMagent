"""Simple embedding utilities for diversity scoring.

This module intentionally avoids heavy ML dependencies; it provides lightweight
character n-gram frequency and hashing based embeddings to approximate content
similarity for selection diversification.
"""
from __future__ import annotations

from collections import Counter
from typing import Sequence, List

from .models import Candidate


def char_ngram_embedding(text: str, n: int = 3, top_k: int = 64) -> List[float]:
    """Return a fixed-length normalized vector of top-k character n-gram frequencies.

    Steps:
    1. Generate all overlapping n-grams.
    2. Count frequencies; take top_k most common n-grams (stable order).
    3. Normalize counts to sum=1.0.
    4. If fewer than top_k, pad with zeros.
    """
    if not text:
        return [0.0] * top_k
    grams = [text[i : i + n] for i in range(len(text) - n + 1)]
    counts = Counter(grams)
    most_common = counts.most_common(top_k)
    total = sum(freq for _, freq in most_common) or 1
    vec = [freq / total for _, freq in most_common]
    if len(vec) < top_k:
        vec.extend([0.0] * (top_k - len(vec)))
    return vec


def jaccard_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    """Compute a naive similarity treating non-zero entries as set membership."""
    if len(a) != len(b):  # pragma: no cover - defensive
        raise ValueError("Embedding vectors must have same length for Jaccard similarity")
    a_set = {i for i, v in enumerate(a) if v > 0}
    b_set = {i for i, v in enumerate(b) if v > 0}
    if not a_set and not b_set:
        return 1.0
    intersection = len(a_set & b_set)
    union = len(a_set | b_set) or 1
    return intersection / union


def diversity_score(candidate: Candidate, others: Sequence[Candidate]) -> float:
    """Return average dissimilarity (1 - similarity) against a set of other candidates."""
    if not candidate.embedding:
        return 0.0
    if not others:
        return 0.0
    sims = []
    for other in others:
        if not other.embedding:
            continue
        sim = jaccard_similarity(candidate.embedding, other.embedding)
        sims.append(1.0 - sim)
    if not sims:
        return 0.0
    return sum(sims) / len(sims)


def ensure_embedding(candidate: Candidate) -> None:
    """Populate candidate.embedding if missing using default n-gram embedding."""
    if candidate.embedding:
        return
    candidate.embedding = char_ngram_embedding(candidate.content)