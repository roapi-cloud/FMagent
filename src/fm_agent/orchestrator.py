"""Asynchronous orchestrator coordinating multiple agents and candidate storage.

Refactored to support pluggable selection/mutation strategies, multi-metric evaluator,
and timeout + retry with exponential backoff.
"""
from __future__ import annotations

import asyncio
import logging
import math
import time
import json
from dataclasses import replace
from typing import Iterable, List, Sequence, Optional, Any

from .interfaces import GenericAgent
from .models import AgentRunResult, AgentTaskSpec, Candidate
from .store import InMemoryCandidateStore
from .strategies import SelectionStrategy, MutationStrategy
from .evaluator import Evaluator
from .embedding import ensure_embedding

logger = logging.getLogger(__name__)


class FmOrchestrator:
    """Coordinate agents with strategy-driven evolution and robust execution.

    Parameters
    ----------
    agents : Sequence[GenericAgent]
        Active agents used for execution.
    store : InMemoryCandidateStore
        Persistence layer (can be a JSONL subclass).
    evaluator : Evaluator
        Multi-metric evaluator providing a primary score.
    selection_strategy : SelectionStrategy
        Strategy for parent selection.
    mutation_strategy : MutationStrategy
        Strategy to produce new task specs from parents.
    timeout : float
        Per task timeout seconds.
    max_retries : int
        Maximum retry attempts on failure.
    backoff_base : float
        Base seconds for exponential backoff.
    backoff_factor : float
        Multiplier per retry attempt.
    parent_pool_size : int
        Number of parents selected each evolution round.
    """

    def __init__(
        self,
        agents: Sequence[GenericAgent],
        store: InMemoryCandidateStore,
        evaluator: Evaluator,
        selection_strategy: SelectionStrategy,
        mutation_strategy: MutationStrategy,
        *,
        timeout: float = 30.0,
        max_retries: int = 2,
        backoff_base: float = 0.2,
        backoff_factor: float = 2.0,
        parent_pool_size: int = 5,
        manifest_path: Optional[str] = None,
    ) -> None:
        if not agents:
            raise ValueError("At least one agent must be provided")
        self._agents: List[GenericAgent] = list(agents)
        self._store = store
        self._evaluator = evaluator
        self._selection = selection_strategy
        self._mutation = mutation_strategy
        self._timeout = timeout
        self._max_retries = max_retries
        self._backoff_base = backoff_base
        self._backoff_factor = backoff_factor
        self._parent_pool_size = parent_pool_size
        self._fail_counts: dict[str, int] = {}
        # Profiling structure
        self._profiling: dict[str, Any] = {
            "start_time": time.time(),
            "cold_start_latency": None,
            "rounds": [],
            "total_evaluations": 0,
        }
        self._manifest_path = manifest_path

    async def initialize(self) -> None:
        await asyncio.gather(*(agent.warmup() for agent in self._agents))

    async def shutdown(self) -> None:
        await asyncio.gather(*(agent.shutdown() for agent in self._agents))
        if self._manifest_path:
            self._write_manifest()

    async def cold_start(self, base_spec: AgentTaskSpec, variants: Iterable[dict]) -> list[AgentRunResult]:
        t0 = time.perf_counter()
        tasks: list[AgentTaskSpec] = []
        for index, variant in enumerate(variants):
            patch = variant.copy()
            objective = patch.pop("objective", base_spec.objective)
            context = {**base_spec.context, **patch.pop("context", {})}
            max_steps = patch.pop("max_steps", base_spec.max_steps)
            updated = replace(
                base_spec,
                task_id=f"{base_spec.task_id}_var_{index}",
                objective=objective,
                context=context,
                max_steps=max_steps,
                parameters={**base_spec.parameters, **patch.pop("parameters", {})},
            )
            tasks.append(updated)

        results = await asyncio.gather(*(
            self._execute_with_retry(agent, task)
            for agent, task in zip(self._cycle_agents(), tasks)
        ))
        self._persist_results(results)
        self._profiling["cold_start_latency"] = time.perf_counter() - t0
        return results

    async def evolve_round(self, round_id: int) -> list[AgentRunResult]:
        t_round = time.perf_counter()
        parents = list(self._selection.select(self._store, k=self._parent_pool_size))
        if not parents:
            logger.warning("Selection produced no parents; skipping evolution round")
            return []
        specs = self._mutation.mutate(parents, round_id=round_id)
        t_exec = time.perf_counter()
        results = await asyncio.gather(*(
            self._execute_with_retry(agent, spec)
            for agent, spec in zip(self._cycle_agents(), specs)
        ))
        exec_latency = time.perf_counter() - t_exec
        self._persist_results(results)
        round_latency = time.perf_counter() - t_round
        self._profiling["rounds"].append({
            "round": round_id,
            "spec_count": len(specs),
            "execution_latency": exec_latency,
            "round_latency": round_latency,
            "fail_counts": dict(self._fail_counts),
        })
        return results

    def _persist_results(self, results: Sequence[AgentRunResult]) -> None:
        for result in results:
            if not result.success:
                logger.error("Agent run failed for task %s: %s", result.task_id, result.error)
                continue
            for candidate in result.candidates:
                eval_result = self._evaluator.evaluate(candidate)
                candidate.score = eval_result.primary
                candidate.scores = eval_result.metrics
                # ensure embedding so downstream diversity selection has data immediately
                ensure_embedding(candidate)
                self._store.save(candidate)
                self._profiling["total_evaluations"] += 1

    async def _dispatch_task(self, agent: GenericAgent, task: AgentTaskSpec) -> AgentRunResult:
        logger.debug("Dispatching task %s to agent %s", task.task_id, getattr(agent, "name", agent))
        return await agent.run(task)

    async def _execute_with_retry(self, agent: GenericAgent, task: AgentTaskSpec) -> AgentRunResult:
        attempt = 0
        while True:
            attempt += 1
            try:
                return await asyncio.wait_for(self._dispatch_task(agent, task), timeout=self._timeout)
            except Exception as exc:  # pragma: no cover
                err_msg = f"{type(exc).__name__}: {exc}"
                self._fail_counts[agent.name] = self._fail_counts.get(agent.name, 0) + 1
                logger.warning(
                    "Attempt %s failed for task %s on agent %s: %s", attempt, task.task_id, agent.name, err_msg
                )
                if attempt > self._max_retries:
                    return AgentRunResult(task_id=task.task_id, candidates=[], success=False, error=err_msg, stats={"attempts": attempt})
                backoff = self._backoff_base * math.pow(self._backoff_factor, attempt - 1)
                await asyncio.sleep(backoff)

    def _cycle_agents(self) -> Iterable[GenericAgent]:
        while True:
            for agent in self._agents:
                yield agent

    def _write_manifest(self) -> None:
        try:
            best = self._store.topk(1)
            manifest = {
                "start_time": self._profiling.get("start_time"),
                "end_time": time.time(),
                "cold_start_latency": self._profiling.get("cold_start_latency"),
                "rounds": self._profiling.get("rounds"),
                "total_evaluations": self._profiling.get("total_evaluations"),
                "best_candidate_id": best[0].id if best else None,
                "best_score": best[0].score if best else None,
                "best_candidate_content": (best[0].content[:800] if best else None),
                "agent_count": len(self._agents),
                "parent_pool_size": self._parent_pool_size,
                "timeout": self._timeout,
                "max_retries": self._max_retries,
            }
            with open(self._manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
        except Exception as exc:  # pragma: no cover
            logger.error("Failed to write manifest: %s", exc)
