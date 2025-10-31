from __future__ import annotations

import asyncio
import importlib
import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Type
from uuid import uuid4

from fm_agent import (
    AgentTaskSpec,
    CompositeEvaluator,
    DeapMutationEngine,
    DeepseekLitellmEvaluator,
    DeepseekLitellmGeneratingAgent,
    FmOrchestrator,
    InMemoryCandidateStore,
    LengthKeywordEvaluator,
    MockLLMJudgeEvaluator,
    OpenAILitellmEvaluator,
    OpenAILitellmGeneratingAgent,
    TopKSelection,
)
from fm_agent.llm_agent import LitellmBaseGeneratingAgent
from fm_agent.llm_evaluator import LitellmBaseEvaluator

from .config import ExperimentConfig, ExperimentResult

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class _ProviderSpec:
    name: str
    generator_cls: Type[LitellmBaseGeneratingAgent]
    evaluator_cls: Type[LitellmBaseEvaluator]
    default_model: str
    env_keys: Tuple[str, ...]


_PROVIDER_REGISTRY: Dict[str, _ProviderSpec] = {
    "openai": _ProviderSpec(
        name="openai",
        generator_cls=OpenAILitellmGeneratingAgent,
        evaluator_cls=OpenAILitellmEvaluator,
        default_model="gpt-4o-mini",
        env_keys=("OPENAI_API_KEY",),
    ),
    "deepseek": _ProviderSpec(
        name="deepseek",
        generator_cls=DeepseekLitellmGeneratingAgent,
        evaluator_cls=DeepseekLitellmEvaluator,
        default_model="deepseek-chat",
        env_keys=("DEEPSEEK_API_KEY",),
    ),
}

_DEFAULT_PROVIDER_PRIORITY: Sequence[str] = ("openai", "deepseek")

_MUTATION_RECIPES: Dict[str, Tuple[str, ...]] = {
    "quality_default": (
        "Refine",
        "Add metrics",
        "Clarify risks",
        "Improve structure",
    ),
    "metrics_focus": (
        "Add metrics",
        "Quantify baselines",
        "Link to KPIs",
    ),
    "risk_focus": (
        "Clarify risks",
        "Map mitigations",
        "Plan rollbacks",
    ),
}


def run_evolution_experiment(config: ExperimentConfig) -> ExperimentResult:
    """Run an experiment synchronously.

    If called from within an active event loop, raise a ``RuntimeError`` and
    instruct the caller to use :func:`async_run_evolution_experiment` instead.
    """

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(async_run_evolution_experiment(config))
    else:  # pragma: no cover - defensive path for notebook usage
        if loop.is_running():
            raise RuntimeError(
                "run_evolution_experiment cannot be called from an existing event loop. "
                "Use await async_run_evolution_experiment(config) instead."
            )
        return loop.run_until_complete(async_run_evolution_experiment(config))


async def async_run_evolution_experiment(config: ExperimentConfig) -> ExperimentResult:
    """Asynchronously execute the configured experiment and return results."""

    _load_dotenv()

    provider_spec, model_name, dry_run = _resolve_provider(config)
    temperatures = tuple(config.temperatures)
    generator = provider_spec.generator_cls(model=model_name, temperatures=temperatures, dry_run=dry_run)
    evaluator_llm = provider_spec.evaluator_cls(model=model_name, dry_run=dry_run)

    evaluator = _build_evaluator(config.scoring_preset, evaluator_llm)
    selection = TopKSelection(k=config.selection_k)
    mutation = _build_mutation(config.mutation_recipe)

    store = config.store_factory() if config.store_factory else InMemoryCandidateStore()
    manifest_path = _resolve_manifest_path(config)

    orchestrator = FmOrchestrator(
        [generator],
        store,
        evaluator=evaluator,
        selection_strategy=selection,
        mutation_strategy=mutation,
        parent_pool_size=config.parent_pool_size,
        timeout=config.timeout,
        max_retries=config.max_retries,
        backoff_base=config.backoff_base,
        backoff_factor=config.backoff_factor,
        manifest_path=manifest_path,
    )

    await orchestrator.initialize()
    base_spec = _build_base_spec(config, model_name)
    variants = _prepare_variants(config)
    await orchestrator.cold_start(base_spec, variants)

    for round_id in range(1, max(0, config.rounds) + 1):
        await orchestrator.evolve_round(round_id)

    top_candidates = store.topk(config.topk)
    await orchestrator.shutdown()

    manifest_data = _load_manifest(manifest_path)
    profiling = dict(getattr(orchestrator, "_profiling", {}))
    best_candidate = top_candidates[0] if top_candidates else None

    return ExperimentResult(
        config=config,
        best_candidate=best_candidate,
        top_candidates=top_candidates,
        manifest_path=manifest_path,
        manifest_data=manifest_data,
        provider=provider_spec.name,
        model=model_name,
        dry_run=dry_run,
        profiling=profiling,
        store=store,
    )


def _resolve_provider(config: ExperimentConfig) -> Tuple[_ProviderSpec, str, bool]:
    requested = (config.provider or "auto").lower()
    available = {
        name
        for name, spec in _PROVIDER_REGISTRY.items()
        if any(os.getenv(key) for key in spec.env_keys)
    }

    if requested == "auto":
        for candidate in _DEFAULT_PROVIDER_PRIORITY:
            if candidate in available:
                requested = candidate
                break
        else:
            requested = _DEFAULT_PROVIDER_PRIORITY[0]
    if requested not in _PROVIDER_REGISTRY:
        raise ValueError(f"Unsupported provider '{config.provider}'")

    spec = _PROVIDER_REGISTRY[requested]
    model_name = config.model or spec.default_model
    has_api_key = any(os.getenv(key) for key in spec.env_keys)
    dry_run = config.dry_run if config.dry_run is not None else (not has_api_key)

    if dry_run:
        logger.warning("Provider %s running in dry_run mode (no API key detected)", spec.name)

    return spec, model_name, dry_run


def _load_dotenv() -> None:
    try:
        spec = importlib.util.find_spec("dotenv")
    except Exception:  # pragma: no cover - defensive
        spec = None
    if spec is None:
        return
    try:
        module = importlib.import_module("dotenv")
        load_func = getattr(module, "load_dotenv", None)
        if callable(load_func):
            load_func()
    except Exception as exc:  # pragma: no cover - defensive
        logger.debug("Failed to load .env via python-dotenv: %s", exc)


def _build_evaluator(preset: str, llm_eval: LitellmBaseEvaluator) -> CompositeEvaluator:
    preset_key = (preset or "default").lower()

    if preset_key == "default":
        components = [
            LengthKeywordEvaluator(keywords=["plan", "risk", "metric"]),
            MockLLMJudgeEvaluator(),
            llm_eval,
        ]
    elif preset_key == "fast":
        components = [LengthKeywordEvaluator(keywords=["plan", "risk", "metric"]), MockLLMJudgeEvaluator()]
    elif preset_key in {"llm", "llm-only"}:
        components = [llm_eval]
    elif preset_key == "lightweight":
        components = [LengthKeywordEvaluator(keywords=["plan", "risk", "metric"])]
    else:
        raise ValueError(f"Unknown scoring preset '{preset}'")

    return CompositeEvaluator([comp for comp in components if comp is not None])


def _build_mutation(recipe_name: str) -> DeapMutationEngine:
    name = (recipe_name or "quality_default").lower()
    phrases = _MUTATION_RECIPES.get(name)
    if not phrases:
        raise ValueError(f"Unknown mutation recipe '{recipe_name}'")
    return DeapMutationEngine(list(phrases), generations=1, population_size=len(phrases))


def _resolve_manifest_path(config: ExperimentConfig) -> str:
    if config.manifest_path:
        path = Path(config.manifest_path).expanduser()
    else:
        path = Path.cwd() / "experiment_manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path.resolve())


def _build_base_spec(config: ExperimentConfig, model_name: str) -> AgentTaskSpec:
    parameters = dict(config.base_parameters)
    parameters.setdefault("provider_model", model_name)
    return AgentTaskSpec(
        task_id=f"exp_{uuid4().hex[:8]}",
        objective=config.objective,
        context=dict(config.base_context),
        parameters=parameters,
    )


def _prepare_variants(config: ExperimentConfig) -> List[Dict[str, Any]]:
    variants: List[Dict[str, Any]] = []
    for item in config.cold_start_variants:
        if isinstance(item, dict):
            variants.append(dict(item))
        else:
            tag = str(item)
            variants.append({"objective": f"{config.objective}（{tag}）"})
    if not variants:
        variants.append({})
    return variants


def _load_manifest(path: str) -> Optional[Dict[str, Any]]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        return None
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Failed to load manifest %s: %s", path, exc)
        return None
