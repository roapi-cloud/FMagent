"""Offline tests for LLM evaluators (no real network calls)."""
from __future__ import annotations

import re

from fm_agent import Candidate
from fm_agent.llm_evaluator import (
    OpenAILitellmEvaluator,
    AnthropicLitellmEvaluator,
    GeminiLitellmEvaluator,
    MultiModelLitellmEvaluator,
)


def _sample_candidate() -> Candidate:
    return Candidate(
        id="sample",
        content="This plan aims to improve refactor workflow and clarify risks while enabling actionable next steps.",
        metadata={"objective": "Improve developer velocity"},
        lineage=["root"],
    )


def test_openai_offline():
    ev = OpenAILitellmEvaluator(dry_run=True)
    result = ev.evaluate(_sample_candidate())
    assert 0.0 <= result.primary <= 1.0
    assert "offline" in (result.feedback or "")


def test_anthropic_offline():
    ev = AnthropicLitellmEvaluator(dry_run=True)
    result = ev.evaluate(_sample_candidate())
    assert 0.0 <= result.primary <= 1.0


def test_gemini_offline():
    ev = GeminiLitellmEvaluator(dry_run=True)
    result = ev.evaluate(_sample_candidate())
    assert 0.0 <= result.primary <= 1.0


def test_multi_model_offline():
    multi = MultiModelLitellmEvaluator([
        OpenAILitellmEvaluator(dry_run=True),
        AnthropicLitellmEvaluator(dry_run=True),
    ])
    result = multi.evaluate(_sample_candidate())
    assert 0.0 <= result.primary <= 1.0
    assert "offline" in (result.feedback or "")
