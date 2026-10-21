from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any


def load_records(path: Path) -> list[dict[str, Any]]:
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total <= 0:
        return 0.0, 0.0
    rate = successes / total
    denominator = 1 + z * z / total
    center = (rate + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(rate * (1 - rate) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def paired_sign_test(records: list[dict[str, Any]]) -> dict[str, Any]:
    indexed = {
        (record["task_id"], int(record.get("repeat_index", 1)), record["variant"]): record
        for record in records
        if record["variant"] in {"single", "mas"}
    }
    pairs = []
    pair_keys = sorted({(task_id, repeat_index) for task_id, repeat_index, _ in indexed})
    for task_id, repeat_index in pair_keys:
        single = indexed.get((task_id, repeat_index, "single"))
        mas = indexed.get((task_id, repeat_index, "mas"))
        if single is not None and mas is not None:
            pairs.append((bool(single["final_success"]), bool(mas["final_success"])))
    single_wins = sum(single and not mas for single, mas in pairs)
    mas_wins = sum(mas and not single for single, mas in pairs)
    discordant = single_wins + mas_wins
    if discordant:
        tail = sum(math.comb(discordant, index) for index in range(min(single_wins, mas_wins) + 1)) / (2 ** discordant)
        p_value = min(1.0, 2 * tail)
    else:
        p_value = 1.0
    return {
        "pairs": len(pairs),
        "single_wins": single_wins,
        "mas_wins": mas_wins,
        "ties": len(pairs) - discordant,
        "p_value": p_value,
    }


def summarize(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        grouped[record["variant"]].append(record)
    rows = []
    for variant in ("baseline", "single", "mas"):
        items = grouped.get(variant, [])
        if not items:
            continue
        n = len(items)
        first_successes = sum(bool(x["first_attempt_success"]) for x in items)
        final_successes = sum(bool(x["final_success"]) for x in items)
        conclusion_successes = sum(bool(x["conclusion_match"]) for x in items)
        first_low, first_high = wilson_interval(first_successes, n)
        final_low, final_high = wilson_interval(final_successes, n)
        def failed_attempt_count(item: dict[str, Any]) -> int:
            history = item.get("attempt_history")
            if isinstance(history, list) and history:
                return sum(not bool(attempt.get("ok")) for attempt in history)
            attempts = int(item.get("attempts", 1))
            return max(0, attempts - (1 if item.get("final_success") else 0))

        rows.append({
            "variant": variant,
            "protocol_version": items[0].get("protocol_version", "legacy-v1"),
            "backend": items[0]["backend"],
            "model": items[0]["model"],
            "comparison_role": "deterministic_reference" if variant == "baseline" else "agentic_candidate",
            "tasks": len({x["task_id"] for x in items}),
            "runs": n,
            "repeats": len({int(x.get("repeat_index", 1)) for x in items}),
            "first_attempt_success_rate": first_successes / n,
            "first_attempt_ci_low": first_low,
            "first_attempt_ci_high": first_high,
            "final_success_rate": final_successes / n,
            "final_success_ci_low": final_low,
            "final_success_ci_high": final_high,
            "conclusion_accuracy": conclusion_successes / n,
            "methodology_quality_mean": sum(float(x.get("methodology_quality_score", 0.0)) for x in items) / n,
            "total_time_s": sum(float(x["duration_s"]) for x in items),
            "mean_time_s": sum(float(x["duration_s"]) for x in items) / n,
            "mean_runner_memory_mb": sum(
                float((x.get("experiment_log") or {}).get("runner_peak_memory_bytes", 0)) for x in items
            ) / n / (1024 * 1024),
            "total_tokens": sum(int(x["usage"]["total_tokens"]) for x in items),
            "estimated_cost_usd": sum(float(x["estimated_cost_usd"]) for x in items),
            "failed_attempts": sum(failed_attempt_count(x) for x in items),
            "time_per_success_s": sum(float(x["duration_s"]) for x in items) / final_successes if final_successes else 0.0,
            "tokens_per_success": sum(int(x["usage"]["total_tokens"]) for x in items) / final_successes if final_successes else 0.0,
        })
    return rows


def write_report(input_path: Path, output_dir: Path) -> None:
    records = load_records(input_path)
    rows = summarize(records)
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    demo_only = bool(records) and all(record["backend"] in {"workflow", "demo"} for record in records)
    legacy_protocol = any(record.get("protocol_version") not in {"2.0", "3.0"} for record in records)
    protocol_v3 = bool(records) and all(record.get("protocol_version") == "3.0" for record in records)
    status_note = (
        "LEGACY PILOT V1: результаты получены до разделения публичных данных и скрытой эталонной разметки. Их можно использовать только как разбор технических отказов, но не как сравнение архитектур. Нужен чистый повтор по протоколу 2.0."
        if legacy_protocol else
        "Это офлайн-проверка инфраструктуры с deterministic fixtures. Она не измеряет качество LLM и не должна использоваться как итог сравнения архитектур."
        if demo_only else
        "Протокол v3: несколько дизайнов исследования, внешнее измерение ресурсов, повторные запуски и 95% Wilson CI. Baseline трактуется как детерминированный референс; основное архитектурное сравнение — single против MAS."
        if protocol_v3 else
        "Это пилотный запуск с моделью. Малый набор задач даёт только предварительные выводы."
    )
    lines = [
        "# Предварительные результаты",
        "",
        "Общий набор задач и автоматический критерий успеха описаны в `benchmark/tasks.json`. Все неудачные попытки сохранены в `runs.jsonl`.",
        "",
        f"> {status_note}",
        "",
        "| Вариант | Роль | Задач × повторов | Успех с первой попытки (95% CI) | Итоговый успех (95% CI) | Методология | Время, с | Память, MiB | Токены |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['variant']} | {row['comparison_role']} | {row['tasks']} × {row['repeats']} | "
            f"{row['first_attempt_success_rate']:.0%} ({row['first_attempt_ci_low']:.0%}–{row['first_attempt_ci_high']:.0%}) | "
            f"{row['final_success_rate']:.0%} ({row['final_success_ci_low']:.0%}–{row['final_success_ci_high']:.0%}) | "
            f"{row['methodology_quality_mean']:.0%} | {row['total_time_s']:.2f} | {row['mean_runner_memory_mb']:.1f} | {row['total_tokens']} |"
        )
    if protocol_v3:
        lines += [
            "",
            "> `baseline` — проверка достижимости эталона фиксированным workflow. Его нельзя использовать для заявления, что workflow в целом лучше LLM. Для архитектурного вывода сравниваются `single` и `mas` при одинаковых задачах, модели и лимитах.",
        ]
        lines += ["", "## Устойчивость по задачам", "", "| Задача | Вариант | Успех | Запусков |", "|---|---|---:|---:|"]
        grouped_by_task: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for record in records:
            grouped_by_task[(record["task_id"], record["variant"])].append(record)
        for (task_id, variant), items in sorted(grouped_by_task.items()):
            success_rate = sum(bool(item["final_success"]) for item in items) / len(items)
            lines.append(f"| {task_id} | {variant} | {success_rate:.0%} | {len(items)} |")
        paired = paired_sign_test(records)
        lines += [
            "",
            "## Парное сравнение single и MAS",
            "",
            f"Совпадающих task/repeat-пар: {paired['pairs']}. Побед single: {paired['single_wins']}; побед MAS: {paired['mas_wins']}; ничьих: {paired['ties']}. ",
            f"Двусторонний exact sign test по несовпадающим исходам: p={paired['p_value']:.4f}. При отсутствии несовпадающих исходов p=1 и данных недостаточно для различения архитектур.",
        ]
    lines += ["", "## Конкретные случаи", ""]
    for record in records:
        status = "успех" if record["final_success"] else "провал"
        failure = "; ".join(record["failures"]) if record["failures"] else "нет"
        lines.append(f"- `{record['task_id']}` / `{record['variant']}`: {status}; вывод `{record['conclusion']}`; проблемы: {failure}.")
    conclusion_text = (
        "Эта серия обнаружила полезные технические отказы, но не даёт валидного ответа о превосходстве baseline, single или MAS. Причина — дефекты протокола v1, а не только поведение модели."
        if legacy_protocol else
        "Офлайн-прогон подтвердил контракты, sandbox, evaluator и сбор метрик. Он не позволяет сравнить качество архитектур, потому что single и MAS используют deterministic fixtures."
        if demo_only else
        "Протокол v3 устраняет основные дефекты первого пилота. Вывод о роли архитектуры всё ещё относится только к выбранной модели, задачам и лимитам; baseline служит референсом, а не конкурентом."
        if protocol_v3 else
        "Сравнение описывает только этот малый набор и одну конфигурацию модели. Архитектурные выводы требуют повторов с разными seed, моделями и типами задач."
    )
    lines += [
        "",
        "## Предварительный вывод",
        "",
        conclusion_text,
        "",
        "## Следующий эксперимент",
        "",
        "Повторить серию на второй локальной модели и добавить негативные задачи с некорректными входными данными. Сравнить single и MAS по парным результатам на одинаковых task/repeat, числу ремонтов и стоимости одного успешного решения.",
    ]
    (output_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
