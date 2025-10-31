"""Unified litellm-backed evaluator.

Uses `litellm` to route requests to different providers via a single API. Automatically
falls back to offline heuristic metrics when API access fails or dry_run=True.

Primary score = average of normalized (0..1) clarity, relevance, completeness, actionability.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Dict, Any
from pydantic import BaseModel, Field, ValidationError
class ScorePayload(BaseModel):
    clarity: int = Field(ge=1, le=10)
    relevance: int = Field(ge=1, le=10)
    completeness: int = Field(ge=1, le=10)
    actionability: int = Field(ge=1, le=10)
    feedback: str | None = None

from .models import Candidate
from .evaluator import Evaluator, EvaluatorResult

GRADE_PROMPT_TEMPLATE = (
    "You are an expert reviewer. Evaluate the following candidate artifact on these dimensions: \n"
    "1. Clarity (how clear and understandable is it)\n"
    "2. Relevance (how well it addresses the objective/context)\n"
    "3. Completeness (coverage of necessary aspects)\n"
    "4. Actionability (how well it enables next concrete steps)\n"
    "Return ONLY a compact JSON object with numeric scores 1-10 and a short feedback string: \n"
    "{\n  \"clarity\": <int>, \n  \"relevance\": <int>, \n  \"completeness\": <int>, \n  \"actionability\": <int>, \n  \"feedback\": \"<short phrase>\"\n}"
)


def _offline_metrics(text: str) -> Dict[str, float]:
    """Derive simple heuristic metrics in offline mode."""
    length = len(text)
    words = text.split()
    unique_ratio = len(set(words)) / max(len(words), 1)
    sentences = [s for s in re.split(r"[.!?]", text) if s.strip()]
    avg_sentence_len = sum(len(s) for s in sentences) / max(len(sentences), 1)
    # Map heuristics onto 1..10 bounded values
    clarity = min(avg_sentence_len / 120.0 * 10, 10.0)
    relevance = min(unique_ratio * 10, 10.0)
    completeness = min(length / 1500.0 * 10, 10.0)
    actionability = min((len([w for w in words if w.endswith('ing')]) / max(len(words), 1)) * 40, 10.0)
    return {
        "clarity": clarity,
        "relevance": relevance,
        "completeness": completeness,
        "actionability": actionability,
    }


def _normalize_metrics(raw: Dict[str, float]) -> Dict[str, float]:
    return {k: max(0.0, min(v / 10.0, 1.0)) for k, v in raw.items() if k in {"clarity", "relevance", "completeness", "actionability"}}


def _primary_score(norm: Dict[str, float]) -> float:
    if not norm:
        return 0.0
    # simple average
    return sum(norm.values()) / len(norm)


try:  # pragma: no cover - optional dependency
    import litellm
except Exception:  # pragma: no cover - offline fallback
    litellm = None  # type: ignore


@dataclass(slots=True)
class LitellmBaseEvaluator(Evaluator):
    model: str
    dry_run: bool = False
    max_tokens: int = 400
    temperature: float = 0.0

    def _build_prompt(self, candidate: Candidate) -> str:
        objective = candidate.metadata.get("objective", "(unknown objective)")
        context_frag = candidate.metadata.get("context", "")
        return (
            f"Objective: {objective}\nContext: {context_frag}\nCandidate Content:\n" + candidate.content + "\n\n" + GRADE_PROMPT_TEMPLATE
        )

    def _parse_response(self, text: str) -> Dict[str, Any]:
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if json_match:
            snippet = json_match.group(0)
            try:
                raw = json.loads(snippet)
                try:
                    payload = ScorePayload(**raw)
                    return payload.model_dump()
                except ValidationError:
                    return raw
            except Exception:
                pass
        nums = re.findall(r"(clarity|relevance|completeness|actionability)\D*(\d{1,2})", text.lower())
        metrics: Dict[str, float] = {}
        for k, v in nums:
            metrics[k] = float(v)
        return metrics

    def evaluate(self, candidate: Candidate) -> EvaluatorResult:  # type: ignore[override]
        prompt = self._build_prompt(candidate)
        if self.dry_run or litellm is None:
            raw = _offline_metrics(candidate.content)
            norm = _normalize_metrics(raw)
            return EvaluatorResult(primary=_primary_score(norm), metrics=norm, feedback="offline:litellm_unavailable")
        try:
            completion = litellm.completion(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            choice = completion.get("choices", [{}])[0]
            msg = choice.get("message", {})
            content = msg.get("content", "") or choice.get("text", "")
            parsed = self._parse_response(content)
            if not parsed:
                parsed = _offline_metrics(candidate.content)
            # If pydantic validated structure exists use ints; else fallback conversion
            metrics_source = {k: float(v) for k, v in parsed.items() if k in {"clarity","relevance","completeness","actionability"} and isinstance(v, (int,float))}
            norm = _normalize_metrics(metrics_source if metrics_source else _offline_metrics(candidate.content))
            feedback = parsed.get("feedback") if isinstance(parsed, dict) else None
            return EvaluatorResult(primary=_primary_score(norm), metrics=norm, feedback=feedback)
        except Exception as exc:  # pragma: no cover - defensive
            raw = _offline_metrics(candidate.content)
            norm = _normalize_metrics(raw)
            return EvaluatorResult(primary=_primary_score(norm), metrics=norm, feedback=f"fallback:{type(exc).__name__}")


class OpenAILitellmEvaluator(LitellmBaseEvaluator):
    def __init__(self, model: str = "gpt-4o-mini", **kwargs):
        super().__init__(model=model, **kwargs)


class AnthropicLitellmEvaluator(LitellmBaseEvaluator):
    def __init__(self, model: str = "claude-3-haiku-20240307", **kwargs):
        super().__init__(model=model, **kwargs)


class GeminiLitellmEvaluator(LitellmBaseEvaluator):
    def __init__(self, model: str = "gemini-1.5-flash", **kwargs):
        super().__init__(model=model, **kwargs)


class DeepseekLitellmEvaluator(LitellmBaseEvaluator):
    def __init__(self, model: str = "deepseek-chat", **kwargs):
        super().__init__(model=model, **kwargs)


@dataclass(slots=True)
class MultiModelLitellmEvaluator(Evaluator):
    evaluators: list[LitellmBaseEvaluator]

    def evaluate(self, candidate: Candidate) -> EvaluatorResult:  # type: ignore[override]
        results = [ev.evaluate(candidate) for ev in self.evaluators]
        merged: Dict[str, list[float]] = {}
        for r in results:
            for k, v in r.metrics.items():
                merged.setdefault(k, []).append(v)
        averaged = {k: sum(vals) / len(vals) for k, vals in merged.items()}
        primary = sum(r.primary for r in results) / len(results) if results else 0.0
        feedback = " | ".join([r.feedback or "" for r in results])
        return EvaluatorResult(primary=primary, metrics=averaged, feedback=feedback)

__all__ = [
    "LitellmBaseEvaluator",
    "OpenAILitellmEvaluator",
    "AnthropicLitellmEvaluator",
    "GeminiLitellmEvaluator",
    "MultiModelLitellmEvaluator",
    "DeepseekLitellmEvaluator",
]
