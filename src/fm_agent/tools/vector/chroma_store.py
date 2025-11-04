"""Chroma-based vector store implementation."""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Dict, Any
import numpy as np

from .base import VectorStore, VectorEntry


class ChromaVectorStore(VectorStore):
    """Chroma-based persistent vector store."""

    def __init__(self, collection_name: str = "fm_agent_vectors", persist_directory: Optional[Path] = None):
        """
        Initialize Chroma vector store.

        Args:
            collection_name: Name of the Chroma collection
            persist_directory: Directory to persist the store (None for in-memory)
        """
        self.collection_name = collection_name
        self.persist_directory = persist_directory

        # Lazy import to avoid dependency issues
        try:
            import chromadb
        except ImportError:
            raise ImportError("chromadb is required for ChromaVectorStore. Install with: pip install chromadb")

        # Initialize Chroma client with new API
        if persist_directory:
            persist_directory.mkdir(parents=True, exist_ok=True)
            self.client = chromadb.PersistentClient(path=str(persist_directory))
        else:
            self.client = chromadb.EphemeralClient()

        # Get or create collection
        try:
            self.collection = self.client.get_collection(name=collection_name)
        except Exception:
            # Collection doesn't exist, create it
            self.collection = self.client.create_collection(name=collection_name)

    def add(self, entry: VectorEntry) -> None:
        """Add a single vector entry."""
        self.collection.add(
            ids=[entry.id],
            embeddings=[entry.vector.tolist()],
            metadatas=[entry.metadata],
            documents=[entry.content]
        )

    def add_batch(self, entries: List[VectorEntry]) -> None:
        """Add multiple vector entries."""
        if not entries:
            return

        ids = [entry.id for entry in entries]
        embeddings = [entry.vector.tolist() for entry in entries]
        metadatas = [entry.metadata for entry in entries]
        documents = [entry.content for entry in entries]

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents
        )

    def search(self, query_vector: np.ndarray, limit: int = 10) -> List[VectorEntry]:
        """Search for similar vectors."""
        results = self.collection.query(
            query_embeddings=[query_vector.tolist()],
            n_results=limit,
            include=["embeddings", "metadatas", "documents"]
        )

        entries = []
        if results["ids"] and results["ids"][0]:
            for i, entry_id in enumerate(results["ids"][0]):
                vector = np.array(results["embeddings"][0][i]) if results["embeddings"] else np.array([])
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                content = results["documents"][0][i] if results["documents"] else ""

                entries.append(VectorEntry(
                    id=entry_id,
                    vector=vector,
                    metadata=metadata,
                    content=content
                ))

        return entries

    def get(self, entry_id: str) -> Optional[VectorEntry]:
        """Get a vector entry by ID."""
        try:
            result = self.collection.get(
                ids=[entry_id],
                include=["embeddings", "metadatas", "documents"]
            )

            if result["ids"]:
                vector = np.array(result["embeddings"][0]) if result["embeddings"] else np.array([])
                metadata = result["metadatas"][0] if result["metadatas"] else {}
                content = result["documents"][0] if result["documents"] else ""

                return VectorEntry(
                    id=result["ids"][0],
                    vector=vector,
                    metadata=metadata,
                    content=content
                )
        except Exception:
            pass

        return None

    def delete(self, entry_id: str) -> bool:
        """Delete a vector entry by ID."""
        try:
            self.collection.delete(ids=[entry_id])
            return True
        except Exception:
            return False

    def count(self) -> int:
        """Get the total number of entries."""
        return self.collection.count()

    def clear(self) -> None:
        """Clear all entries."""
        # Delete and recreate collection
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception:
            pass  # Collection might not exist

        self.collection = self.client.create_collection(name=self.collection_name)

    def persist(self) -> None:
        """Persist the vector store to disk."""
        if self.persist_directory:
            # Chroma automatically persists when using PersistentClient
            # No explicit persist call needed in new API
            pass
        else:
            raise ValueError("Cannot persist in-memory store. Provide persist_directory during initialization.")

    def load(self) -> None:
        """Load the vector store from disk."""
        if self.persist_directory and self.persist_directory.exists():
            # Chroma automatically loads when using PersistentClient
            pass
        else:
            raise ValueError("Cannot load store. persist_directory not set or doesn't exist.")

    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection."""
        return {
            "name": self.collection_name,
            "count": self.count(),
            "persist_directory": str(self.persist_directory) if self.persist_directory else None,
        }