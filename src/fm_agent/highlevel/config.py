from __future__ import annotations

from dataclasses import MISSING, InitVar, dataclass, field, fields
from typing import Any, Callable, Dict, Mapping, Optional, Sequence

from fm_agent.models import Candidate
from fm_agent.store import InMemoryCandidateStore


@dataclass(slots=True)
class ExperimentConfig:
    """Configuration for a high-level FM Agent experiment orchestration."""

    objective: str
    rounds: int = 3
    cold_start_variants: Sequence[str | Dict[str, Any]] = field(
        default_factory=lambda: (
            "聚焦测试覆盖率提升",
            "聚焦性能优化和监控",
            "聚焦风险治理与回滚策略",
            "聚焦可观测性指标体系",
        )
    )
    provider: str = "auto"
    model: Optional[str] = None
    temperatures: Sequence[float] = (0.2, 0.6, 1.0)
    scoring_preset: str = "default"
    topk: int = 5
    manifest_path: Optional[str] = None
    parent_pool_size: int = 1
    selection_k: int = 2
    mutation_recipe: str = "quality_default"
    dry_run: Optional[bool] = None
    timeout: float = 45.0
    max_retries: int = 2
    backoff_base: float = 0.2
    backoff_factor: float = 2.0
    base_context: Dict[str, Any] = field(default_factory=dict)
    base_parameters: Dict[str, Any] = field(default_factory=dict)
    store_factory: Optional[Callable[[], InMemoryCandidateStore]] = None
    defaults: InitVar[Optional[Mapping[str, Any]]] = None

    def __post_init__(self, defaults: Optional[Mapping[str, Any]]) -> None:
        if not defaults:
            return

        field_map = {f.name: f for f in fields(self)}
        for key, value in defaults.items():
            if not hasattr(self, key):
                continue
            if key == "objective":
                continue

            field_info = field_map.get(key)
            if field_info is None:
                continue

            current = getattr(self, key)
            default_value = self._default_value_for_field(field_info)

            if default_value is MISSING:
                continue

            if current == default_value:
                setattr(self, key, value)

    @staticmethod
    def _default_value_for_field(field_info) -> Any:
        if field_info.default is not MISSING:
            return field_info.default
        if field_info.default_factory is not MISSING:  # type: ignore[attr-defined]
            return field_info.default_factory()
        return MISSING


@dataclass(slots=True)
class ExperimentResult:
    """Outcome of running :func:`run_evolution_experiment`."""

    config: ExperimentConfig
    best_candidate: Optional[Candidate]
    top_candidates: list[Candidate]
    manifest_path: Optional[str]
    manifest_data: Optional[Dict[str, Any]]
    provider: str
    model: str
    dry_run: bool
    profiling: Dict[str, Any]
    store: InMemoryCandidateStore

    def top_text(self, limit: int = 800) -> str:
        """Return truncated best candidate text for convenience."""

        if not self.best_candidate:
            return ""
        return self.best_candidate.content[:limit]
