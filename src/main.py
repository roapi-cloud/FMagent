"""Minimal runnable demo for the FM Agent framework."""
from __future__ import annotations

import asyncio
import logging
import os
import json
import dotenv

from fm_agent import (
    AgentTaskSpec,
    DeapMutationEngine,
    FmOrchestrator,
    InMemoryCandidateStore,
    OpenAILitellmGeneratingAgent,
    DeepseekLitellmGeneratingAgent,
    TopKSelection,
    CompositeEvaluator,
    LengthKeywordEvaluator,
    MockLLMJudgeEvaluator,
    OpenAILitellmEvaluator,
    DeepseekLitellmEvaluator,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("fm-agent-demo")


async def main() -> None:
    dotenv.load_dotenv()
    openai_key = os.getenv("OPENAI_API_KEY")
    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    if deepseek_key and not openai_key:
        model_name = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        agent = DeepseekLitellmGeneratingAgent(model=model_name, temperatures=(0.2,0.7), dry_run=False)
        eval_llm = DeepseekLitellmEvaluator(model=model_name, dry_run=False)
    else:
        model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        agent = OpenAILitellmGeneratingAgent(model=model_name, temperatures=(0.2,0.7), dry_run=not openai_key)
        eval_llm = OpenAILitellmEvaluator(model=model_name, dry_run=not openai_key)
    mutation_engine = DeapMutationEngine(
        [
            "Add concrete evaluation metrics",
            "Prioritize risk mitigation",
            "Detail rollout timeline",
            "Mention tooling automation",
        ]
    )
    store = InMemoryCandidateStore()
    evaluator = CompositeEvaluator([
        LengthKeywordEvaluator(keywords=["plan", "automation"]),
        MockLLMJudgeEvaluator(),
        eval_llm,
    ])
    selection = TopKSelection(k=1)
    manifest_path = os.getenv("MANIFEST_PATH", "run_manifest.json")
    orchestrator = FmOrchestrator(
        [agent],
        store,
        evaluator=evaluator,
        selection_strategy=selection,
        mutation_strategy=mutation_engine,
        timeout=10.0,
        max_retries=2,
        parent_pool_size=1,
        manifest_path=manifest_path,
    )

    await orchestrator.initialize()

    base_spec = AgentTaskSpec(
        task_id="demo_task",
        objective="Draft an initial plan for automating code evolution.",
        context={"project_path": "./"},
        parameters={"temperature": 0.3, "provider_model": model_name},
    )

    variants = [
        {"objective": "Draft a concise plan focusing on tooling setup."},
        {"objective": "Draft a risk assessment for the automation plan."},
    ]

    try:
        logger.info("Running cold start phase")
        await orchestrator.cold_start(base_spec, variants)

        for round_id in range(1, 3):
            logger.info("Starting evolution round %s", round_id)
            results = await orchestrator.evolve_round(round_id)
            logger.info("Round %s produced %d task results", round_id, len(results))

        best = store.topk(1)
        if best:
            candidate = best[0]
            summary = {
                "best_id": candidate.id,
                "best_score": candidate.score,
                "metrics": candidate.scores,
                "snippet": candidate.content[:300],
                "manifest_path": manifest_path,
            }
            logger.info("Summary: %s", json.dumps(summary, ensure_ascii=False))
        else:
            logger.warning("No candidates generated")
    finally:
        await orchestrator.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
