"""Quick-start experiment using the high-level facade.

Contrast: `end_to_end_generation.py` wires every component manually, while this
script delegates to `fm_agent.highlevel.run_evolution_experiment` for a compact
experience.

Run:
    python examples/highlevel_quick_start.py

The helper auto-loads `.env` (if python-dotenv is installed) and falls back to
`dry_run=True` when no API key is detected.
"""
from __future__ import annotations

from pathlib import Path
import sys
import pathlib

SRC_PATH = pathlib.Path(__file__).resolve().parents[1] / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from fm_agent.highlevel import ExperimentConfig, run_evolution_experiment


def main() -> None:
    manifest = Path(__file__).with_name("quick_start_manifest.json")
    config = ExperimentConfig(
        objective="设计一个代码质量持续改进的行动计划",
        rounds=1,
        cold_start_variants=("聚焦测试覆盖率提升", "聚焦可观测性指标"),
        manifest_path=str(manifest),
    )

    result = run_evolution_experiment(config)

    best = result.best_candidate
    if not best:
        print("No candidate produced.")
        return

    score_text = f"{best.score:.3f}" if best.score is not None else "N/A"
    print(f"Provider={result.provider} model={result.model} dry_run={result.dry_run}")
    print(f"Best score: {score_text}")
    print(best.content[:600])
    print(f"\nManifest stored at: {result.manifest_path}")


if __name__ == "__main__":
    main()
