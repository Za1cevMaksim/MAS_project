"""Render a study solely from its saved evidence."""
def render(plan, log, report):
    lo,hi=log["ci95"]
    profile=log["profile"]
    lines=["# "+plan["question"],"","## Постановка","",plan["rationale"],"",
           f"Основная метрика — {plan['metric']}. Единица сравнения — {plan['columns']['group']}. "
           f"Исходная модель — {plan['columns']['baseline']}, кандидат — {plan['columns']['candidate']}.",
           "",plan["ambiguity"],"",f"- H0: {plan['h0']}",f"- H1: {plan['h1']}",
           "","## Данные и результат","",
           f"Полных пар {profile['complete_pairs']} из {profile['rows']}. "
           f"Пропущено строк {profile['excluded_incomplete']}. "
           f"Групп с определённой основной метрикой {len(log['unit_scores'])} из {len(profile['groups'])}.",
           "",f"Средняя парная разность {log['effect']:+.5f} доли, 95% bootstrap-интервал "
           f"[{lo:.5f}, {hi:.5f}]. {log['test']}, p = {log['p']:.5g}, α = {log['alpha']}.",
           "","| Группа | Полных пар | Положительных | Baseline | Кандидат | Разность |",
           "|---|---:|---:|---:|---:|---:|"]
    objective = plan.get("research_objective")
    if objective:
        lines[4:4] = [f"Слова исследователя: «{objective['primary_evidence']}».",
                      f"Ошибка: {objective['error_to_reduce']}. Знаменатель: {objective['denominator']}.",
                      f"Приоритет ошибок: {objective['error_cost_priority']}", ""]
    for group,(before,after) in log["unit_scores"].items():
        info=profile["groups"][group]
        label=group.replace("|","\\|").replace("\n"," ")
        lines.append(f"| {label} | {info['n']} | {info['positive']} | {before:.4f} | {after:.4f} | {after-before:+.4f} |")
    lines.extend(["","## Проверка устойчивости",""])
    for metric,sensitivity in log["sensitivity"].items():
        value=sensitivity["effect"]
        effect="не определена" if value is None else f"{value:+.5f}"
        lines.append(f"- {metric}: средняя разность {effect}; групп с определённой метрикой {len(sensitivity['groups'])}.")
    lines.extend(["","## Интерпретация","",report["interpretation"],"",report["limitation"],"",
                  "Следующий эксперимент. "+report["next_experiment"],"",
                  "Повторить расчёт из каталога результата: `python3 experiment.py /путь/к/исходному.csv`."])
    return "\n".join(lines)+"\n"
