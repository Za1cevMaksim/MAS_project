from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from .contracts import ModelCallError, ModelReply, Usage
from .stat_code import build_experiment_code


METHODOLOGY_SCHEMA = {
    "type": "object",
    "properties": {
        "research_question": {"type": "string"},
        "h0": {"type": "string"},
        "h1": {"type": "string"},
        "primary_metric": {"type": "string"},
        "baseline": {"type": "string"},
        "alpha": {"type": "number"},
        "study_design": {"type": "string", "enum": ["independent_continuous", "paired_continuous", "independent_binary"]},
        "test_type": {"type": "string", "enum": ["permutation_independent", "permutation_paired", "permutation_binary"]},
        "effect_size": {"type": "string"},
        "assumptions": {"type": "array", "items": {"type": "string"}, "minItems": 1},
        "sensitivity_analysis": {"type": "string"},
        "rationale": {"type": "string"},
    },
    "required": [
        "research_question", "h0", "h1", "primary_metric", "baseline", "alpha",
        "study_design", "test_type", "effect_size", "assumptions", "sensitivity_analysis", "rationale"
    ],
    "additionalProperties": False,
}

PLAN_CODE_SCHEMA = {
    "type": "object",
    "properties": {
        "methodology": METHODOLOGY_SCHEMA,
        "code": {"type": "string"},
    },
    "required": ["methodology", "code"],
    "additionalProperties": False,
}

CODE_SCHEMA = {
    "type": "object",
    "properties": {"code": {"type": "string"}, "reason": {"type": "string"}},
    "required": ["code", "reason"],
    "additionalProperties": False,
}

ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "conclusion": {"type": "string", "enum": ["reject_h0", "insufficient_evidence"]},
        "direction": {"type": "string", "enum": ["positive", "negative", "none"]},
        "anomaly_detected": {"type": "boolean"},
        "robustness": {"type": "string", "enum": ["stable", "sensitive_to_anomalies", "not_applicable"]},
        "interpretation": {"type": "string"},
        "next_step": {"type": "string"},
    },
    "required": ["conclusion", "direction", "anomaly_detected", "robustness", "interpretation", "next_step"],
    "additionalProperties": False,
}


def methodology_for(task: dict[str, Any]) -> dict[str, Any]:
    design = task["study_design"]
    test_type = {
        "independent_continuous": "permutation_independent",
        "paired_continuous": "permutation_paired",
        "independent_binary": "permutation_binary",
    }[design]
    metric = "difference_in_proportions_b_minus_a" if design == "independent_binary" else "mean_difference_b_minus_a"
    assumptions = {
        "independent_continuous": ["Наблюдения независимы внутри и между группами.", "Группы сформированы до анализа."],
        "paired_continuous": ["Элементы group_a и group_b образуют корректные пары.", "Пары независимы друг от друга."],
        "independent_binary": ["Значения кодируются как 0 или 1.", "Наблюдения двух групп независимы."],
    }[design]
    return {
        "research_question": f"Отличается ли {task['group_b_name']} от {task['group_a_name']} с учётом дизайна {design}?",
        "h0": "Эффект B минус A равен нулю; наблюдаемая разница совместима со случайностью.",
        "h1": "Эффект B минус A не равен нулю.",
        "primary_metric": metric,
        "baseline": "Отсутствие различия между группами",
        "alpha": 0.05,
        "study_design": design,
        "test_type": test_type,
        "effect_size": metric,
        "assumptions": assumptions,
        "sensitivity_analysis": "Повторить тест после удаления IQR-выбросов; для бинарных данных основной тест уже робастен к выбросам.",
        "rationale": f"{test_type} соответствует типу данных и схеме зависимости наблюдений.",
    }


def deterministic_analysis(log: dict[str, Any]) -> dict[str, Any]:
    anomaly = bool(log.get("anomalies"))
    p = float(log["p_value"])
    sensitivity_p = float(log["sensitivity_p_value"])
    diff = float(log["estimate_b_minus_a"])
    alpha = float(log.get("alpha", 0.05))
    reject = p < alpha
    sensitivity_reject = sensitivity_p < alpha
    direction = "positive" if reject and diff > 0 else "negative" if reject and diff < 0 else "none"
    robustness = "not_applicable" if not anomaly else "stable" if reject == sensitivity_reject else "sensitive_to_anomalies"
    if reject:
        interpretation = f"Основной тест даёт p={p:.4f}; H0 отклоняется. Sensitivity p={sensitivity_p:.4f}, устойчивость: {robustness}."
        next_step = "Повторить эксперимент на независимой выборке и оценить доверительный интервал эффекта."
    else:
        interpretation = f"Основной тест даёт p={p:.4f}; данных недостаточно для отклонения H0. Sensitivity p={sensitivity_p:.4f}."
        next_step = "Увеличить выборку и заранее зафиксировать минимально значимый эффект."
    return {
        "conclusion": "reject_h0" if reject else "insufficient_evidence",
        "direction": direction,
        "anomaly_detected": anomaly,
        "robustness": robustness,
        "interpretation": interpretation,
        "next_step": next_step,
    }


class DemoBackend:
    name = "demo"
    model = "deterministic-fixtures"

    def call(self, role: str, payload: dict[str, Any], schema: dict[str, Any]) -> ModelReply:
        started = time.perf_counter()
        task = payload.get("task", {})
        if role in {"single_plan", "single_repair"}:
            data = {"methodology": methodology_for(task), "code": build_experiment_code()} if role == "single_plan" else {"code": build_experiment_code(), "reason": "Восстановлен проверенный stdlib-шаблон."}
        elif role == "methodologist":
            data = methodology_for(task)
        elif role in {"engineer", "engineer_repair"}:
            data = {"code": build_experiment_code(), "reason": "Самодостаточный permutation test со встроенным логированием."}
        elif role in {"single_analysis", "analyst"}:
            data = deterministic_analysis(payload["log"])
        else:
            raise ValueError(f"Unknown demo role: {role}")
        return ModelReply(data=data, usage=Usage(), duration_s=time.perf_counter() - started)


class LMStudioBackend:
    name = "lmstudio"

    def __init__(self, model: str, base_url: str = "http://127.0.0.1:1234/v1", max_tokens: int = 3000):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.max_tokens = max_tokens

    def call(self, role: str, payload: dict[str, Any], schema: dict[str, Any]) -> ModelReply:
        system, user = prompts_for(role, payload)
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.1,
            "max_tokens": self.max_tokens,
            "reasoning_effort": "none",
            "seed": int(payload.get("run_seed", 20261022)),
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": role, "strict": True, "schema": schema},
            },
        }
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                raw = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"LM Studio HTTP {exc.code}: {detail}") from exc
        content = raw["choices"][0]["message"]["content"]
        usage_raw = raw.get("usage") or {}
        usage = Usage(
            int(usage_raw.get("prompt_tokens", 0)),
            int(usage_raw.get("completion_tokens", 0)),
            int(usage_raw.get("total_tokens", 0)),
        )
        duration_s = time.perf_counter() - started
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ModelCallError(
                f"invalid_model_json:{exc.msg}:line_{exc.lineno}:column_{exc.colno}",
                usage=usage,
                duration_s=duration_s,
                raw_content=content,
            ) from exc
        return ModelReply(data=data, usage=usage, duration_s=duration_s)


def prompts_for(role: str, payload: dict[str, Any]) -> tuple[str, str]:
    task_json = json.dumps(payload.get("task", {}), ensure_ascii=False)
    common_code = (
        "Код читает JSON из stdin с полями study_design, measurement_scale, group_a, group_b, alpha, seed; ключа methodology нет. Печатай ровно один JSON. "
        "Только stdlib: json, math, random, statistics, sys. Код не длиннее 140 строк, без markdown. "
        "Для independent_continuous используй permutation_independent, для paired_continuous — sign-flip permutation_paired, для independent_binary — permutation_binary. "
        "Обязательные поля лога: test_type, estimate_b_minus_a, p_value, anomalies, sensitivity_estimate_b_minus_a, sensitivity_p_value, bootstrap_ci_low, bootstrap_ci_high, alpha. "
        "Используй random.Random(seed), двусторонние тесты с поправкой (extreme+1)/(repeats+1), bootstrap CI и IQR sensitivity analysis; при IQR=0 не объявляй обычные наблюдения выбросами. "
        "Не измеряй время или память: доверенные runner_runtime_s и runner_peak_memory_bytes добавит sandbox."
    )
    if role == "single_plan":
        return (
            "Ты один исследовательский агент. Сам формализуй гипотезы и создай исполняемый эксперимент. Верни строгий JSON.",
            f"Задача: {task_json}\n{common_code}",
        )
    if role == "single_repair":
        return (
            "Ты тот же исследовательский агент. Исправь код по диагностике, сохрани контракт вывода.",
            f"Задача: {task_json}\nПредыдущий код:\n{payload.get('code', '')}\nДиагностика: {json.dumps(payload.get('error'), ensure_ascii=False)}\n{common_code}",
        )
    if role == "methodologist":
        return (
            "Ты агент-методолог. Работаешь только с постановкой исследования. Не пиши код и не делай вывод по результатам.",
            f"Сформулируй двусторонние H0/H1, дизайн, подходящий test_type, эффект, assumptions, sensitivity analysis, rationale, baseline и alpha для задачи: {task_json}",
        )
    if role in {"engineer", "engineer_repair"}:
        diagnosis = (
            f"\nПредыдущий код:\n{payload.get('code', '')}\nДиагностика предыдущего запуска: {json.dumps(payload.get('error'), ensure_ascii=False)}"
            if role.endswith("repair") else ""
        )
        return (
            "Ты агент-инженер. Создай или исправь минимальный проверяемый Python-код. Не интерпретируй научный результат.",
            f"Задача: {task_json}\nМетодология: {json.dumps(payload.get('methodology'), ensure_ascii=False)}{diagnosis}\n{common_code}",
        )
    if role in {"single_analysis", "analyst"}:
        role_text = "тот же одиночный исследовательский агент" if role == "single_analysis" else "агент-аналитик, который видит только структурированный лог"
        return (
            f"Ты {role_text}. Формальный conclusion обязан следовать правилу: reject_h0 тогда и только тогда, когда основной p_value < alpha; наличие anomalies само по себе решение не меняет. "
            "Направление при reject_h0 берётся из знака estimate_b_minus_a, иначе none. Сравни основной и sensitivity выводы: при аномалиях одинаковое решение означает stable, разное — sensitive_to_anomalies; без аномалий — not_applicable. "
            "Оговорки и научную осторожность пиши в interpretation, не меняя формальное решение.",
            f"Методология: {json.dumps(payload.get('methodology'), ensure_ascii=False)}\nЛог: {json.dumps(payload.get('log'), ensure_ascii=False)}",
        )
    raise ValueError(f"Unknown role: {role}")
