"""Candidate persistence utilities for FM Agent."""
from __future__ import annotations

from typing import Callable, Dict, Iterable, List

from .models import Candidate


class InMemoryCandidateStore:
    """A lightweight candidate store suitable for demos and tests."""

    def __init__(self) -> None:
        self._items: Dict[str, Candidate] = {}

    def save(self, candidate: Candidate) -> None:
        self._items[candidate.id] = candidate

    def bulk_save(self, candidates: Iterable[Candidate]) -> None:
        for candidate in candidates:
            self.save(candidate)

    def topk(self, k: int) -> List[Candidate]:
        ordered = sorted(
            self._items.values(),
            key=lambda item: item.score if item.score is not None else float("-inf"),
            reverse=True,
        )
        return ordered[:k]

    def by_parent(self, parent_id: str) -> List[Candidate]:
        return [candidate for candidate in self._items.values() if candidate.parent_id == parent_id]

    def all(self) -> List[Candidate]:
        return list(self._items.values())

    def filter(self, predicate: Callable[[Candidate], bool]) -> List[Candidate]:
        return [candidate for candidate in self._items.values() if predicate(candidate)]
