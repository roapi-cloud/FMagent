"""Core data structures used across the FM Agent framework."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import time


@dataclass(slots=True)
class Candidate:
    """A candidate solution produced by an agent."""

    id: str
    content: str
    metadata: Dict[str, Any]
    score: Optional[float] = None
    scores: Dict[str, float] = field(default_factory=dict)
    parent_id: Optional[str] = None
    lineage: List[str] = field(default_factory=list)
    artifacts: Dict[str, str] = field(default_factory=dict)
    embedding: List[float] = field(default_factory=list)
    created_at: float = field(default_factory=lambda: time.time())


@dataclass(slots=True)
class AgentTaskSpec:
    """Specification for a task the agent should execute."""

    task_id: str
    objective: str
    context: Dict[str, Any]
    max_steps: int = 10
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AgentRunResult:
    """The result of invoking an agent on a task."""

    task_id: str
    candidates: List[Candidate]
    success: bool
    error: Optional[str] = None
    stats: Dict[str, Any] = field(default_factory=dict)
