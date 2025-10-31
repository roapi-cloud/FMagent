from __future__ import annotations

import json

from fm_agent.highlevel import ExperimentConfig, run_evolution_experiment


def test_run_evolution_experiment_dry_run(monkeypatch, tmp_path):
    for key in ("OPENAI_API_KEY", "DEEPSEEK_API_KEY"):
        monkeypatch.delenv(key, raising=False)

    manifest_path = tmp_path / "manifest.json"
    config = ExperimentConfig(
        objective="验证高层 API",
        rounds=0,
        temperatures=(0.1,),
        cold_start_variants=("聚焦测试覆盖率",),
        scoring_preset="lightweight",
        manifest_path=str(manifest_path),
        topk=3,
        dry_run=True,
    )

    result = run_evolution_experiment(config)

    assert result.dry_run is True
    assert result.best_candidate is not None
    assert result.best_candidate.content.startswith("[dry-run")
    assert result.top_candidates
    assert result.profiling.get("total_evaluations", 0) > 0

    assert manifest_path.exists()
    manifest_data = json.loads(manifest_path.read_text("utf-8"))
    assert manifest_data["best_candidate_id"] == result.best_candidate.id
    assert manifest_data["total_evaluations"] == result.profiling["total_evaluations"]
