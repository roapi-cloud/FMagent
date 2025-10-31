"""JSONL persistent candidate store implementation."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .models import Candidate
from .store import InMemoryCandidateStore


class JsonlCandidateStore(InMemoryCandidateStore):
    def __init__(self, path: str | Path) -> None:
        super().__init__()
        self._path = Path(path)
        if self._path.exists():
            self._load()

    def save(self, candidate: Candidate) -> None:  # type: ignore[override]
        super().save(candidate)
        self._append(candidate)

    def bulk_save(self, candidates: Iterable[Candidate]) -> None:  # type: ignore[override]
        for c in candidates:
            self.save(c)

    def _append(self, candidate: Candidate) -> None:
        line = json.dumps(self._to_dict(candidate), ensure_ascii=False)
        with self._path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    def _load(self) -> None:
        with self._path.open("r", encoding="utf-8") as f:
            for line in f:
                data = json.loads(line)
                candidate = self._from_dict(data)
                super().save(candidate)

    def _to_dict(self, candidate: Candidate) -> dict:
        return {
            "id": candidate.id,
            "content": candidate.content,
            "metadata": candidate.metadata,
            "score": candidate.score,
            "scores": candidate.scores,
            "parent_id": candidate.parent_id,
            "lineage": candidate.lineage,
            "artifacts": candidate.artifacts,
            "embedding": candidate.embedding,
            "created_at": candidate.created_at,
        }

    def _from_dict(self, data: dict) -> Candidate:
        return Candidate(
            id=data["id"],
            content=data["content"],
            metadata=data.get("metadata", {}),
            score=data.get("score"),
            scores=data.get("scores", {}),
            parent_id=data.get("parent_id"),
            lineage=data.get("lineage", []),
            artifacts=data.get("artifacts", {}),
            embedding=data.get("embedding", []),
            created_at=data.get("created_at"),
        )
