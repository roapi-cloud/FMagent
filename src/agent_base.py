"""Backward-compatible entry points for FM Agent abstractions."""

from fm_agent import (
	AgentRunResult,
	AgentTaskSpec,
	Candidate,
	FmOrchestrator,
	GenericAgent,
	InMemoryCandidateStore,
	SimpleLocalAgent,
)

__all__ = [
	"AgentRunResult",
	"AgentTaskSpec",
	"Candidate",
	"FmOrchestrator",
	"GenericAgent",
	"InMemoryCandidateStore",
	"SimpleLocalAgent",
]
