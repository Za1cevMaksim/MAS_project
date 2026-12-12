from __future__ import annotations

from dataclasses import dataclass, asdict
import math
from typing import Any


ALLOWED_CONCLUSIONS = {"reject_h0", "insufficient_evidence"}
ALLOWED_DIRECTIONS = {"positive", "negative", "none"}
ALLOWED_DESIGNS = {"independent_continuous", "paired_continuous", "independent_binary"}
ALLOWED_TESTS = {"permutation_independent", "permutation_paired", "permutation_binary"}
ALLOWED_ROBUSTNESS = {"stable", "sensitive_to_anomalies", "not_applicable"}


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    def add(self, other: "Usage") -> None:
        self.prompt_tokens += other.prompt_tokens
        self.completion_tokens += other.completion_tokens
        self.total_tokens += other.total_tokens


@dataclass
class ModelReply:
    data: dict[str, Any]
    usage: Usage
    duration_s: float


class ModelCallError(RuntimeError):
    """A model call failed after consuming measurable time or tokens."""

    def __init__(self, message: str, usage: Usage | None = None, duration_s: float = 0.0, raw_content: str = "", role: str = ""):
        super().__init__(message)
        self.usage = usage or Usage()
        self.duration_s = duration_s
        self.raw_content = raw_content
        self.role = role


@dataclass
class ExecutionResult:
    ok: bool
    returncode: int
    stdout: str
    stderr: str
    duration_s: float
    parsed: dict[str, Any] | None
    validation_error: str | None = None
    runner_peak_memory_bytes: int = 0


@dataclass
class RunRecord:
    task_id: str
    repeat_index: int
    seed: int
    variant: str
    backend: str
    model: str
    first_attempt_success: bool
    final_success: bool
    conclusion_match: bool
    anomaly_match: bool
    attempts: int
    duration_s: float
    usage: Usage
    estimated_cost_usd: float
    conclusion: str
    expected_conclusion: str
    methodology_quality_score: float
    methodology: dict[str, Any]
    experiment_log: dict[str, Any] | None
    analysis: dict[str, Any]
    failures: list[str]
    generated_code: str
    attempt_history: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["usage"] = asdict(self.usage)
        value["protocol_version"] = "3.0"
        return value


def validate_methodology(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = (
        "research_question", "h0", "h1", "primary_metric", "baseline", "alpha",
        "study_design", "test_type", "effect_size", "assumptions", "sensitivity_analysis", "rationale",
    )
    for key in required:
        if key not in data:
            errors.append(f"methodology_missing:{key}")
    for key in (
        "research_question", "h0", "h1", "primary_metric", "baseline",
        "effect_size", "sensitivity_analysis", "rationale",
    ):
        if key in data and (
            not isinstance(data[key], str)
            or not data[key].strip()
            or not any(char.isalnum() for char in data[key])
        ):
            errors.append(f"methodology_invalid:{key}")
    if data.get("h0") is not None and data.get("h0") == data.get("h1"):
        errors.append("methodology_invalid:hypotheses_not_distinct")
    if data.get("study_design") not in ALLOWED_DESIGNS:
        errors.append("methodology_invalid:study_design")
    if data.get("test_type") not in ALLOWED_TESTS:
        errors.append("methodology_invalid:test_type")
    assumptions = data.get("assumptions")
    if not isinstance(assumptions, list) or not assumptions or not all(
        isinstance(item, str) and any(char.isalnum() for char in item) for item in assumptions
    ):
        errors.append("methodology_invalid:assumptions")
    try:
        alpha = float(data.get("alpha", -1))
        if not 0 < alpha < 1:
            errors.append("methodology_invalid:alpha")
    except (TypeError, ValueError):
        errors.append("methodology_invalid:alpha")
    return errors


def validate_experiment_log(data: dict[str, Any] | None) -> list[str]:
    if not isinstance(data, dict):
        return ["experiment_log_invalid:not_object"]
    errors: list[str] = []
    numeric_values: dict[str, float] = {}
    for key in (
        "estimate_b_minus_a", "p_value", "sensitivity_estimate_b_minus_a", "sensitivity_p_value",
        "bootstrap_ci_low", "bootstrap_ci_high", "alpha", "runner_runtime_s", "runner_peak_memory_bytes",
    ):
        try:
            numeric_values[key] = float(data[key])
            if not math.isfinite(numeric_values[key]):
                errors.append(f"experiment_log_invalid:{key}_not_finite")
        except (KeyError, TypeError, ValueError):
            errors.append(f"experiment_log_invalid:{key}")
    try:
        p_value = float(data.get("p_value", -1))
        if not 0 <= p_value <= 1:
            errors.append("experiment_log_invalid:p_value_range")
    except (TypeError, ValueError):
        pass
    try:
        sensitivity_p_value = float(data.get("sensitivity_p_value", -1))
        if not 0 <= sensitivity_p_value <= 1:
            errors.append("experiment_log_invalid:sensitivity_p_value_range")
    except (TypeError, ValueError):
        pass
    try:
        alpha = float(data.get("alpha", -1))
        if not 0 < alpha < 1:
            errors.append("experiment_log_invalid:alpha_range")
    except (TypeError, ValueError):
        pass
    if not isinstance(data.get("anomalies"), list):
        errors.append("experiment_log_invalid:anomalies")
    elif not all(isinstance(value, (int, float)) and math.isfinite(float(value)) for value in data["anomalies"]):
        errors.append("experiment_log_invalid:anomalies_values")
    if numeric_values.get("runner_runtime_s", 0) <= 0:
        errors.append("experiment_log_invalid:runner_runtime_s_nonpositive")
    if numeric_values.get("runner_peak_memory_bytes", 0) <= 0:
        errors.append("experiment_log_invalid:runner_peak_memory_bytes_nonpositive")
    if data.get("test_type") not in ALLOWED_TESTS:
        errors.append("experiment_log_invalid:test_type")
    if (
        "bootstrap_ci_low" in numeric_values
        and "bootstrap_ci_high" in numeric_values
        and numeric_values["bootstrap_ci_low"] > numeric_values["bootstrap_ci_high"]
    ):
        errors.append("experiment_log_invalid:bootstrap_ci_order")
    return errors


def validate_analysis(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if data.get("conclusion") not in ALLOWED_CONCLUSIONS:
        errors.append("analysis_invalid:conclusion")
    if data.get("direction") not in ALLOWED_DIRECTIONS:
        errors.append("analysis_invalid:direction")
    if not isinstance(data.get("anomaly_detected"), bool):
        errors.append("analysis_invalid:anomaly_detected")
    if data.get("robustness") not in ALLOWED_ROBUSTNESS:
        errors.append("analysis_invalid:robustness")
    if not isinstance(data.get("interpretation"), str) or not data.get("interpretation", "").strip():
        errors.append("analysis_missing:interpretation")
    if not isinstance(data.get("next_step"), str) or not data.get("next_step", "").strip():
        errors.append("analysis_missing:next_step")
    return errors
