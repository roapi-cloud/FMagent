"""Base classes for edit plugins."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class EditResult:
    """Unified result for edit operations."""
    success: bool
    message: str
    path: str
    operation: str
    content: Optional[str] = None
    old_content: Optional[str] = None
    new_content: Optional[str] = None
    lint_results: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None


class EditPlugin(ABC):
    """Base class for edit plugins."""

    @abstractmethod
    def name(self) -> str:
        """Plugin name."""
        pass

    @abstractmethod
    def pre_edit(self, path: Path, operation: str, **kwargs) -> None:
        """Called before edit operation."""
        pass

    @abstractmethod
    def post_edit(self, path: Path, operation: str, result: EditResult, **kwargs) -> None:
        """Called after edit operation."""
        pass