"""Portable runner for monthly turnover studies, using only history available at each origin."""
import calendar
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

if __package__:
    from .frozen import test_units
    from .sandbox import run_code
else:
    from runtime.inference import test_units
    from runtime.sandbox import run_code

MONTHS = list(calendar.month_abbr)[1:]
LAGS = {"last_month":[1], "mean_last_3":[1,2,3], "seasonal_lag12":[12],
        "mean_last_two_seasons":[12,24]}


def month_id(value):
    year, month = value.split()
    return int(year)*12 + MONTHS.index(month)


def label(t):
    return f"{t//12} {MONTHS[t%12]}"


def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or not {"Industry","Month","State","Turnover"} <= rows[0].keys():
        raise ValueError("expected monthly State, Industry, Month and Turnover columns")
    return rows


def compute(rows, plan, worker, seed, resources=None):
    sector = plan["industry"]
    raw = [r for r in rows if r["Industry"]==sector]
    values = defaultdict(dict)
    by_month = defaultdict(list)
    for r in raw:
        t = month_id(r["Month"])
        group = r["State"]
        value = float(r["Turnover"])
        if not math.isfinite(value) or t in values[group]:
            raise ValueError(f"invalid or duplicate value for {group}, {r['Month']}")
        values[group][t] = value
        by_month[t].append({k:r[k] for k in ("Month","State","Turnover")})
    if len(values)<2:
        raise ValueError("paired regional inference needs at least two regions")
    start, end = month_id(plan["start"]), month_id(plan["end"])
    rules = [LAGS[plan[k]] for k in ("baseline","candidate")]
    errors = defaultdict(list)
    forecasts = []
    if resources is None:
        resources = []
    for t in range(start,end+1):
        # Isolate each origin: the worker process has no rows from t or later.
        history = [r for u in sorted(by_month,reverse=True) if u<t for r in by_month[u]]
        eligible = {g for g,s in values.items() if t in s and all(t-lag in s for rule in rules for lag in rule)}
        if eligible!=values.keys():
            raise ValueError(f"incomplete regional panel or missing lag at {label(t)}")
        payload = dict(history=history,target=label(t),plan=plan)
        result = run_code(worker,payload,required_fields={"forecasts"})
        resources.append(dict(target=label(t),seconds=result.duration_s,rss_bytes=result.runner_peak_memory_bytes))
        if not result.ok:
            raise ValueError(str(result.validation_error)+" "+str(result.stderr)[-600:])
        predictions = result.parsed["forecasts"]
        if not isinstance(predictions,dict) or predictions.keys()!=eligible:
            raise ValueError(f"output keys were {list(predictions)[:4] if isinstance(predictions,dict) else type(predictions).__name__}; "
                             f"expected the actual region names, e.g. {sorted(eligible)[:3]}. "
                             "Inside your state loop assign output[state_name]=[baseline_value,candidate_value].")
        for g in sorted(eligible):
            pair = predictions[g]
            if isinstance(pair,dict) and set(pair)=={"baseline","candidate"}:
                pair = [pair["baseline"],pair["candidate"]]
            ref = [statistics.mean(values[g][t-lag] for lag in rule) for rule in rules]
            if not isinstance(pair,list) or len(pair)!=2 or any(type(x) not in (int,float) or
                    not math.isclose(x,y,abs_tol=1e-8) for x,y in zip(pair,ref)):
                raise ValueError(f"forecast for {g}, {label(t)} does not implement planned lag rules")
            actual = values[g][t]
            errors[g].append([abs(x-actual) for x in pair])
            forecasts.append(dict(month=label(t),region=g,actual=actual,baseline=pair[0],candidate=pair[1]))
    metric = plan["metric"]
    def summarize(column):
        return statistics.mean(column) if metric=="MAE" else math.sqrt(statistics.mean(x*x for x in column))
    scores = {g:list(map(summarize,zip(*pairs))) for g,pairs in errors.items()}
    series = {g:{k:[] for k in ("actual","baseline","candidate")} for g in scores}
    for row in forecasts:
        for k,column in series[row["region"]].items():
            column.append(row[k])
    result = run_code(worker,dict(series=series,metric=metric),required_fields={"scores"})
    resources.append(dict(seconds=result.duration_s,rss_bytes=result.runner_peak_memory_bytes))
    if not result.ok:
        raise ValueError(str(result.validation_error)+" "+str(result.stderr)[-600:])
    measured = result.parsed["scores"]
    if not isinstance(measured,dict) or measured.keys()!=scores.keys():
        raise ValueError("incorrect regional score keys")
    for g,pair in scores.items():
        got = measured[g]
        if not isinstance(got,list) or len(got)!=2 or not all(type(x) in (float,int) and
                math.isclose(x,y,abs_tol=1e-8) for x,y in zip(got,pair)):
            raise ValueError(f"region_error does not compute {metric} for {g}")
    scores = measured
    log = test_units(scores,seed) | dict(unit_scores=scores,metric=metric,measurement_unit="million AUD",
                alpha=.05,contrast="candidate minus baseline error; lower is better",
                period=[plan["start"],plan["end"]],industry=sector,baseline_rule=plan["baseline"],
                candidate_rule=plan["candidate"],paired_unit="region",horizon_months=1,
                forecast_count=len(forecasts),forecasts=forecasts)
    return log,resources


if __name__=="__main__":
    folder = Path(__file__).resolve().parent
    plan=json.loads((folder/"plan.json").read_text())
    log,_=compute(read_csv(Path(sys.argv[1])),plan,(folder/"worker.py").read_text(),plan["seed"])
    print(json.dumps(log,indent=2,ensure_ascii=False))
