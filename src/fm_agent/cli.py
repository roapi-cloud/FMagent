"""Command line interface for running FM Agent orchestration."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click
import yaml

from . import (
    FmOrchestrator,
    SimpleLocalAgent,
    InMemoryCandidateStore,
    JsonlCandidateStore,
    DeapMutationEngine,
    TopKSelection,
    DiversityAwareTopKSelection,
    CompositeEvaluator,
    LengthKeywordEvaluator,
    MockLLMJudgeEvaluator,
)


def _resolve_store(output: Optional[str]):
    if output:
        return JsonlCandidateStore(output)
    return InMemoryCandidateStore()


def _build_selection(cfg: dict):
    sel_type = cfg.get("type", "topk")
    if sel_type == "topk":
        return TopKSelection(k=int(cfg.get("k", 3)))
    if sel_type == "diversity_topk":
        return DiversityAwareTopKSelection(
            k=int(cfg.get("k", 3)),
            score_weight=float(cfg.get("score_weight", 0.7)),
            diversity_weight=float(cfg.get("diversity_weight", 0.3)),
        )
    raise click.ClickException(f"Unknown selection strategy: {sel_type}")


def _build_evaluator(cfg: dict):
    evaluators = []
    if kw := cfg.get("length_keyword"):
        evaluators.append(
            LengthKeywordEvaluator(keywords=kw.get("keywords", []), length_weight=kw.get("length_weight", 0.5))
        )
    if cfg.get("mock_llm_judge", True):
        evaluators.append(MockLLMJudgeEvaluator())
    if not evaluators:
        raise click.ClickException("At least one evaluator must be configured")
    return CompositeEvaluator(evaluators)


def _build_mutation(cfg: dict):
    phrases = cfg.get("phrases") or [
        "Refine details",
        "Clarify risks",
        "Outline timeline",
        "Add metrics",
    ]
    return DeapMutationEngine(
        phrases,
        population_size=int(cfg.get("population_size", 8)),
        generations=int(cfg.get("generations", 2)),
    )


@click.command()
@click.option("--config", "config_path", type=click.Path(exists=True), required=False, help="YAML config file")
@click.option("--output", type=click.Path(), help="Optional JSONL output path")
@click.option("--rounds", type=int, default=2, help="Number of evolution rounds")
@click.option("--verbose", is_flag=True, help="Enable verbose logging")
@click.option("--print-best", is_flag=True, help="Print best candidate JSON at end")
def run(config_path: Optional[str], output: Optional[str], rounds: int, verbose: bool, print_best: bool):  # pragma: no cover - CLI wiring
    import logging, asyncio

    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO)

    cfg: dict = {}
    if config_path:
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}

    store = _resolve_store(output)
    selection = _build_selection(cfg.get("selection", {}))
    evaluator = _build_evaluator(cfg.get("evaluator", {}))
    mutation = _build_mutation(cfg.get("mutation", {}))

    agent = SimpleLocalAgent()

    orchestrator = FmOrchestrator(
        [agent],
        store,
        evaluator=evaluator,
        selection_strategy=selection,
        mutation_strategy=mutation,
        timeout=float(cfg.get("timeout", 10.0)),
        max_retries=int(cfg.get("max_retries", 2)),
        parent_pool_size=int(cfg.get("parent_pool_size", 3)),
    )

    async def _run():
        from .models import AgentTaskSpec

        await orchestrator.initialize()
        base_spec = AgentTaskSpec(
            task_id="cli_base",
            objective=cfg.get("objective", "Draft a plan for evolving the project."),
            context=cfg.get("context", {}),
            parameters=cfg.get("parameters", {}),
        )
        variants = cfg.get("variants", [
            {"objective": "Provide a concise variant"},
            {"objective": "Provide a detailed variant"},
        ])
        await orchestrator.cold_start(base_spec, variants)
        for r in range(1, rounds + 1):
            await orchestrator.evolve_round(r)
        best = store.topk(1)
        if best and print_best:
            print(json.dumps({
                "id": best[0].id,
                "score": best[0].score,
                "scores": best[0].scores,
                "content": best[0].content,
            }, ensure_ascii=False, indent=2))
        await orchestrator.shutdown()

    asyncio.run(_run())


if __name__ == "__main__":  # pragma: no cover
    run()
