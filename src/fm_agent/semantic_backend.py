"""Semantic embedding backend using sentence-transformers.

Provides a drop-in EmbeddingBackend implementation that generates dense
semantic vectors for objectives/content and performs cosine similarity search.

This MVP keeps everything in-memory; for large scale move to a vector DB.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Iterable, List, Sequence

try:  # Optional dependency
    from sentence_transformers import SentenceTransformer
except Exception:  # pragma: no cover - dependency missing
    SentenceTransformer = None  # type: ignore

from .embedding_backend import EmbeddingBackend, EmbeddingItem, EmbeddingMatch


def _cosine(a: List[float], b: List[float]) -> float:
    if not a or not b:
        return 0.0
    if len(a) != len(b):  # pragma: no cover - defensive
        raise ValueError("Vector length mismatch")
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class SentenceTransformerBackend(EmbeddingBackend):
    """In-memory dense embedding backend using a SentenceTransformer model.

    Environment variables:
    - FM_AGENT_EMBEDDING_MODEL: model name (default 'sentence-transformers/all-MiniLM-L6-v2')
    - FM_AGENT_EMBEDDING_BATCH: batch size (default 16)
    """

    def __init__(self, model_name: str | None = None, *, batch_size: int | None = None) -> None:
        self._model_name = model_name or os.getenv("FM_AGENT_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
        self._batch_size = batch_size or int(os.getenv("FM_AGENT_EMBEDDING_BATCH", "16"))
        self._model = None
        self._vectors: dict[str, List[float]] = {}
        self._metadata: dict[str, dict] = {}

    def _ensure_model(self) -> None:
        if self._model is None:
            if SentenceTransformer is None:  # pragma: no cover - missing dependency
                raise ImportError("sentence-transformers is not installed")
            self._model = SentenceTransformer(self._model_name)

    def upsert(self, items: Iterable[EmbeddingItem]) -> None:
        items_list = list(items)
        if not items_list:
            return
        texts = [it.text for it in items_list]
        self._ensure_model()
        # Batch encode
        embeddings = self._model.encode(texts, batch_size=self._batch_size, show_progress_bar=False).tolist()
        for it, vec in zip(items_list, embeddings):
            self._vectors[it.id] = vec
            if it.metadata:
                self._metadata.setdefault(it.id, {}).update(it.metadata)

    def delete(self, ids: Sequence[str]) -> None:
        for _id in ids:
            self._vectors.pop(_id, None)
            self._metadata.pop(_id, None)

    def query(self, text: str, *, top_k: int = 5, min_score: float = 0.0) -> List[EmbeddingMatch]:
        if not text or not self._vectors:
            return []
        self._ensure_model()
        q = self._model.encode([text], show_progress_bar=False)[0].tolist()
        scored: List[EmbeddingMatch] = []
        for _id, vec in self._vectors.items():
            sim = _cosine(q, vec)
            if sim < min_score:
                continue
            scored.append(EmbeddingMatch(id=_id, score=float(sim), metadata=self._metadata.get(_id)))
        scored.sort(key=lambda m: m.score, reverse=True)
        return scored[:top_k]

    def count(self) -> int:
        return len(self._vectors)
