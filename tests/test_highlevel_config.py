from __future__ import annotations

from fm_agent.highlevel import ExperimentConfig


def test_experiment_config_defaults_override_applies():
    cfg = ExperimentConfig(
        objective="覆盖默认",
        defaults={
            "rounds": 5,
            "mutation_recipe": "risk_focus",
            "selection_k": 3,
        },
    )

    assert cfg.rounds == 5
    assert cfg.mutation_recipe == "risk_focus"
    assert cfg.selection_k == 3


def test_experiment_config_defaults_do_not_override_explicit_values():
    cfg = ExperimentConfig(
        objective="显式参数保留",
        rounds=2,
        defaults={
            "rounds": 6,
            "topk": 7,
        },
    )

    assert cfg.rounds == 2
    assert cfg.topk == 7
