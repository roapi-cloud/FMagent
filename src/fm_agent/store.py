"""Candidate persistence utilities for FM Agent."""
from __future__ import annotations

import os
import re
from typing import Callable, Dict, Iterable, List, Set, Tuple

from .models import Candidate
from .query_interface import StoreQueryMixin, QueryResult, QueryItem, QueryType, SymbolKind
from .embedding import char_ngram_embedding, jaccard_similarity
from .embedding_backend import EmbeddingBackend, InMemoryCharNgramBackend, EmbeddingItem
from .semantic_backend import SentenceTransformerBackend  # optional heavy dependency


class InMemoryCandidateStore:
    """A lightweight candidate store suitable for demos and tests."""

    def __init__(self, embedding_backend: EmbeddingBackend | None = None) -> None:
        self._items: Dict[str, Candidate] = {}
        self._objective_tokens: Dict[str, Set[str]] = {}
        # Pluggable embedding backend (defaults to char n-gram)
        if embedding_backend is not None:
            self._backend = embedding_backend
        else:
            backend_name = os.getenv("FM_AGENT_EMBEDDING_BACKEND", "ngram").lower()
            if backend_name == "sentence" or backend_name == "st":
                try:
                    self._backend = SentenceTransformerBackend()
                except Exception:
                    # Fallback gracefully if dependency missing
                    self._backend = InMemoryCharNgramBackend()
            else:
                self._backend = InMemoryCharNgramBackend()
        # Hybrid weight (vector vs token) configurable via env
        self._hybrid_vector_weight = float(os.getenv("HYBRID_VECTOR_WEIGHT", "0.7"))
        self._hybrid_token_weight = 1.0 - self._hybrid_vector_weight

    def save(self, candidate: Candidate) -> None:
        self._items[candidate.id] = candidate
        self._index_objective(candidate)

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

    def similar_objective(
        self,
        question: str,
        *,
        top_k: int = 5,
        min_similarity: float = 0.0,
    ) -> List[Tuple[Candidate, float]]:
        """Return candidates with objectives most similar to the given question.

        Delegates to embedding backend for vector retrieval, then applies token
        overlap boosting (hybrid approach) preserving past behavior.
        """
        if not question or self._backend.count() == 0:
            return []
        query_tokens = _tokenize(question)
        # We apply min_similarity after hybrid boosting; backend min_score set to 0 to avoid premature filtering.
        raw_matches = self._backend.query(question, top_k=max(top_k * 3, top_k), min_score=0.0)
        scored: List[Tuple[Candidate, float]] = []
        for match in raw_matches:
            candidate = self._items.get(match.id)
            if not candidate:
                continue
            base = match.score
            if query_tokens:
                tokens = self._objective_tokens.get(match.id, set())
                token_sim = _token_jaccard(query_tokens, tokens)
                if token_sim > 0:
                    final = self._hybrid_vector_weight * base + self._hybrid_token_weight * token_sim
                else:
                    final = 0.5 * base  # slight penalty when no token overlap
            else:
                final = base
            if final >= min_similarity:
                scored.append((candidate, final))
        scored.sort(key=lambda t: t[1], reverse=True)
        return scored[:top_k]

    def _index_objective(self, candidate: Candidate) -> None:
        objective = candidate.metadata.get("objective") if candidate.metadata else None
        if not objective:
            self._objective_tokens.pop(candidate.id, None)
            return
        self._objective_tokens[candidate.id] = _tokenize(objective)
        # Upsert into backend
        self._backend.upsert([EmbeddingItem(id=candidate.id, text=objective, metadata={"objective": objective})])


class CandidateStoreWithQuery(InMemoryCandidateStore, StoreQueryMixin):
    """In-memory candidate store extended with unified query capabilities.

    Adds convenience methods to ingest query results directly as Candidate objects.
    """

    def ingest_query_result(self, result: QueryResult, *, score_from: str | None = None) -> List[Candidate]:
        """Convert a QueryResult into Candidate objects and persist them.

        Parameters
        ----------
        result : QueryResult
            The unified query result to ingest.
        score_from : str | None
            Optional key inside QueryItem.extra to derive score (fallback to item.score).

        Returns
        -------
        List[Candidate]
            The list of Candidate objects saved.
        """
        saved: List[Candidate] = []
        # Deduplicate by (file_path, start_line, end_line, provider, kind)
        unique_map: Dict[tuple, Candidate] = {}
        for idx, item in enumerate(result.items):
            # Skip pure error items with no location information but keep as minimal candidate
            key = (
                item.file_path,
                item.start_line,
                item.end_line,
                item.provider,
                item.kind,
            )
            score = item.score
            if score is None and score_from and score_from in item.extra:
                raw = item.extra.get(score_from)
                if isinstance(raw, (int, float)):
                    score = float(raw)
            if key in unique_map:
                # Merge: accumulate identifiers/snippets/extra
                existing = unique_map[key]
                # Merge snippet (append if different)
                new_snippet = item.snippet
                if new_snippet and new_snippet != existing.metadata.get("snippet"):
                    combined = (existing.metadata.get("snippet") or "") + "\n" + new_snippet
                    existing.metadata["snippet"] = combined.strip()
                # Merge extra dict shallowly
                merged_extra = existing.metadata.get("extra", {}) or {}
                for k, v in item.extra.items():
                    if k not in merged_extra:
                        merged_extra[k] = v
                existing.metadata["extra"] = merged_extra
                # Update score if new score higher
                if score is not None and (existing.score is None or score > existing.score):
                    existing.score = score
                continue
            cid = f"query-{result.request.query_type}-{item.provider}-{idx}"
            metadata = {
                "provider": item.provider,
                "kind": item.kind,
                "identifier": item.identifier,
                "file_path": item.file_path,
                "start_line": item.start_line,
                "end_line": item.end_line,
                "snippet": item.snippet,
                "extra": item.extra,
                "query_type": result.request.query_type.value,
            }
            content_parts = []
            if item.snippet:
                content_parts.append(item.snippet)
            if item.file_path and item.start_line is not None:
                content_parts.append(f"@{item.file_path}:{item.start_line}-{item.end_line}")
            if not content_parts:
                content_parts.append(item.identifier)
            content = "\n".join(content_parts)
            candidate = Candidate(id=cid, content=content, score=score, parent_id=None, metadata=metadata)
            self.save(candidate)
            unique_map[key] = candidate
        saved.extend(unique_map.values())
        return saved

    # Convenience wrappers combining query + ingest
    def add_symbol_results(self, identifier: str, *, path: str, kind: SymbolKind, print_body: bool = False, top_k: int = 5) -> List[Candidate]:
        result = self.unified_query_symbols(identifier, path=path, kind=kind, print_body=print_body, top_k=top_k)
        return self.ingest_query_result(result)

    def add_text_search(self, keyword: str, *, path: str, top_k: int = 10) -> List[Candidate]:
        result = self.unified_search_text(keyword, path=path, top_k=top_k)
        return self.ingest_query_result(result)

    def add_dev_knowledge(self, instance_id: str, *, role: str = "decoder", allow_generate: bool = False) -> List[Candidate]:
        result = self.unified_dev_knowledge(instance_id, role=role, allow_generate=allow_generate)
        return self.ingest_query_result(result, score_from="relevance_score")


def _tokenize(text: str) -> Set[str]:
    if not text:
        return set()
    return {token for token in re.split(r"\W+", text.lower()) if token}


def _token_jaccard(a: Set[str], b: Set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    intersection = len(a & b)
    union = len(a | b) or 1
    return intersection / union
