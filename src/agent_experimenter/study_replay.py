"""Replay a saved experiment.py on the original CSV or row-oriented JSON."""
import json
import random
import statistics as st
import sys
from pathlib import Path

if __package__:
    from .open_data import prepare, read_table, scores, verify
    from .sandbox import run_code
    from .frozen import test_units
else:
    from runtime.open_data import prepare, read_table, scores, verify
    from runtime.sandbox import run_code
    from runtime.inference import test_units


def weighted_means(units, group_sizes, weight):
    counts = [group_sizes[group] if weight == "by_rows" else 1 for group in units]
    return [st.fmean(values, weights=counts) for values in zip(*units.values())]


def numeric_result(units, group_sizes, weight, seed):
    """Use paired routes for inference under either MAE estimand."""
    result = test_units(units, seed)
    if weight == "by_rows":
        n = sum(group_sizes.values())
        scaled = {group: [value * len(units) * group_sizes[group] / n for value in pair]
                  for group, pair in units.items()}
        weighted_test = test_units(scaled, seed)
        result.update(p=weighted_test["p"], effect=weighted_test["effect"])
        # Recompute the size-weighted effect on each resample of whole paired groups.
        pairs = [(group_sizes[group], after-before) for group, (before, after) in units.items()]
        rng = random.Random(seed)
        draws = []
        for _ in range(2000):
            sample = rng.choices(pairs, k=len(pairs))
            draws.append(sum(count*delta for count, delta in sample) / sum(count for count, _ in sample))
        draws.sort()
        result["ci95"] = [draws[49], draws[1949]]
    return result | {"overall": weighted_means(units, group_sizes, weight)}


def compute(path, plan, code, seed):
    task_type = plan.get("task_type", "binary")
    profile, rows, reason = prepare(read_table(path), plan["columns"], task_type)
    if reason:
        raise ValueError(reason)
    expected = scores(rows, plan["metric"])
    if code is None:
        units = expected
    else:
        result = run_code(code, dict(rows=rows, metric=plan["metric"]), required_fields={"units"})
        if not result.ok:
            raise ValueError(str(result.validation_error))
        units = result.parsed["units"]
        verify(units, expected)
    if len(units) < 2:
        raise ValueError("at least two eligible groups required")
    units = dict(sorted(units.items()))
    if task_type == "numeric":
        group_sizes = {g: profile["groups"][g]["n"] for g in units}
        group_weight = plan["group_weight"]
        alternate = "by_rows" if group_weight == "equal" else "equal"
        log = numeric_result(units, group_sizes, group_weight, seed)
        before, after = weighted_means(units, group_sizes, alternate)
        log.update(group_weight=group_weight, group_sizes=group_sizes)
        sensitivity = {"mae/"+alternate: dict(groups=list(units), effect=after-before)}
        unit = plan["measurement_unit"]
    else:
        log = test_units(units, seed)
        sensitivity = {}
        for metric in (plan["sensitivity_metric"], "false_positive_rate"):
            pairs = scores(rows, metric)
            sensitivity[metric] = dict(groups=list(pairs), effect=st.mean(b-a for a,b in pairs.values()) if pairs else None)
        unit = "fraction"
    return log | dict(unit_scores=units, metric=plan["metric"], measurement_unit=unit, alpha=plan["alpha"],
                      contrast=plan["estimand"],
                      metric_preference="lower" if plan["metric"] in ("mae", "false_positive_rate") else "higher",
                      profile=profile, sensitivity=sensitivity, excluded_groups=sorted(set(profile["groups"])-set(units)))


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    settings = json.loads((root/"settings.json").read_text())
    code = None if settings.get("execution") == "trusted" else (root/"worker.py").read_text()
    print(json.dumps(compute(Path(sys.argv[1]), json.loads((root/"plan.json").read_text()), code, settings["seed"]),
                     indent=2, ensure_ascii=False))
