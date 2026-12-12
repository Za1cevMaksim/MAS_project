"""Render a study solely from its saved evidence."""
def render(plan, log, report):
    lo,hi=log["ci95"]
    profile=log["profile"]
    numeric = plan.get("task_type") == "numeric"
    unit = plan["measurement_unit"] if numeric else "доли"
    groups_header = "| Группа | Полных пар | "
    groups_format = "|---|---:|"
    if not numeric:
        groups_header += "Положительных | "
        groups_format += "---:|"
    lines=["# "+plan["question"],"","## Постановка","",plan["rationale"],"",
           f"Основная метрика — {plan['metric']}. Единица сравнения — {plan['columns']['group']}. "
           f"Исходная модель — {plan['columns']['baseline']}, кандидат — {plan['columns']['candidate']}.",
           "",plan["ambiguity"],"",f"- H0: {plan['h0']}",f"- H1: {plan['h1']}",
           "","## Данные и результат","",
           f"Полных пар {profile['complete_pairs']} из {profile['rows']}. "
           f"Пропущено строк {profile['excluded_incomplete']}. "
           f"Групп с определённой основной метрикой {len(log['unit_scores'])} из {len(profile['groups'])}.",
           "",f"Средняя парная разность {log['effect']:+.5f} {unit}, 95% bootstrap-интервал "
           f"[{lo:.5f}, {hi:.5f}]. {log['test']}, p = {log['p']:.5g}, α = {log['alpha']}.",
           "", groups_header+"Baseline | Кандидат | Разность |",
           groups_format+"---:|---:|---:|"]
    if numeric:
        weight = "равный вес полных пар" if plan["group_weight"] == "by_rows" else "равный вес групп"
        before, after = log["overall"]
        lines[6:6] = [f"Агрегация — {weight}. Парная единица статистического вывода — группа.",
                      f"Итоговые MAE baseline и кандидата — {before:.4f} и {after:.4f} {unit}.", ""]
    objective = plan.get("research_objective")
    if objective:
        evidence = objective["primary_evidence"]
        lines[4:4] = [f"Фрагмент постановки — «{evidence}»", ""]
        if not numeric:
            lines[5:5] = [f"Ошибка — {objective['error_to_reduce']}. Знаменатель — {objective['denominator']}.",
                          f"Приоритет ошибок — {objective['error_cost_priority']}"]
    for group, (before, after) in log["unit_scores"].items():
        info = profile["groups"][group]
        label = group.replace("|", "\\|").replace("\n", " ")
        positives = "" if numeric else f"{info['positive']} | "
        lines.append(f"| {label} | {info['n']} | {positives}{before:.4f} | {after:.4f} | {after-before:+.4f} |")
    if flagged := log.get("iqr_flagged_units"):
        lines.extend(["", "Группы с необычной парной разностью по правилу IQR: "
                           + ", ".join(sorted(flagged)) + ". Это описательная диагностика."])
    lines.extend(["","## Проверка устойчивости","",
                  "Значение p относится к основной метрике и выбранной агрегации.",""])
    for metric,sensitivity in log["sensitivity"].items():
        value=sensitivity["effect"]
        effect="не определена" if value is None else f"{value:+.5f}"
        lines.append(f"- {metric}: средняя разность {effect}; групп с определённой метрикой {len(sensitivity['groups'])}.")
    lines.extend(["","## Интерпретация","",report["interpretation"],"",report["limitation"],""])
    if measured := report.get("group_evidence"):
        lines.extend([f"{report['evidence_group']}, полных пар {measured['complete_pairs']}. "
                      f"Baseline {measured['baseline']:.4f}, кандидат {measured['candidate']:.4f}, "
                      f"разность {measured['candidate_minus_baseline']:+.4f} {unit}.",""])
    lines.extend(["Следующий эксперимент. "+report["next_experiment"],"",
                  "Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`."])
    return "\n".join(lines)+"\n"
