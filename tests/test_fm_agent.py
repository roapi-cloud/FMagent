"""Tests covering the core fm_agent scaffold."""
from __future__ import annotations

import pytest

from fm_agent import (
    AgentTaskSpec,
    Candidate,
    DeapMutationEngine,
    FmOrchestrator,
    InMemoryCandidateStore,
    SimpleLocalAgent,
    TopKSelection,
    LengthKeywordEvaluator,
)

from .mock_agent import MockAgent, MockResponse


@pytest.mark.asyncio
async def test_simple_local_agent_generates_candidate() -> None:
    agent = SimpleLocalAgent()
    task = AgentTaskSpec(
        task_id="unit_task",
        objective="Describe a simple plan.",
        context={"project_path": "./"},
    )

    result = await agent.run(task)

    assert result.success is True
    assert len(result.candidates) == 1
    candidate = result.candidates[0]
    assert candidate.content
    assert candidate.metadata["agent"] == agent.name


@pytest.mark.asyncio
async def test_orchestrator_cold_start_persists_candidates() -> None:
    agent = MockAgent(responses=[
        MockResponse(content="Plan A", score=1.0),
        MockResponse(content="Plan B", score=2.0),
    ])
    store = InMemoryCandidateStore()
    evaluator = LengthKeywordEvaluator(keywords=["plan"])  # uses default internal weighting
    selection = TopKSelection(k=2)
    mutation = DeapMutationEngine(["Refine", "Extend", "Clarify"])
    orchestrator = FmOrchestrator(
        [agent],
        store,
        evaluator=evaluator,
        selection_strategy=selection,
        mutation_strategy=mutation,
    )

    await orchestrator.initialize()
    try:
        base_spec = AgentTaskSpec(
            task_id="cold_start",
            objective="Draft a roadmap.",
            context={"project_path": "./"},
        )
        variants = [
            {"objective": "Draft a roadmap with milestones."},
            {"objective": "Draft a roadmap with risks."},
        ]

        results = await orchestrator.cold_start(base_spec, variants)

        assert len(results) == len(variants)
        assert len(agent.calls) == len(variants)
        assert len(agent.generated_candidates) == len(variants)
        stored = store.topk(1)
        assert stored, "Expected at least one candidate persisted in store"
        assert stored[0].score is not None
    finally:
        await orchestrator.shutdown()


def test_deap_mutation_engine_generates_mutated_task() -> None:
    engine = DeapMutationEngine([
        "Add telemetry",
        "Improve documentation",
        "Highlight risks",
    ])
    candidate = Candidate(
        id="cand-1",
        content="Base content",
        metadata={"objective": "Improve the system"},
        lineage=["root"],
    )

    mutated = engine.mutate_candidate(candidate, round_id=1)

    assert mutated.task_id.startswith("deap_mutation_1_")
    assert mutated.context["parent_id"] == candidate.id
    assert mutated.parameters["mutation_engine"] == "deap-bitstring"
    assert any(phrase in mutated.objective for phrase in engine.phrases)
    assert candidate.id in mutated.context["lineage"]
