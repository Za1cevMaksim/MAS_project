"""Report paired v6 series and keep supplied-plan diagnostics separate."""
import argparse
import json
from pathlib import Path


def rate(count, total):
    return f"{count}/{total}"


def report(paths):
    signature = None
    models = set()
    diagnostics = []
    lines = ["# Результаты протокола 6", "",
             "| Модель | Вариант | План сразу | План итог | Исправлено планов | Исправлено / испорчено полей¹ | Код | Вывод | Успех до правок → итог | Вызовы | Токены | Мин |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for path in paths:
        meta = json.loads((path/"manifest.json").read_text())
        model = meta.pop("model")
        if meta.get("protocol") != 6 or model in models or (signature is not None and signature != meta):
            raise ValueError("expected different models with identical v6 protocol, hashes, suite and matrix")
        signature = meta
        models.add(model)
        rows = [json.loads(line) for line in (path/"runs.jsonl").read_text().splitlines()]
        cells = {(c,v,meta["seed_start"]+i) for c in meta["cases"] for v in meta["variants"] for i in range(meta["repeats"])}
        if len(rows)!=len(cells) or {(r["case"],r["variant"],r["seed"]) for r in rows}!=cells:
            raise ValueError("incomplete or duplicated matrix")
        for variant in meta["variants"]:
            group = [r for r in rows if r["variant"]==variant]
            n = len(group)
            planning = variant not in ("conditional","baseline")
            initial = [r.get("initial_valid",False) and all(r["initial_fields"].values()) for r in group]
            final = [r["checks"].get("plan",False) for r in group]
            repaired = sum(b and not a for a,b in zip(initial,final))
            fixed = damaged = 0
            for r in group:
                for k, before in r.get("initial_fields",{}).items():
                    if k in r.get("final_fields",{}):
                        after = r["final_fields"][k]
                        fixed += after and not before
                        damaged += before and not after
            planning_cells = ([rate(sum(initial),n),rate(sum(final),n),str(repaired),f"{fixed} / {damaged}"]
                              if planning else ["—"]*4)
            stages = [rate(sum(r["checks"].get(k,False) for r in group),n) for k in ("code","interpretation")]
            label = "conditional (план задан)" if variant=="conditional" else variant
            first_pass = sum(r["success"] and not any(
                {"previous","previous_report"}.intersection(call["input"]) for call in r["calls"])
                for r in group)
            eventual = sum(r["success"] for r in group)
            cells_out = [model,label,*planning_cells,*(stages if variant!="baseline" else ["—","—"]),
                         f"{rate(first_pass,n)} → {rate(eventual,n)}",str(sum(len(r["calls"]) for r in group)),
                         str(sum(r["tokens"] for r in group)),f"{sum(r['seconds'] for r in group)/60:.1f}"]
            lines.append("| "+" | ".join(cells_out)+" |")
            if variant in ("single","mas_review"):
                reviews = [r for r in group if "review" in r]
                flagged = sum(bool(r["review"]["findings"]) for r in reviews)
                tool_only = sum(not r["review"]["findings"] and any(
                    call["input"].get("public_check",{}).get("internal_conflicts") for call in r["calls"])
                    for r in reviews)
                diagnostics.append(f"- {model}, {variant}. Рецензия получена в {len(reviews)} эпизодах. "
                                   f"Замечания модели в {flagged}, правка только по сигналу инструмента в {tool_only}.")
        if {"single","mas_review"}.issubset(meta["variants"]):
            by_cell = {(r["case"],r["seed"],r["variant"]):r for r in rows}
            pairs = [(by_cell[c,i,"mas_review"], by_cell[c,i,"single"]) for c in meta["cases"]
                     for i in range(meta["seed_start"],meta["seed_start"]+meta["repeats"])]
            wins = sum(review["success"] and not single["success"] for review,single in pairs)
            losses = sum(single["success"] and not review["success"] for review,single in pairs)
            diagnostics.append(f"- {model}, парное сравнение MAS с рецензентом и Single. "
                               f"Побед MAS {wins}, побед Single {losses}, ничьих {len(pairs)-wins-losses}.")
    lines.extend(["","¹ Переходы отдельных проверок полей между первым и последним доступным планом. "
                  "Знаменатель долей — все эпизоды соответствующего варианта, включая ранние отказы.",
                  "Успех означает прохождение автоматических проверок. Для H0/H1 проверяются заполненность и различие текста. Направленность требует содержательного аудита.",
                  "Для conditional успех означает выполнение этапов после предоставления проверенного плана."])
    return "\n".join(lines + [""] + diagnostics)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("series",nargs="+",type=Path)
    print(report(parser.parse_args().series))
