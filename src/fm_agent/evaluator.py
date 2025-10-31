"""Evaluator abstractions and simple multi-metric implementations."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Dict, Any

from .models import Candidate


@dataclass(slots=True)
class EvaluatorResult:
    primary: float
    metrics: Dict[str, float]
    feedback: str | None = None


class Evaluator(Protocol):
    def evaluate(self, candidate: Candidate) -> EvaluatorResult: ...


class LengthKeywordEvaluator:
    """Combine length and keyword presence into a primary score.

    primary = normalized length + keyword matches weight.
    """

    def __init__(self, keywords: list[str] | None = None) -> None:
        self._keywords = keywords or ["optimize", "improve", "refactor"]

    def evaluate(self, candidate: Candidate) -> EvaluatorResult:
        text = candidate.content.lower()
        length_score = min(len(text) / 1000.0, 1.0)
        kw_hits = sum(1 for k in self._keywords if k in text)
        keyword_score = kw_hits / len(self._keywords)
        primary = 0.6 * length_score + 0.4 * keyword_score
        metrics = {
            "length_score": length_score,
            "keyword_score": keyword_score,
            "kw_hits": float(kw_hits),
        }
        feedback = f"Matched {kw_hits} keywords; length={len(text)} chars."
        return EvaluatorResult(primary=primary, metrics=metrics, feedback=feedback)


class MockLLMJudgeEvaluator:
    """Stub for an LLM judge combining qualitative feedback with numeric proxy.

    In a real implementation this would call an LLM; here we derive a heuristic
    'coherence' score based on simple text patterns.
    """

    def evaluate(self, candidate: Candidate) -> EvaluatorResult:
        text = candidate.content
        sentences = [s.strip() for s in text.split(".") if s.strip()]
        avg_sentence_len = sum(len(s) for s in sentences) / max(len(sentences), 1)
        coherence = min(avg_sentence_len / 120.0, 1.0)
        primary = coherence
        metrics = {"coherence": coherence, "sentence_count": float(len(sentences))}
        feedback = f"Coherence proxy={coherence:.2f} over {len(sentences)} sentences"
        return EvaluatorResult(primary=primary, metrics=metrics, feedback=feedback)


class CompositeEvaluator:
    """Combine multiple evaluators by averaging primary scores and merging metrics."""

    def __init__(self, evaluators: list[Evaluator]) -> None:
        if not evaluators:
            raise ValueError("At least one evaluator required")
        self._evaluators = evaluators

    def evaluate(self, candidate: Candidate) -> EvaluatorResult:
        results = [ev.evaluate(candidate) for ev in self._evaluators]
        primary = sum(r.primary for r in results) / len(results)
        metrics: Dict[str, float] = {}
        for r in results:
            metrics.update(r.metrics)
        feedback = " | ".join([r.feedback or "" for r in results])
        return EvaluatorResult(primary=primary, metrics=metrics, feedback=feedback)
