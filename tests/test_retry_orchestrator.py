"""Tests for orchestrator retry logic using a flaky mock agent."""
from __future__ import annotations

import asyncio
import pytest

from fm_agent import (
    AgentTaskSpec,
    Candidate,
    FmOrchestrator,
    InMemoryCandidateStore,
    TopKSelection,
    DeapMutationEngine,
    CompositeEvaluator,
    LengthKeywordEvaluator,
    MockLLMJudgeEvaluator,
)


class FlakyAgent:
    name = "flaky-agent"

    def __init__(self, fail_times: int = 1):
        self._remaining = fail_times
        self.calls: int = 0

    async def warmup(self) -> None:  # pragma: no cover - trivial
        await asyncio.sleep(0)

    async def shutdown(self) -> None:  # pragma: no cover - trivial
        await asyncio.sleep(0)

    async def run(self, spec: AgentTaskSpec):
        from fm_agent.models import AgentRunResult

        self.calls += 1
        if self._remaining > 0:
            self._remaining -= 1
            raise RuntimeError("synthetic failure")
        candidate = Candidate(
            id=f"cand-{self.calls}",
            content=f"Result after retries {self.calls}",
            metadata={"agent": self.name, "objective": spec.objective},
            lineage=["root"],
        )
        return AgentRunResult(task_id=spec.task_id, candidates=[candidate], success=True)

    supports_batch = False


@pytest.mark.asyncio
async def test_retry_succeeds_after_failure(monkeypatch):
    agent = FlakyAgent(fail_times=1)
    store = InMemoryCandidateStore()
    evaluator = CompositeEvaluator([LengthKeywordEvaluator(keywords=["Result"]), MockLLMJudgeEvaluator()])
    selection = TopKSelection(k=1)
    mutation = DeapMutationEngine(["Refine", "Expand"], generations=1, population_size=4)

    orch = FmOrchestrator(
        [agent],
        store,
        evaluator=evaluator,
        selection_strategy=selection,
        mutation_strategy=mutation,
        timeout=1.0,
        max_retries=2,
        parent_pool_size=1,
    )

    await orch.initialize()
    try:
        base = AgentTaskSpec(task_id="base", objective="Base objective", context={}, parameters={})
        await orch.cold_start(base, [{"objective": "Variant objective"}])
        assert agent.calls >= 2  # one failure + one success (could retry quickly)
        # There should be at least one candidate stored
        assert store.topk(1)
    finally:
        await orch.shutdown()

