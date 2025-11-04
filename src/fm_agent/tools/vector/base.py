"""Base classes and interfaces for vector storage."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import numpy as np


@dataclass
class VectorEntry:
    """Represents a vector entry with metadata."""
    id: str
    vector: np.ndarray
    metadata: Dict[str, Any]
    content: str

    def __post_init__(self):
        """Ensure vector is numpy array."""
        if not isinstance(self.vector, np.ndarray):
            self.vector = np.array(self.vector)


class VectorStore(ABC):
    """Abstract base class for vector storage backends."""

    @abstractmethod
    def add(self, entry: VectorEntry) -> None:
        """Add a single vector entry."""
        pass

    @abstractmethod
    def add_batch(self, entries: List[VectorEntry]) -> None:
        """Add multiple vector entries."""
        pass

    @abstractmethod
    def search(self, query_vector: np.ndarray, limit: int = 10) -> List[VectorEntry]:
        """Search for similar vectors."""
        pass

    @abstractmethod
    def get(self, entry_id: str) -> Optional[VectorEntry]:
        """Get a vector entry by ID."""
        pass

    @abstractmethod
    def delete(self, entry_id: str) -> bool:
        """Delete a vector entry by ID."""
        pass

    @abstractmethod
    def count(self) -> int:
        """Get the total number of entries."""
        pass

    @abstractmethod
    def clear(self) -> None:
        """Clear all entries."""
        pass

    @abstractmethod
    def persist(self) -> None:
        """Persist the vector store to disk."""
        pass

    @abstractmethod
    def load(self) -> None:
        """Load the vector store from disk."""
        pass