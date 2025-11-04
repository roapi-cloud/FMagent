"""Embedding backend abstraction for pluggable vector similarity search.

Defines a lightweight protocol used by candidate stores to perform semantic or
lexical similarity queries over text objectives. The default implementation is
an in-memory character n-gram backend; additional backends (e.g. Chroma) can be
added without changing store logic.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Protocol, Sequence


@dataclass
class EmbeddingItem:
    id: str
    text: str  # raw objective or content used for embedding
    metadata: dict | None = None


@dataclass
class EmbeddingMatch:
    id: str
    score: float
    metadata: dict | None = None


class EmbeddingBackend(Protocol):
    """Protocol every embedding backend must implement."""

    def upsert(self, items: Iterable[EmbeddingItem]) -> None:
        """Insert or update items in the index."""
        ...

    def delete(self, ids: Sequence[str]) -> None:
        """Remove items from the index if they exist."""
        ...

    def query(self, text: str, *, top_k: int = 5, min_score: float = 0.0) -> List[EmbeddingMatch]:
        """Return top_k most similar items to the given text."""
        ...

    def count(self) -> int:
        """Return number of indexed items."""
        ...


# ---------------- In-memory character n-gram backend -----------------
from collections import defaultdict
from .embedding import char_ngram_embedding, jaccard_similarity


class InMemoryCharNgramBackend:
    """Lightweight backend using character n-gram presence (Jaccard) similarity.

    Intended for demos and small datasets (< a few thousand items).
    """

    def __init__(self, n: int = 3, dim: int = 64) -> None:
        self._n = n
        self._dim = dim
        self._embeddings: dict[str, List[float]] = {}
        self._metadata: dict[str, dict] = defaultdict(dict)

    def upsert(self, items: Iterable[EmbeddingItem]) -> None:
        for item in items:
            vec = char_ngram_embedding(item.text, n=self._n, top_k=self._dim)
            self._embeddings[item.id] = vec
            if item.metadata:
                self._metadata[item.id].update(item.metadata)

    def delete(self, ids: Sequence[str]) -> None:
        for _id in ids:
            self._embeddings.pop(_id, None)
            self._metadata.pop(_id, None)

    def query(self, text: str, *, top_k: int = 5, min_score: float = 0.0) -> List[EmbeddingMatch]:
        if not text or not self._embeddings:
            return []
        qvec = char_ngram_embedding(text, n=self._n, top_k=self._dim)
        scored: List[EmbeddingMatch] = []
        for _id, vec in self._embeddings.items():
            sim = jaccard_similarity(qvec, vec)
            if sim < min_score:
                continue
            scored.append(EmbeddingMatch(id=_id, score=sim, metadata=self._metadata.get(_id)))
        scored.sort(key=lambda m: m.score, reverse=True)
        return scored[:top_k]

    def count(self) -> int:
        return len(self._embeddings)


# ---------------- Future backend stubs -----------------
class ChromaBackend:
    """Stub for future Chroma integration.

    Implementation will wrap a chromadb.Client and manage a collection.
    """

    def __init__(self, collection_name: str = "fm_agent_objectives") -> None:
        self.collection_name = collection_name
        raise NotImplementedError("Chroma backend not yet implemented")

    def upsert(self, items: Iterable[EmbeddingItem]) -> None:  # pragma: no cover - stub
        raise NotImplementedError

    def delete(self, ids: Sequence[str]) -> None:  # pragma: no cover - stub
        raise NotImplementedError

    def query(self, text: str, *, top_k: int = 5, min_score: float = 0.0) -> List[EmbeddingMatch]:  # pragma: no cover - stub
        raise NotImplementedError

    def count(self) -> int:  # pragma: no cover - stub
        raise NotImplementedError
