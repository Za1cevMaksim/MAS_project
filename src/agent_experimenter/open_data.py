"""Input, profiles and independent numerical checks for paired predictions."""
import csv
import json
import math
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

METRICS = ("recall", "balanced_accuracy", "accuracy", "false_positive_rate")
ROLES = ("group", "truth", "baseline", "candidate")


def read_table(path):
    if path.suffix.lower()==".json":
        rows = json.loads(path.read_text())
        if not isinstance(rows,list) or not rows or not all(isinstance(r,dict) for r in rows):
            raise ValueError("JSON must be a nonempty array of row objects")
        names = list(rows[0])
    else:
        with path.open(encoding="utf-8-sig",newline="") as f:
            reader = csv.DictReader(f)
            names, rows = reader.fieldnames, list(reader)
    if not rows or not names or len(set(names))!=len(names) or not all(names):
        raise ValueError("empty table or invalid header")
    if any(set(r)!=set(names) for r in rows):
        raise ValueError("inconsistent columns")
    return [{k:"" if v is None else str(v).strip() for k,v in r.items()} for r in rows]


def prepare(rows, roles, task_type="binary"):
    names = rows[0]
    counts = {k:Counter(r[k] for r in rows) for k in names}
    profile = {"rows":len(rows),"columns":{}}
    for k,c in counts.items():
        values = set(c)-{""}
        profile["columns"][k] = dict(missing=c.get("",0),distinct=len(values),
            kind="binary" if values and values<= {"0","1"} else "numeric" if values and all_numeric(values) else "text")
    missing = [k for k in ROLES if roles.get(k) not in names]
    if missing:
        return profile, [], "Недостающие роли колонок: "+", ".join(missing)
    if len({roles[k] for k in ROLES}) != len(ROLES):
        return profile, [], "Для четырёх ролей нужны отдельные колонки"
    complete = []
    for r in rows:
        group, *labels = (r[roles[k]] for k in ROLES)
        if task_type == "numeric":
            if not all_numeric(v for v in labels if v):
                raise ValueError("numeric observations and predictions must be finite")
            values = float
        else:
            if any(v not in ("", "0", "1") for v in labels):
                raise ValueError("binary labels and predictions must use 0/1; positive class is 1")
            values = int
        if group and all(labels):
            complete.append([group, *map(values, labels)])
    sizes = Counter(r[0] for r in complete)
    groups = {g: {"n": n} for g, n in sizes.items()}
    if task_type == "binary":
        positives = Counter(r[0] for r in complete if r[1] == 1)
        for group, info in groups.items():
            info.update(positive=positives[group], negative=info["n"]-positives[group])
    profile.update(complete_pairs=len(complete), excluded_incomplete=len(rows)-len(complete),
                   groups=groups)
    return profile, complete, "" if len(sizes)>=2 else "Для парного вывода нужны хотя бы две группы с полными парами"


def all_numeric(values):
    try:
        return all(math.isfinite(float(x)) for x in values)
    except ValueError:
        return False


def eligible_groups(profile, metric):
    """Admission depends only on group denominators, never on model performance."""
    return {g for g, counts in profile["groups"].items()
            if (metric not in ("recall","balanced_accuracy") or counts["positive"]>0)
            and (metric not in ("false_positive_rate","balanced_accuracy") or counts["negative"]>0)}


def metric_value(pairs, metric):
    if metric == "mae":
        return st.mean(abs(y-p) for y, p in pairs)
    n = len(pairs)
    pos = [(y,p) for y,p in pairs if y==1]
    neg = [(y,p) for y,p in pairs if y==0]
    if metric=="accuracy":
        return sum(y==p for y,p in pairs)/n
    if metric=="false_positive_rate":
        return st.mean(p for _,p in neg) if neg else None
    if not pos or (metric=="balanced_accuracy" and not neg):
        return None
    recall = st.mean(p for _,p in pos)
    return recall if metric=="recall" else (recall+st.mean(1-p for _,p in neg))/2


def scores(rows, metric):
    groups = defaultdict(list)
    for g,y,b,c in rows:
        groups[g].append((y,b,c))
    result = {}
    for g,records in sorted(groups.items()):
        pair = [metric_value([(r[0],r[j]) for r in records],metric) for j in (1,2)]
        if None not in pair:
            if not all(math.isfinite(value) for value in pair):
                raise ValueError(f"nonfinite reference metric for group {g}")
            result[g] = pair
    return result


def verify(units, expected):
    if not isinstance(units,dict):
        raise ValueError("summarize must return a dictionary keyed by group identifiers")
    if units.keys()!=expected.keys():
        missing = sorted(expected.keys()-units.keys())
        extra = sorted(units.keys()-expected.keys())
        raise ValueError(f"incorrect eligible group identifiers; missing {missing[:3]}, unexpected {extra[:3]}. "
                         "Return the group dictionary directly; the runner adds the units wrapper.")
    for g,pair in expected.items():
        actual = units[g]
        if not isinstance(actual,list) or len(actual)!=2 or any(type(a) not in (float,int)
                or not math.isclose(a,b,abs_tol=1e-8) for a,b in zip(actual,pair)):
            raise ValueError("computed scores disagree with the metric definition for group "+g)
