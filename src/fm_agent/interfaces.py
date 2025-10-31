"""Interfaces and protocols for agents within the FM Agent framework."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from .models import AgentRunResult, AgentTaskSpec


@runtime_checkable
class GenericAgent(Protocol):
    """Protocol defining the minimal interface for all agents."""

    name: str

    async def warmup(self) -> None:
        """Prepare resources prior to handling any tasks."""

    async def run(self, task: AgentTaskSpec) -> AgentRunResult:
        """Execute the task and return the resulting candidates."""

    async def run_batch(self, tasks: list[AgentTaskSpec]) -> list[AgentRunResult]:
        """Run multiple tasks. Implementations may fall back to sequential execution."""

    async def shutdown(self) -> None:
        """Release any held resources."""

    def supports_batch(self) -> bool:
        """Whether the agent can natively process batches."""


class AgentError(Exception):
    """Base exception for agent-related errors."""


class WarmupError(AgentError):
    """Raised when an agent fails during warmup."""


class ExecutionError(AgentError):
    """Raised when task execution fails irrecoverably."""
