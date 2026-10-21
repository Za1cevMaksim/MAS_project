from __future__ import annotations

import time
from typing import Any

from .backends import (
    ANALYSIS_SCHEMA,
    CODE_SCHEMA,
    METHODOLOGY_SCHEMA,
    PLAN_CODE_SCHEMA,
    deterministic_analysis,
    methodology_for,
)
from .benchmark import experiment_input, public_task
from .contracts import ModelCallError, RunRecord, Usage, validate_analysis, validate_experiment_log, validate_methodology
from .sandbox import run_code
from .stat_code import build_experiment_code


def _methodology_quality(task: dict[str, Any], methodology: dict[str, Any]) -> tuple[float, list[str]]:
    expected_metric = "difference_in_proportions_b_minus_a" if task["measurement_scale"] == "binary" else "mean_difference_b_minus_a"
    checks = {
        "study_design": methodology.get("study_design") == task["study_design"],
        "test_type": methodology.get("test_type") == task["expected_test_type"],
        "primary_metric": methodology.get("primary_metric") == expected_metric,
        "alpha": abs(float(methodology.get("alpha", -1)) - 0.05) < 1e-12 if isinstance(methodology.get("alpha"), (int, float)) else False,
        "assumptions": isinstance(methodology.get("assumptions"), list) and len(methodology["assumptions"]) >= 2,
        "rationale": len(str(methodology.get("rationale", "")).strip()) >= 20,
        "sensitivity_analysis": len(str(methodology.get("sensitivity_analysis", "")).strip()) >= 20,
    }
    score = sum(checks.values()) / len(checks)
    return score, [f"methodology_rubric:{name}" for name, passed in checks.items() if not passed]


def _evaluate(task: dict[str, Any], methodology: dict[str, Any], experiment_log: dict[str, Any] | None, analysis: dict[str, Any], executed: bool) -> tuple[bool, bool, bool, float, list[str]]:
    failures = validate_methodology(methodology) + validate_experiment_log(experiment_log) + validate_analysis(analysis)
    methodology_quality_score, methodology_failures = _methodology_quality(task, methodology)
    failures.extend(methodology_failures)
    conclusion_match = analysis.get("conclusion") == task["expected_conclusion"]
    anomaly_match = analysis.get("anomaly_detected") == task["expect_anomaly"]
    direction_match = analysis.get("direction") == task["expected_direction"]
    if not executed:
        failures.append("execution_failed")
    if not conclusion_match:
        failures.append("wrong_conclusion")
    if not anomaly_match:
        failures.append("wrong_anomaly_flag")
    if not direction_match:
        failures.append("wrong_direction")
    if isinstance(experiment_log, dict):
        try:
            log_anomaly = bool(experiment_log["anomalies"])
            p_value = float(experiment_log["p_value"])
            sensitivity_p = float(experiment_log["sensitivity_p_value"])
            diff = float(experiment_log["estimate_b_minus_a"])
            alpha = float(methodology.get("alpha", 0.05))
            if abs(float(experiment_log.get("alpha", -1)) - alpha) > 1e-12:
                failures.append("experiment_log_alpha_mismatch")
            log_conclusion = "reject_h0" if p_value < alpha else "insufficient_evidence"
            log_direction = "positive" if log_conclusion == "reject_h0" and diff > 0 else "negative" if log_conclusion == "reject_h0" and diff < 0 else "none"
            sensitivity_conclusion = "reject_h0" if sensitivity_p < alpha else "insufficient_evidence"
            log_robustness = "not_applicable" if not log_anomaly else "stable" if log_conclusion == sensitivity_conclusion else "sensitive_to_anomalies"
            if experiment_log.get("test_type") != task["expected_test_type"]:
                failures.append("wrong_test_type")
            if analysis.get("conclusion") != log_conclusion:
                failures.append("analysis_inconsistent_with_log:conclusion")
            if analysis.get("direction") != log_direction:
                failures.append("analysis_inconsistent_with_log:direction")
            if analysis.get("anomaly_detected") != log_anomaly:
                failures.append("analysis_inconsistent_with_log:anomaly")
            if analysis.get("robustness") != log_robustness:
                failures.append("analysis_inconsistent_with_log:robustness")
        except (KeyError, TypeError, ValueError):
            pass
    return not failures, conclusion_match, anomaly_match, methodology_quality_score, failures


def _cost(usage: Usage, prompt_per_million: float, completion_per_million: float) -> float:
    return usage.prompt_tokens / 1_000_000 * prompt_per_million + usage.completion_tokens / 1_000_000 * completion_per_million


def _execution_diagnostic(execution: Any) -> dict[str, Any]:
    return {
        "validation_error": execution.validation_error,
        "returncode": execution.returncode,
        "stderr": execution.stderr[-2000:],
        "stdout": execution.stdout[-2000:],
    }


def _attempt(attempt: int, code: str, execution: Any) -> dict[str, Any]:
    return {
        "attempt": attempt,
        "code": code,
        "ok": execution.ok,
        "returncode": execution.returncode,
        "validation_error": execution.validation_error,
        "stderr": execution.stderr,
        "stdout": execution.stdout,
        "duration_s": execution.duration_s,
    }


def _call_tracked(backend: Any, role: str, payload: dict[str, Any], schema: dict[str, Any], usage: Usage, run_started: float) -> Any:
    try:
        reply = backend.call(role, payload, schema)
    except ModelCallError as exc:
        exc.usage.add(usage)
        exc.duration_s = time.perf_counter() - run_started
        exc.role = role
        raise
    usage.add(reply.usage)
    return reply


def run_baseline(task: dict[str, Any], prompt_rate: float = 0.0, completion_rate: float = 0.0, repeat_index: int = 1, seed: int = 20261022) -> RunRecord:
    started = time.perf_counter()
    methodology = methodology_for(task)
    code = build_experiment_code()
    execution = run_code(code, experiment_input(public_task(task), methodology, seed))
    analysis = deterministic_analysis(execution.parsed) if execution.ok and execution.parsed else {
        "conclusion": "insufficient_evidence", "direction": "none", "anomaly_detected": False, "robustness": "not_applicable",
        "interpretation": "Эксперимент не выполнен.", "next_step": "Исправить код и повторить запуск."
    }
    success, conclusion_match, anomaly_match, methodology_quality_score, failures = _evaluate(task, methodology, execution.parsed, analysis, execution.ok)
    if execution.validation_error:
        failures.insert(0, execution.validation_error)
    usage = Usage()
    return RunRecord(
        task_id=task["id"], repeat_index=repeat_index, seed=seed, variant="baseline", backend="workflow", model="none",
        first_attempt_success=success, final_success=success, conclusion_match=conclusion_match,
        anomaly_match=anomaly_match, attempts=1, duration_s=time.perf_counter() - started,
        usage=usage, estimated_cost_usd=_cost(usage, prompt_rate, completion_rate),
        conclusion=analysis["conclusion"], expected_conclusion=task["expected_conclusion"], methodology_quality_score=methodology_quality_score,
        methodology=methodology, experiment_log=execution.parsed, analysis=analysis,
        failures=failures, generated_code=code, attempt_history=[_attempt(1, code, execution)],
    )


def run_single(task: dict[str, Any], backend: Any, prompt_rate: float = 0.0, completion_rate: float = 0.0, repeat_index: int = 1, seed: int = 20261022) -> RunRecord:
    started = time.perf_counter()
    usage = Usage()
    failures: list[str] = []
    visible_task = public_task(task)
    plan = _call_tracked(backend, "single_plan", {"task": visible_task, "run_seed": seed}, PLAN_CODE_SCHEMA, usage, started)
    methodology = plan.data.get("methodology", {})
    code = plan.data.get("code", "")
    first_execution = run_code(code, experiment_input(visible_task, methodology, seed))
    execution = first_execution
    attempts = 1
    attempt_history = [_attempt(1, code, execution)]
    if not execution.ok:
        diagnostic = _execution_diagnostic(execution)
        failures.append(f"attempt_1:{execution.validation_error or execution.stderr[-300:]}")
        repair = _call_tracked(backend, "single_repair", {"task": visible_task, "code": code, "error": diagnostic, "run_seed": seed}, CODE_SCHEMA, usage, started)
        code = repair.data.get("code", "")
        execution = run_code(code, experiment_input(visible_task, methodology, seed))
        attempts += 1
        attempt_history.append(_attempt(attempts, code, execution))
    if execution.ok and execution.parsed:
        analyzed = _call_tracked(backend, "single_analysis", {"task": visible_task, "methodology": methodology, "log": execution.parsed, "run_seed": seed}, ANALYSIS_SCHEMA, usage, started)
        analysis = analyzed.data
    else:
        analysis = {"conclusion": "insufficient_evidence", "direction": "none", "anomaly_detected": False, "robustness": "not_applicable", "interpretation": "Код не выполнился.", "next_step": "Исправить генерацию кода."}
        failures.append(f"attempt_{attempts}:{execution.validation_error or execution.stderr[-300:]}")
    final_success, conclusion_match, anomaly_match, methodology_quality_score, eval_failures = _evaluate(task, methodology, execution.parsed, analysis, execution.ok)
    failures.extend(eval_failures)
    first_success = first_execution.ok and final_success and attempts == 1
    return RunRecord(
        task_id=task["id"], repeat_index=repeat_index, seed=seed, variant="single", backend=backend.name, model=backend.model,
        first_attempt_success=first_success, final_success=final_success, conclusion_match=conclusion_match,
        anomaly_match=anomaly_match, attempts=attempts, duration_s=time.perf_counter() - started,
        usage=usage, estimated_cost_usd=_cost(usage, prompt_rate, completion_rate),
        conclusion=analysis.get("conclusion", "invalid"), expected_conclusion=task["expected_conclusion"], methodology_quality_score=methodology_quality_score,
        methodology=methodology, experiment_log=execution.parsed, analysis=analysis,
        failures=failures, generated_code=code, attempt_history=attempt_history,
    )


def run_mas(task: dict[str, Any], backend: Any, prompt_rate: float = 0.0, completion_rate: float = 0.0, repeat_index: int = 1, seed: int = 20261022) -> RunRecord:
    started = time.perf_counter()
    usage = Usage()
    failures: list[str] = []
    visible_task = public_task(task)
    method_reply = _call_tracked(backend, "methodologist", {"task": visible_task, "run_seed": seed}, METHODOLOGY_SCHEMA, usage, started)
    methodology = method_reply.data
    engineer = _call_tracked(backend, "engineer", {"task": visible_task, "methodology": methodology, "run_seed": seed}, CODE_SCHEMA, usage, started)
    code = engineer.data.get("code", "")
    first_execution = run_code(code, experiment_input(visible_task, methodology, seed))
    execution = first_execution
    attempts = 1
    attempt_history = [_attempt(1, code, execution)]
    if not execution.ok:
        diagnostic = _execution_diagnostic(execution)
        failures.append(f"attempt_1:{execution.validation_error or execution.stderr[-300:]}")
        repair = _call_tracked(backend, "engineer_repair", {"task": visible_task, "methodology": methodology, "code": code, "error": diagnostic, "run_seed": seed}, CODE_SCHEMA, usage, started)
        code = repair.data.get("code", "")
        execution = run_code(code, experiment_input(visible_task, methodology, seed))
        attempts += 1
        attempt_history.append(_attempt(attempts, code, execution))
    if execution.ok and execution.parsed:
        analyst = _call_tracked(backend, "analyst", {"methodology": methodology, "log": execution.parsed, "run_seed": seed}, ANALYSIS_SCHEMA, usage, started)
        analysis = analyst.data
    else:
        analysis = {"conclusion": "insufficient_evidence", "direction": "none", "anomaly_detected": False, "robustness": "not_applicable", "interpretation": "Код не выполнился.", "next_step": "Инженеру нужен новый цикл ремонта."}
        failures.append(f"attempt_{attempts}:{execution.validation_error or execution.stderr[-300:]}")
    final_success, conclusion_match, anomaly_match, methodology_quality_score, eval_failures = _evaluate(task, methodology, execution.parsed, analysis, execution.ok)
    failures.extend(eval_failures)
    first_success = first_execution.ok and final_success and attempts == 1
    return RunRecord(
        task_id=task["id"], repeat_index=repeat_index, seed=seed, variant="mas", backend=backend.name, model=backend.model,
        first_attempt_success=first_success, final_success=final_success, conclusion_match=conclusion_match,
        anomaly_match=anomaly_match, attempts=attempts, duration_s=time.perf_counter() - started,
        usage=usage, estimated_cost_usd=_cost(usage, prompt_rate, completion_rate),
        conclusion=analysis.get("conclusion", "invalid"), expected_conclusion=task["expected_conclusion"], methodology_quality_score=methodology_quality_score,
        methodology=methodology, experiment_log=execution.parsed, analysis=analysis,
        failures=failures, generated_code=code, attempt_history=attempt_history,
    )
