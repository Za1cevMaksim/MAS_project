"""Replay a saved experiment.py on the original CSV or row-oriented JSON."""
import json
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


def compute(path,plan,code,seed):
    profile,rows,reason=prepare(read_table(path),plan["columns"])
    if reason:
        raise ValueError(reason)
    result=run_code(code,dict(rows=rows,metric=plan["metric"]),required_fields={"units"})
    if not result.ok:
        raise ValueError(str(result.validation_error))
    units=result.parsed["units"]
    verify(units,scores(rows,plan["metric"]))
    if len(units)<2:
        raise ValueError("at least two eligible groups required")
    units=dict(sorted(units.items()))
    log=test_units(units,seed)
    sensitivity={}
    for metric in (plan["sensitivity_metric"],"false_positive_rate"):
        pairs=scores(rows,metric)
        sensitivity[metric]=dict(groups=list(pairs),effect=st.mean(b-a for a,b in pairs.values()) if pairs else None)
    return log|dict(unit_scores=units,metric=plan["metric"],measurement_unit="fraction",alpha=plan["alpha"],
                    contrast=plan["estimand"],metric_preference="lower" if plan["metric"]=="false_positive_rate" else "higher",
                    profile=profile,sensitivity=sensitivity,
                    excluded_groups=sorted(set(profile["groups"])-set(units)))


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    print(json.dumps(compute(Path(sys.argv[1]),json.loads((root/"plan.json").read_text()),
                             (root/"worker.py").read_text(),json.loads((root/"settings.json").read_text())["seed"]),
                     indent=2,ensure_ascii=False))
