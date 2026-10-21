from __future__ import annotations

from typing import Any


EVALUATION_KEYS = {
    "expected_conclusion",
    "expected_direction",
    "expected_test_type",
    "expect_anomaly",
}


def public_task(task: dict[str, Any]) -> dict[str, Any]:
    """Return the task view visible to agents; evaluator gold labels stay private."""
    return {key: value for key, value in task.items() if key not in EVALUATION_KEYS}


def experiment_input(task: dict[str, Any], methodology: dict[str, Any], seed: int) -> dict[str, Any]:
    """Return the exact runtime contract consumed by generated experiment code."""
    return {
        "study_design": task["study_design"],
        "measurement_scale": task["measurement_scale"],
        "group_a": task["group_a"],
        "group_b": task["group_b"],
        "alpha": float(methodology.get("alpha", 0.05)),
        "seed": int(seed),
    }
