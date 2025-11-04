"""Base classes for the case knowledge base system."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path


@dataclass
class ProblemCase:
    """Represents a problem-solution case in the knowledge base."""

    id: str
    problem_description: str
    solution: str
    tags: List[str] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    similarity_score: float = 0.0  # Used for retrieval ranking

    def to_dict(self) -> Dict[str, Any]:
        """Convert case to dictionary for serialization."""
        return {
            "id": self.id,
            "problem_description": self.problem_description,
            "solution": self.solution,
            "tags": self.tags,
            "context": self.context,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "similarity_score": self.similarity_score,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProblemCase":
        """Create case from dictionary."""
        return cls(
            id=data["id"],
            problem_description=data["problem_description"],
            solution=data["solution"],
            tags=data.get("tags", []),
            context=data.get("context", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            similarity_score=data.get("similarity_score", 0.0),
        )


class CaseProvider(ABC):
    """Abstract base class for case storage and retrieval providers."""

    @abstractmethod
    async def store_case(self, case: ProblemCase) -> bool:
        """Store a new case in the knowledge base."""
        pass

    @abstractmethod
    async def get_case(self, case_id: str) -> Optional[ProblemCase]:
        """Retrieve a case by its ID."""
        pass

    @abstractmethod
    async def search_cases(
        self,
        query: str,
        tags: Optional[List[str]] = None,
        limit: int = 10
    ) -> List[ProblemCase]:
        """Search for cases by query and optional tags."""
        pass

    @abstractmethod
    async def find_similar_cases(
        self,
        problem_description: str,
        limit: int = 5
    ) -> List[ProblemCase]:
        """Find cases similar to the given problem description."""
        pass

    @abstractmethod
    async def update_case(self, case_id: str, updates: Dict[str, Any]) -> bool:
        """Update an existing case."""
        pass

    @abstractmethod
    async def delete_case(self, case_id: str) -> bool:
        """Delete a case from the knowledge base."""
        pass

    @abstractmethod
    async def list_cases(
        self,
        tags: Optional[List[str]] = None,
        limit: int = 50
    ) -> List[ProblemCase]:
        """List cases, optionally filtered by tags."""
        pass