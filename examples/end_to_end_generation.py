"""End-to-end example: multi-variant LLM generation + evaluation + manifest.

Run:
    python examples/end_to_end_generation.py
Optionally set environment variables:
    OPENAI_API_KEY=sk-... (for real generation/eval)
    MANIFEST_PATH=custom_manifest.json
"""
from __future__ import annotations

import asyncio
import os
import json
import logging
import dotenv

import sys, pathlib
SRC_PATH = pathlib.Path(__file__).resolve().parents[1] / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from fm_agent import (
    AgentTaskSpec,
    FmOrchestrator,
    InMemoryCandidateStore,
    DeapMutationEngine,
    TopKSelection,
    CompositeEvaluator,
    LengthKeywordEvaluator,
    MockLLMJudgeEvaluator,
    OpenAILitellmGeneratingAgent,
    OpenAILitellmEvaluator,
    DeepseekLitellmGeneratingAgent,
    DeepseekLitellmEvaluator,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("fm-agent-example")

async def run() -> None:
    # Load .env for API keys
    dotenv.load_dotenv()
    deepseek_key = os.getenv("DEEPSEEK_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")
    if deepseek_key and not openai_key:
        model_name = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        gen_agent = DeepseekLitellmGeneratingAgent(model=model_name, temperatures=(0.2, 0.6, 1.0), dry_run=False)
        eval_llm = DeepseekLitellmEvaluator(model=model_name, dry_run=False)
    else:
        model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        gen_agent = OpenAILitellmGeneratingAgent(model=model_name, temperatures=(0.2, 0.6, 1.0), dry_run=not openai_key)
        eval_llm = OpenAILitellmEvaluator(model=model_name, dry_run=not openai_key)

    evaluator = CompositeEvaluator([
        LengthKeywordEvaluator(keywords=["plan", "risk", "metric"]),
        MockLLMJudgeEvaluator(),
        eval_llm,
    ])

    selection = TopKSelection(k=2)
    mutation = DeapMutationEngine(["Refine", "Add metrics", "Clarify risks", "Improve structure"], generations=1, population_size=4)
    store = InMemoryCandidateStore()

    manifest_path = os.getenv("MANIFEST_PATH", str(SRC_PATH.parent / "examples" / "example_manifest.json"))
    orch = FmOrchestrator(
        [gen_agent],
        store,
        evaluator=evaluator,
        selection_strategy=selection,
        mutation_strategy=mutation,
        parent_pool_size=1,
        manifest_path=manifest_path,
    )

    await orch.initialize()
    base = AgentTaskSpec(task_id="ex_base", objective="设计一个代码质量持续改进的行动计划", context={}, parameters={"provider_model": model_name})
    # More initial variants for richer search
    variants = [
        {"objective": "给一个聚焦测试覆盖率提升的计划"},
        {"objective": "给一个聚焦性能优化和监控的计划"},
        {"objective": "给一个聚焦风险治理和回滚策略的计划"},
        {"objective": "给一个聚焦可观测性指标体系的计划"},
    ]
    await orch.cold_start(base, variants)
    # Multiple evolution rounds (can override via env ROUNDS)
    rounds = int(os.getenv("ROUNDS", "3"))
    for r in range(1, rounds + 1):
        await orch.evolve_round(r)
    top = store.topk(5)
    if top:
        best = top[0]
        logger.info("Best score=%.3f id=%s", best.score, best.id)
        logger.info("Best full content:\n%s", best.content)
        logger.info("Top candidates summary:")
        for i, c in enumerate(top, 1):
            logger.info("%d) score=%.3f id=%s\n%s", i, c.score, c.id, c.content[:300].replace('\n',' '))
    else:
        logger.warning("No candidates produced.")
    await orch.shutdown()
    logger.info("Manifest written to %s", manifest_path)
    if os.path.exists(manifest_path):
        manifest_data = json.load(open(manifest_path, 'r', encoding='utf-8'))
        # Show only keys + truncated best candidate id for brevity
        preview = {
            k: manifest_data.get(k) for k in ["start_time", "end_time", "cold_start_latency", "total_evaluations", "best_candidate_id", "best_score"]
        }
        preview["best_candidate_content_head"] = (manifest_data.get("best_candidate_content") or "")[:160]
        logger.info("Manifest preview: %s", json.dumps(preview, ensure_ascii=False))

if __name__ == "__main__":
    asyncio.run(run())
