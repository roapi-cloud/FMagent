"""LLM generating agents using litellm backend.

Provides base class for single or multi-variant candidate generation with
dry-run fallback (no network). Each variant can use different temperature.
"""
from __future__ import annotations

import uuid
import time
from dataclasses import dataclass
from typing import List, Sequence
import re
import json
import os

from .models import AgentRunResult, AgentTaskSpec, Candidate
from .interfaces import GenericAgent, ExecutionError

try:  # pragma: no cover - optional dependency
    import litellm
except Exception:  # pragma: no cover
    litellm = None  # type: ignore

SYSTEM_PROMPT = "You are an autonomous planning assistant. Improve or expand the user's artifact concisely."


def _sanitize(text: str) -> str:
    return text.strip()


@dataclass(slots=True)
class LitellmBaseGeneratingAgent(GenericAgent):
    name: str
    model: str
    temperatures: Sequence[float] = (0.2,)
    max_tokens: int = 512
    dry_run: bool = False

    async def warmup(self) -> None:  # noqa: D401
        return

    async def shutdown(self) -> None:  # noqa: D401
        return

    def supports_batch(self) -> bool:
        return False

    async def run(self, task: AgentTaskSpec) -> AgentRunResult:
        start = time.perf_counter()
        variants: List[Candidate] = []
        for idx, temp in enumerate(self.temperatures):
            try:
                content = self._generate_content(task, temperature=temp, variant_index=idx)
            except Exception as exc:  # pragma: no cover - defensive
                return AgentRunResult(task_id=task.task_id, candidates=[], success=False, error=str(exc))
            cand = Candidate(
                id=uuid.uuid4().hex,
                content=content,
                metadata={
                    "agent": self.name,
                    "model": self.model,
                    "temperature": temp,
                    "objective": task.objective,
                    "dry_run": self.dry_run or (litellm is None),
                },
                parent_id=task.context.get("parent_id"),
                lineage=list(task.context.get("lineage", [])),
            )
            cand.lineage.append(cand.id)
            variants.append(cand)
        elapsed = time.perf_counter() - start
        return AgentRunResult(
            task_id=task.task_id,
            candidates=variants,
            success=True,
            stats={"generated": len(variants), "latency_sec": elapsed},
        )

    def _build_prompt(self, task: AgentTaskSpec, temperature: float, variant_index: int) -> list[dict]:
        user_content = (
            f"Objective: {task.objective}\nContext: {json.dumps(task.context, ensure_ascii=False)}\n"
            "Generate an improved version."
        )
        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    def _generate_content(self, task: AgentTaskSpec, *, temperature: float, variant_index: int) -> str:
        if self.dry_run or litellm is None:
            return _sanitize(
                f"[dry-run variant {variant_index} temp={temperature}] Objective: {task.objective}\nContext keys: {list(task.context.keys())}"
            )
        messages = self._build_prompt(task, temperature, variant_index)
        params = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self.max_tokens,
        }
        # Deepseek special handling: provide api_key & provider hint if model matches
        if self.model.startswith("deepseek"):
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if api_key:
                params["api_key"] = api_key
                # Some litellm versions require custom provider hint
                if hasattr(litellm, "completion"):
                    params["custom_llm_provider"] = "deepseek"
        completion = litellm.completion(**params)
        choice = completion.get("choices", [{}])[0]
        msg = choice.get("message", {})
        content = msg.get("content", "") or choice.get("text", "")
        if not content:
            raise ExecutionError("Empty content from LLM")
        return _sanitize(content)


class OpenAILitellmGeneratingAgent(LitellmBaseGeneratingAgent):
    def __init__(self, model: str = "gpt-4o-mini", temperatures: Sequence[float] = (0.2,), dry_run: bool = False):
        super().__init__(name="openai-gen", model=model, temperatures=temperatures, dry_run=dry_run)


class AnthropicLitellmGeneratingAgent(LitellmBaseGeneratingAgent):
    def __init__(self, model: str = "claude-3-haiku-20240307", temperatures: Sequence[float] = (0.2,), dry_run: bool = False):
        super().__init__(name="anthropic-gen", model=model, temperatures=temperatures, dry_run=dry_run)


class GeminiLitellmGeneratingAgent(LitellmBaseGeneratingAgent):
    def __init__(self, model: str = "gemini-1.5-flash", temperatures: Sequence[float] = (0.2,), dry_run: bool = False):
        super().__init__(name="gemini-gen", model=model, temperatures=temperatures, dry_run=dry_run)


class DeepseekLitellmGeneratingAgent(LitellmBaseGeneratingAgent):
    """Generation agent for Deepseek via litellm.

    Use models like "deepseek-chat" or "deepseek-coder". Requires DEEPSEEK_API_KEY in environment.
    """

    def __init__(self, model: str = "deepseek-chat", temperatures: Sequence[float] = (0.2,), dry_run: bool = False):
        super().__init__(name="deepseek-gen", model=model, temperatures=temperatures, dry_run=dry_run)

__all__ = [
    "LitellmBaseGeneratingAgent",
    "OpenAILitellmGeneratingAgent",
    "AnthropicLitellmGeneratingAgent",
    "GeminiLitellmGeneratingAgent",
    "DeepseekLitellmGeneratingAgent",
]
