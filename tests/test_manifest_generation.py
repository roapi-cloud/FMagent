"""Test that orchestrator writes a manifest with profiling data."""
from __future__ import annotations

import json
import os
import asyncio
import tempfile
import pytest

from fm_agent import (
    FmOrchestrator,
    InMemoryCandidateStore,
    AgentTaskSpec,
    SimpleLocalAgent,
    TopKSelection,
    DeapMutationEngine,
    LengthKeywordEvaluator,
)

pytestmark = pytest.mark.asyncio

async def test_manifest_written():
    tmp = tempfile.NamedTemporaryFile(suffix="_manifest.json", delete=False)
    tmp_path = tmp.name
    tmp.close()
    try:
        agent = SimpleLocalAgent()
        store = InMemoryCandidateStore()
        selection = TopKSelection(k=1)
        mutation = DeapMutationEngine(["Refine"], generations=1, population_size=2)
        evaluator = LengthKeywordEvaluator(keywords=["plan"])  # simple heuristic
        orch = FmOrchestrator(
            [agent],
            store,
            evaluator=evaluator,
            selection_strategy=selection,
            mutation_strategy=mutation,
            manifest_path=tmp_path,
        )
        await orch.initialize()
        base = AgentTaskSpec(task_id="mtest", objective="Draft plan", context={}, parameters={})
        await orch.cold_start(base, [{"objective": "First variant"}])
        await orch.evolve_round(1)
        await orch.shutdown()
        assert os.path.exists(tmp_path), "Manifest file not created"
        data = json.load(open(tmp_path, "r", encoding="utf-8"))
        for key in ["start_time", "end_time", "rounds", "best_candidate_id", "total_evaluations"]:
            assert key in data
        assert isinstance(data["rounds"], list)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
