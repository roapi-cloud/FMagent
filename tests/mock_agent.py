"""Mock agent implementations for testing orchestrator behaviors."""
from __future__ import annotations

import asyncio
import random
import time
import uuid
from dataclasses import dataclass
from typing import Any, Iterable, Sequence

from fm_agent import AgentRunResult, AgentTaskSpec, Candidate, GenericAgent


@dataclass
class MockResponse:
    """Preconfigured response returned by the mock agent."""

    content: str
    metadata: dict[str, Any] | None = None
    score: float | None = None
    success: bool = True
    error: str | None = None
    stats: dict[str, Any] | None = None


class MockAgent(GenericAgent):
    """Deterministic agent used for unit tests."""

    def __init__(
        self,
        name: str = "mock_agent",
        responses: Sequence[MockResponse] | None = None,
        delay: float = 0.0,
    ) -> None:
        self.name = name
        self._responses: list[MockResponse] = list(responses or [])
        self._delay = delay
        self.calls: list[AgentTaskSpec] = []
        self.generated_candidates: list[Candidate] = []

    def configure(self, responses: Iterable[MockResponse]) -> None:
        self._responses = list(responses)

    async def warmup(self) -> None:
        if self._delay:
            await asyncio.sleep(self._delay)

    async def run(self, task: AgentTaskSpec) -> AgentRunResult:
        self.calls.append(task)
        if self._delay:
            await asyncio.sleep(self._delay)

        response = self._next_response(task)
        candidate = self._build_candidate(task, response)
        self.generated_candidates.append(candidate)
        return AgentRunResult(
            task_id=task.task_id,
            candidates=[candidate],
            success=response.success,
            error=response.error,
            stats=response.stats or {"calls": len(self.calls)},
        )

    async def run_batch(self, tasks: list[AgentTaskSpec]) -> list[AgentRunResult]:
        return [await self.run(task) for task in tasks]

    async def shutdown(self) -> None:
        if self._delay:
            await asyncio.sleep(self._delay)

    def supports_batch(self) -> bool:
        return True

    # Internal helpers -------------------------------------------------

    def _next_response(self, task: AgentTaskSpec) -> MockResponse:
        if self._responses:
            return self._responses.pop(0)

        fake_metadata = {
            "agent": self.name,
            "task_length": len(task.objective),
            "timestamp": time.time(),
            "context_keys": sorted(task.context.keys()),
        }
        fake_stats = {
            "latency_ms": random.randint(20, 120),
            "tokens_used": random.randint(10, 80),
        }
        content = self._generate_content(task, fake_metadata, fake_stats)
        return MockResponse(
            content=content,
            metadata=fake_metadata,
            score=float(fake_stats["tokens_used"]) / 80.0,
            success=True,
            stats=fake_stats,
        )

    def _generate_content(
        self,
        task: AgentTaskSpec,
        metadata: dict[str, Any],
        stats: dict[str, Any],
    ) -> str:
        bullet_points = [
            f"- Objective echo: {task.objective}",
            f"- Context keys: {metadata['context_keys']}",
            f"- Estimated latency: {stats['latency_ms']}ms",
            f"- Tokens used (fake): {stats['tokens_used']}",
        ]
        steps = "\n".join(bullet_points)
        return f"Mock plan generated for {task.task_id}:\n{steps}\nConclusion: synthetic candidate."

    def _build_candidate(self, task: AgentTaskSpec, response: MockResponse) -> Candidate:
        metadata = {"agent": self.name, **(response.metadata or {})}
        lineage = list(task.context.get("lineage", []))
        lineage.append(task.context.get("parent_id", task.task_id))
        candidate_id = response.metadata.get("candidate_id") if response.metadata else None
        candidate_id = candidate_id or f"mock-{uuid.uuid4().hex[:8]}"
        return Candidate(
            id=candidate_id,
            content=response.content,
            metadata=metadata,
            score=response.score,
            parent_id=task.context.get("parent_id"),
            lineage=lineage,
            artifacts={"mock_report": f"report-{candidate_id}.txt"},
        )
