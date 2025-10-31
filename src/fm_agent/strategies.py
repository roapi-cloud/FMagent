"""Strategy abstractions for selection and mutation."""
from __future__ import annotations

from typing import Protocol, Sequence, List
from dataclasses import dataclass

from .models import Candidate, AgentTaskSpec
from .embedding import ensure_embedding, diversity_score
from .store import InMemoryCandidateStore


class SelectionStrategy(Protocol):
    def select(self, store: InMemoryCandidateStore, k: int) -> Sequence[Candidate]: ...


class MutationStrategy(Protocol):
    def mutate(self, parents: Sequence[Candidate], round_id: int) -> List[AgentTaskSpec]: ...


@dataclass(slots=True)
class TopKSelection:
    k: int

    def select(self, store: InMemoryCandidateStore, k: int | None = None) -> Sequence[Candidate]:
        actual_k = k or self.k
        return store.topk(actual_k)


@dataclass(slots=True)
class RoundRobinSelection:
    k: int

    def select(self, store: InMemoryCandidateStore, k: int | None = None) -> Sequence[Candidate]:
        actual_k = k or self.k
        items = list(store.all())
        return items[:actual_k]


@dataclass(slots=True)
class DiversityAwareTopKSelection:
    """Select top-k candidates balancing score and diversity.

    Computes a composite value = score_weight*normalized_score + diversity_weight*diversity
    where diversity is average dissimilarity to already selected set.
    """
    k: int
    score_weight: float = 0.7
    diversity_weight: float = 0.3

    def select(self, store: InMemoryCandidateStore, k: int | None = None) -> Sequence[Candidate]:  # type: ignore[override]
        actual_k = k or self.k
        all_items = list(store.all())
        if not all_items:
            return []
        # Ensure embeddings
        for c in all_items:
            ensure_embedding(c)
        # Normalize scores
        scores = [c.score or 0.0 for c in all_items]
        max_score = max(scores) or 1.0
        selected: List[Candidate] = []
        remaining = set(all_items)
        while remaining and len(selected) < actual_k:
            best_candidate = None
            best_value = -1.0
            for cand in list(remaining):
                norm_score = (cand.score or 0.0) / max_score
                div = diversity_score(cand, selected)
                value = self.score_weight * norm_score + self.diversity_weight * div
                if value > best_value:
                    best_value = value
                    best_candidate = cand
            if best_candidate is None:  # pragma: no cover - defensive
                break
            selected.append(best_candidate)
            remaining.remove(best_candidate)
        return selected
