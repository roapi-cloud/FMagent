"""Text embedding utilities."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List
import numpy as np


class Embedder(ABC):
    """Abstract base class for text embedders."""

    @abstractmethod
    def embed(self, text: str) -> np.ndarray:
        """Embed a single text into a vector."""
        pass

    @abstractmethod
    def embed_batch(self, texts: List[str]) -> List[np.ndarray]:
        """Embed multiple texts into vectors."""
        pass

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Get the dimension of the embedding vectors."""
        pass


class MockEmbedder(Embedder):
    """Mock embedder for testing purposes."""

    def __init__(self, dimension: int = 384):
        self._dimension = dimension

    def embed(self, text: str) -> np.ndarray:
        """Create a mock embedding based on text hash."""
        import hashlib
        hash_obj = hashlib.md5(text.encode())
        hash_bytes = hash_obj.digest()
        # Convert hash to float values between -1 and 1
        vector = np.array([float(b) / 127.5 - 1.0 for b in hash_bytes[:self._dimension]])
        # Pad or truncate to exact dimension
        if len(vector) < self._dimension:
            vector = np.pad(vector, (0, self._dimension - len(vector)))
        return vector[:self._dimension]

    def embed_batch(self, texts: List[str]) -> List[np.ndarray]:
        """Embed multiple texts."""
        return [self.embed(text) for text in texts]

    @property
    def dimension(self) -> int:
        return self._dimension