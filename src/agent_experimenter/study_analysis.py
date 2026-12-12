"""Turn a paired-prediction log into a report backed by named measurements."""
from .analysis_contract import evidence
from .research import choice, obj

INTERPRET = (
    "Select the most useful next experiment using the measured log. Return its recommendation_id "
    "and the most relevant limitation_id from the available options. Prefer investigating a measured "
    "group-level regression or an undersampled site when it plausibly guides the next experiment. "
    "The runner will write the test decision and all numbers."
)
LIMITATIONS = {
    "few_groups": "Число парных групп ограничивает точность и переносимость оценки.",
    "group_dependence": "Общие для площадок условия могут нарушать допущение о независимости парных групп.",
    "incomplete_pairs": "Вывод относится к полным парам наблюдений. Пропуски могут влиять на оценку, если они систематичны.",
}


def recommendations(log):
    pairs = log["unit_scores"]
    groups = log["profile"]["groups"]
    smallest = min(pairs, key=lambda group: groups[group]["n"])
    adverse_sign = 1 if log["metric_preference"] == "lower" else -1
    worst = max(pairs, key=lambda group: adverse_sign * (pairs[group][1] - pairs[group][0]))
    options = {
        "replicate": (None, "Повторить парное сравнение с тем же критерием на новых площадках."),
        "sample_small_group": (smallest, f"Набрать новые размеченные наблюдения на площадке {smallest} "
                                         "и повторить парное сравнение с тем же критерием."),
    }
    if adverse_sign * (pairs[worst][1] - pairs[worst][0]) > 0:
        options["investigate_regression"] = (
            worst, f"На площадке {worst} провести слепую перепроверку разметки и сравнить "
                   "ошибки по условиям работы. Затем повторить расчёт на новых наблюдениях.",
        )
    if log["profile"]["excluded_incomplete"]:
        options["audit_missingness"] = (
            None, "Изучить причины неполных пар, восстановить недостающую разметку при возможности "
                  "и сравнить результаты на исходных полных и дополненных наблюдениях.",
        )
    return options


def interpret(log, query=None):
    """Treat the agent's selections as references into the log."""
    options = recommendations(log)
    limitations = dict(LIMITATIONS)
    if not log["profile"]["excluded_incomplete"]:
        del limitations["incomplete_pairs"]

    if query is None:
        recommendation = "investigate_regression" if "investigate_regression" in options else "replicate"
        if log["profile"]["excluded_incomplete"]:
            limitation = "incomplete_pairs"
        else:
            limitation = "few_groups"
        selected = dict(recommendation_id=recommendation, limitation_id=limitation)
    else:
        named_scores = {key: named_pair(log, key) for key in log["unit_scores"]}
        message = {
            "log": log | {"unit_scores": named_scores, "statistical_facts": evidence(log)},
            "recommendations": {key: {"group": group, "action": action}
                                for key, (group, action) in options.items()},
            "limitations": limitations,
        }
        selected = query(
            "analyst", INTERPRET, message,
            obj(recommendation_id=choice(*options), limitation_id=choice(*limitations)),
        )

    facts = evidence(log)
    significant = facts["test_rejects_h0"]
    direction = ("lower" if log["effect"] < 0 else "higher") if significant else "unclear"
    if significant:
        beneficial = direction == log["metric_preference"]
        interpretation = ("По парному тесту обнаружено улучшение основной метрики." if beneficial
                          else "По парному тесту обнаружено ухудшение основной метрики.")
    else:
        interpretation = "Парный тест не выявил статистически значимого различия по основной метрике."

    group, action = options[selected["recommendation_id"]]
    result = dict(decision="reject" if significant else "insufficient", direction=direction,
                  measurement_unit=log["measurement_unit"], interpretation=interpretation,
                  ci_position="includes_zero" if facts["interval_contains_zero"] else "excludes_zero",
                  limitation=limitations[selected["limitation_id"]], next_experiment=action,
                  evidence_group=group, decision_source="measured log")
    if group is not None:
        result["group_evidence"] = named_pair(log, group)
    return result | selected


def named_pair(log, group):
    before, after = log["unit_scores"][group]
    return dict(baseline=before, candidate=after, candidate_minus_baseline=after-before,
                complete_pairs=log["profile"]["groups"][group]["n"])
