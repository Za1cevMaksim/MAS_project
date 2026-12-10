"""Protocol 4 benchmark. Gold and alternative datasets stay on the evaluator side."""
import csv
import itertools
import json
import random
import statistics as st
from pathlib import Path


SPECS = {
    "forecast": ("Проверяем новый прогноз спроса. Каждый магазин имеет одинаковый вес. "
                 "Интересует средняя абсолютная ошибка прогноза в штуках на отложенном периоде.",
                 "mae", "shop"),
    "screen": ("Сравниваем два классификатора дефектов на отложенных инспекциях. "
               "Оба истинных класса должны иметь равный вес внутри каждого завода. "
               "Итог характеризует типичный завод по доле верных решений.",
               "balanced_accuracy", "plant"),
    "delivery": ("Сравниваем политику доставки на отложенных партиях. Для каждого региона "
                 "оцениваем долю вовремя доставленных заказов среди всех его заказов. "
                 "Каждому региону при сравнении даём одинаковый вес.",
                 "ratio_of_sums", "region"),
}
METRICS = [v[1] for v in SPECS.values()]
UNITS = [v[2] for v in SPECS.values()]
CASES = {f"S{i * 2 + j + 1:02}": (family, j)
         for i, family in enumerate(SPECS) for j in range(2)}


def dataset(case, data_seed=17):
    family, scenario = CASES[case]
    question, metric, unit = SPECS[family]
    rng = random.Random(data_seed)
    rows = []
    for k in range(10):
        # Mixed signs create null cases. A few large clusters pull the pooled metric.
        gain = (1 if k < (9 if scenario == 0 else 5) else -1)
        for j in range(120 if k >= 8 else 12):
            y = int(j % 6 == 0) if family == "screen" else rng.randrange(4, 21)
            if family == "forecast":
                a, b = y + 3, y + 3 - gain
            elif family == "screen":
                a, b = ((1 - y, y) if gain > 0 else (y, 1 - y)) if y else (0, 0)
            else:
                a, b = y // 2, y // 2 + gain
            row = {"event": f"{k}-{j}", unit: f"u{k:02}", "split": "holdout",
                   "observed": y, "baseline": a, "candidate": b}
            rows.append(row)
            if j % 7 == 0:
                rows.append(dict(row))
            if j % 3 == 0:
                rows.append(dict(row, event=f"train-{k}-{j}", split="train", candidate=a))
        rows.append(dict(row, event=f"missing-{k}", candidate=None))
    rng.shuffle(rows)
    ontology = {"event": "unique event key; retransmissions repeat the event",
                unit: "independent sampling unit", "split": "train or holdout",
                "observed": "batch order count" if family == "delivery" else "ground truth",
                "baseline": "on-time count for old policy" if family == "delivery" else "old model prediction",
                "candidate": "on-time count for new policy" if family == "delivery" else "new model prediction"}
    brief = {"question": question, "observation": "Команда ожидает улучшение новой версии.",
             "ontology": ontology, "population": "Сравниваем на одних и тех же событиях с обоими результатами; повторные записи учитываем один раз."}
    return brief, rows, (metric, unit)


def read_rows(path):
    """CSV and JSON are equivalent for the experiment program (numbers or null)."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            for key in ("observed", "baseline", "candidate"):
                row[key] = float(row[key]) if row[key] else None
        return rows
    if path.suffix.lower() == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    raise ValueError("expected .csv or .json")


def reference(rows, metric, unit):
    unique = {r["event"]: r for r in rows if r["split"] == "holdout"
              and all(r[c] is not None for c in ("observed", "baseline", "candidate"))}
    groups = {}
    for r in unique.values():
        groups.setdefault(r[unit], []).append(r)
    def score(group, column):
        if metric == "mae":
            return st.mean(abs(r[column] - r["observed"]) for r in group)
        if metric == "ratio_of_sums":
            return sum(r[column] for r in group) / sum(r["observed"] for r in group)
        return st.mean(st.mean(r[column] == label for r in group if r["observed"] == label)
                       for label in (0, 1))
    return {"units": {k: [score(g, c) for c in ("baseline", "candidate")]
                      for k, g in groups.items()}, "n_used": len(unique)}


def inference(log, seed):
    values = [b - a for _, (a, b) in sorted(log["units"].items())]
    effect = st.mean(values)
    if not 2 <= len(values) <= 16:
        raise ValueError("exact inference supports 2..16 independent paired units")
    extreme = sum(abs(sum(d*s for d,s in zip(values, signs))) >= abs(sum(values)) - 1e-10
                  for signs in itertools.product((-1, 1), repeat=len(values)))
    rng = random.Random(seed)
    boot = sorted(st.mean(rng.choices(values, k=len(values))) for _ in range(2000))
    quartiles = st.quantiles(values, n=4, method="inclusive")
    q1, _, q3 = quartiles
    spread = q3 - q1
    unusual = [k for k,(a,b) in log["units"].items()
               if b-a < q1-1.5*spread-1e-10 or b-a > q3+1.5*spread+1e-10]
    return {"effect": effect, "p": extreme / 2**len(values), "ci95": [boot[49], boot[1949]],
            "n_units": len(values), "n_used": log["n_used"], "alpha": 0.05,
            "unit_deltas": values, "iqr_flagged_units": sorted(unusual),
            "leave_one_out_effect_range": [min((sum(values)-v)/(len(values)-1) for v in values),
                                          max((sum(values)-v)/(len(values)-1) for v in values)]}
