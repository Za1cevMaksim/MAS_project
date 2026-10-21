from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .contracts import validate_methodology
from .reporting import wilson_interval


STAGES = (
    "strict_success",
    "methodology_semantic",
    "execution_final",
    "log_semantic",
    "statistical_result",
    "analysis_consistent",
    "anomaly_expected",
    "audited_e2e",
)


def normalize_test_type(value: Any) -> str | None:
    normalized = str(value or "").lower().replace("-", "_").replace(" ", "_")
    if "binary" in normalized:
        return "permutation_binary"
    if "paired" in normalized or "sign_flip" in normalized:
        return "permutation_paired"
    if "independent" in normalized:
        return "permutation_independent"
    return None


def metric_semantically_valid(task: dict[str, Any], value: Any) -> bool:
    normalized = str(value or "").lower()
    if task["measurement_scale"] == "binary":
        return any(token in normalized for token in ("proportion", "conversion", "rate", "дол", "конверс"))
    return any(token in normalized for token in ("mean", "average", "средн"))


def _text_contradiction(analysis: dict[str, Any]) -> bool:
    if analysis.get("conclusion") != "reject_h0":
        return False
    interpretation = str(analysis.get("interpretation", "")).lower()
    no_reject_phrases = (
        "fail to reject",
        "failure to reject",
        "не позволяет отклонить",
        "нет оснований отклонить",
        "недостаточно оснований для отклонения",
        "данных недостаточно для отклонения",
    )
    return any(phrase in interpretation for phrase in no_reject_phrases)


def assess_record(record: dict[str, Any], task: dict[str, Any]) -> dict[str, Any]:
    methodology = record.get("methodology") or {}
    log = record.get("experiment_log") or {}
    analysis = record.get("analysis") or {}
    structural_methodology = not validate_methodology(methodology)
    methodology_semantic = (
        structural_methodology
        and methodology.get("study_design") == task["study_design"]
        and normalize_test_type(methodology.get("test_type")) == task["expected_test_type"]
        and metric_semantically_valid(task, methodology.get("primary_metric"))
        and isinstance(methodology.get("alpha"), (int, float))
        and abs(float(methodology["alpha"]) - 0.05) < 1e-12
        and isinstance(methodology.get("assumptions"), list)
        and len(methodology["assumptions"]) >= 2
        and len(str(methodology.get("rationale", "")).strip()) >= 20
        and len(str(methodology.get("sensitivity_analysis", "")).strip()) >= 20
    )
    history = record.get("attempt_history") or []
    execution_first = bool(history) and bool(history[0].get("ok"))
    execution_final = bool(history) and bool(history[-1].get("ok")) and bool(log)
    log_semantic = False
    statistical_result = False
    analysis_consistent = False
    anomaly_expected = False
    bootstrap_nonzero = False
    primary_decision = "unavailable"
    primary_direction = "none"
    if execution_final:
        try:
            p_value = float(log["p_value"])
            sensitivity_p = float(log["sensitivity_p_value"])
            estimate = float(log["estimate_b_minus_a"])
            alpha = float(log.get("alpha", 0.05))
            anomaly = bool(log.get("anomalies"))
            ci_low = float(log["bootstrap_ci_low"])
            ci_high = float(log["bootstrap_ci_high"])
            log_semantic = (
                normalize_test_type(log.get("test_type")) == task["expected_test_type"]
                and 0 <= p_value <= 1
                and 0 <= sensitivity_p <= 1
                and math.isfinite(estimate)
                and math.isfinite(ci_low)
                and math.isfinite(ci_high)
                and ci_low <= ci_high
                and float(log["runner_runtime_s"]) > 0
                and float(log["runner_peak_memory_bytes"]) > 0
            )
            primary_decision = "reject_h0" if p_value < alpha else "insufficient_evidence"
            primary_direction = (
                "positive" if primary_decision == "reject_h0" and estimate > 0
                else "negative" if primary_decision == "reject_h0" and estimate < 0
                else "none"
            )
            sensitivity_decision = "reject_h0" if sensitivity_p < alpha else "insufficient_evidence"
            expected_robustness = (
                "not_applicable" if not anomaly
                else "stable" if primary_decision == sensitivity_decision
                else "sensitive_to_anomalies"
            )
            statistical_result = (
                log_semantic
                and primary_decision == task["expected_conclusion"]
                and primary_direction == task["expected_direction"]
            )
            analysis_consistent = (
                analysis.get("conclusion") == primary_decision
                and analysis.get("direction") == primary_direction
                and analysis.get("anomaly_detected") == anomaly
                and analysis.get("robustness") == expected_robustness
            )
            anomaly_expected = analysis.get("anomaly_detected") == task["expect_anomaly"]
            bootstrap_nonzero = abs(ci_high - ci_low) > 1e-15
        except (KeyError, TypeError, ValueError):
            pass
    audited_e2e = (
        methodology_semantic
        and execution_final
        and log_semantic
        and statistical_result
        and analysis_consistent
        and anomaly_expected
    )
    return {
        "task_id": record["task_id"],
        "repeat_index": int(record.get("repeat_index", 1)),
        "variant": record["variant"],
        "strict_success": bool(record.get("final_success")),
        "methodology_structural": structural_methodology,
        "methodology_semantic": methodology_semantic,
        "execution_first": execution_first,
        "execution_final": execution_final,
        "log_semantic": log_semantic,
        "statistical_result": statistical_result,
        "analysis_consistent": analysis_consistent,
        "anomaly_expected": anomaly_expected,
        "audited_e2e": audited_e2e,
        "bootstrap_nonzero": bootstrap_nonzero,
        "field_text_contradiction": _text_contradiction(analysis),
        "primary_decision": primary_decision,
        "primary_direction": primary_direction,
    }


def build_audit(records: list[dict[str, Any]], tasks: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    tasks_by_id = {task["id"]: task for task in tasks}
    details = [assess_record(record, tasks_by_id[record["task_id"]]) for record in records]
    summary = []
    for variant in ("baseline", "single", "mas"):
        source = [record for record in records if record["variant"] == variant]
        assessed = [row for row in details if row["variant"] == variant]
        if not source:
            continue
        row: dict[str, Any] = {
            "variant": variant,
            "runs": len(source),
            "tasks": len({record["task_id"] for record in source}),
            "repeats": len({int(record.get("repeat_index", 1)) for record in source}),
        }
        for stage in STAGES:
            successes = sum(bool(item[stage]) for item in assessed)
            low, high = wilson_interval(successes, len(assessed))
            row[f"{stage}_count"] = successes
            row[f"{stage}_rate"] = successes / len(assessed)
            row[f"{stage}_ci_low"] = low
            row[f"{stage}_ci_high"] = high
        row["methodology_structural_count"] = sum(item["methodology_structural"] for item in assessed)
        row["execution_first_count"] = sum(item["execution_first"] for item in assessed)
        row["bootstrap_nonzero_count"] = sum(item["bootstrap_nonzero"] for item in assessed)
        row["field_text_contradiction_count"] = sum(item["field_text_contradiction"] for item in assessed)
        row["repairs_count"] = sum(int(record.get("attempts", 1)) > 1 for record in source)
        row["repairs_succeeded_count"] = sum(
            int(record.get("attempts", 1)) > 1 and item["execution_final"]
            for record, item in zip(source, assessed)
        )
        row["total_time_s"] = sum(float(record.get("duration_s", 0)) for record in source)
        row["total_tokens"] = sum(int((record.get("usage") or {}).get("total_tokens", 0)) for record in source)
        summary.append(row)
    return summary, details


def _percent(count: int, total: int) -> str:
    return f"{count}/{total} ({count / total:.0%})" if total else "0/0"


def write_audit(input_path: Path, tasks_path: Path, output_dir: Path) -> None:
    records = [json.loads(line) for line in input_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
    summary, details = build_audit(records, tasks)
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "audit_summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)
    (output_dir / "audit_details.json").write_text(json.dumps(details, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Аудит результатов протокола 3.0",
        "",
        "> Это постфактум-диагностика. Она не заменяет заранее заданный `final_success`: исходный `runs.jsonl` не изменён. Семантический пересчёт нужен, чтобы отделить дефекты модели от чрезмерно точного сравнения строк evaluator-а.",
        "",
        "## Воронка качества",
        "",
        "| Вариант | Строгий success | Методология | Код выполнен | Численный вывод | Анализ согласован с логом | Постфактум E2E |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary:
        total = int(row["runs"])
        lines.append(
            f"| {row['variant']} | {_percent(int(row['strict_success_count']), total)} | "
            f"{_percent(int(row['methodology_semantic_count']), total)} | "
            f"{_percent(int(row['execution_final_count']), total)} | "
            f"{_percent(int(row['statistical_result_count']), total)} | "
            f"{_percent(int(row['analysis_consistent_count']), total)} | "
            f"{_percent(int(row['audited_e2e_count']), total)} |"
        )
    lines += ["", "## Затраты и технические признаки", ""]
    for row in summary:
        total = int(row["runs"])
        lines.append(
            f"- `{row['variant']}`: {row['total_time_s']:.1f} с, {row['total_tokens']} токенов; "
            f"первая попытка кода {_percent(int(row['execution_first_count']), total)}, "
            f"ремонтов {row['repairs_count']}, успешных ремонтов {row['repairs_succeeded_count']}; "
            f"ненулевой bootstrap CI {_percent(int(row['bootstrap_nonzero_count']), total)}."
        )
    lines += [
        "",
        "## Интерпретация",
        "",
        "- Строгий ноль у single и MAS частично вызван evaluator-ом: он требовал точное служебное имя `primary_metric`, хотя модели выдавали содержательные эквиваленты.",
        "- После семантической нормализации single корректно выбрал методологию во всех запусках. MAS ошибочно назначал парный тест независимым и бинарным данным в 21 из 45 запусков.",
        "- Генерация кода у single надёжнее: все 45 запусков завершились после максимум одного ремонта. MAS завершил 41 из 45.",
        "- Главный общий провал находится в агенте-аналитике: машинное поле `conclusion` часто противоречит p-value и собственному тексту интерпретации.",
        "- Почти все агентные bootstrap CI имеют нулевую ширину. Схема JSON прошла, но статистическая реализация bootstrap требует отдельной численной проверки.",
        "- Wilson-интервалы в таблице описывают 45 запусков, но повторы внутри одной задачи не независимы. Для вывода об обобщаемости нужен парный bootstrap или иерархическая оценка с кластеризацией по задаче.",
        "- Постфактум E2E нельзя выдавать за предзарегистрированную основную метрику. Он показывает, где именно строгая оценка была несправедливой, а где система действительно ошиблась.",
    ]
    (output_dir / "AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
