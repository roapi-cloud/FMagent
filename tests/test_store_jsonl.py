"""Tests for JsonlCandidateStore persistence."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from fm_agent import Candidate, JsonlCandidateStore


@pytest.mark.asyncio
async def test_jsonl_store_persistence(tmp_path: Path) -> None:
    path = tmp_path / "candidates.jsonl"
    store = JsonlCandidateStore(path)

    c1 = Candidate(id="c1", content="Alpha", metadata={"m": 1}, score=1.23, lineage=["root"], embedding=[0.1, 0.2])
    c2 = Candidate(id="c2", content="Beta", metadata={"m": 2}, score=2.34, lineage=["root"], embedding=[0.3, 0.4])

    store.save(c1)
    store.save(c2)

    # File lines
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    payloads = [json.loads(l) for l in lines]
    assert {p["id"] for p in payloads} == {"c1", "c2"}
    assert payloads[0]["embedding"]

    # Reload fresh store
    reloaded = JsonlCandidateStore(path)
    top = reloaded.topk(2)
    assert len(top) == 2
    ids = {c.id for c in top}
    assert ids == {"c1", "c2"}
    # Ensure scores and embeddings survived
    restored = {c.id: c for c in top}
    assert restored["c1"].score == 1.23
    assert restored["c1"].embedding == [0.1, 0.2]

