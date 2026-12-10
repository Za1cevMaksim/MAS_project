"""Cases and private evaluation for protocol 6."""
import math
import random
import statistics
from collections import defaultdict

from . import frozen
from .sandbox import run_code

PANEL = "unequal_panel"
HOLDOUT = "heldout_panel"
DEV = (frozen.REAL, frozen.CLASS, PANEL)
CASES = (*DEV, HOLDOUT)


def design(case):
    if case in (frozen.REAL, frozen.CLASS):
        return frozen.design(case)
    common = ("Compare paired predictions on held-out records. The target is measured in hours. "
              "Report mean absolute error. Existing predictions are the baseline. ")
    if case == PANEL:
        instruction = ("Each site must have equal influence regardless of sample count. "
                       "Worked example: candidate absolute errors at A are [1,1,1], at B [5].")
        aggregation, example = "rows_then_sites", 3.0
    elif case == HOLDOUT:
        instruction = ("Every individual record must have equal influence, including across sites. "
                       "Worked example: candidate absolute errors at A are [2,2], at B [8].")
        aggregation, example = "pool_rows", 4.0
    else:
        raise ValueError(f"unknown case {case}")
    brief = common + instruction + " Give the overall candidate score for the example."
    expected = dict(observation_unit="record", independent_unit="site", measurement_unit="hours",
                    metric="mae", better="lower", aggregation=aggregation, comparator="existing_prediction",
                    evaluation="heldout_records")
    return brief, expected, example


def interface(case):
    if case == frozen.REAL:
        return ("stdin: {history:{territory:[12 previous monthly turnovers, oldest first]}}. "
                "For each territory output forecasts [baseline,candidate] for the next month. "
                "Return {units:{territory:[baseline,candidate]}}. Preserve all keys.")
    if case == frozen.CLASS:
        return ("stdin: {rows:[[factory,true_class,incumbent_prediction,challenger_prediction],...]}. "
                "Return {units:{factory:[incumbent_score,challenger_score]}} for all factories.")
    return ("stdin: {rows:[[site,observed,existing_prediction,new_prediction],...]}. "
            "Return {units:{site:[existing_MAE,new_MAE]},overall:[existing_score,new_score]}. "
            "Apply the weighting specified by the plan to overall.")


def panel_rows(case):
    rng = random.Random(674 if case == PANEL else 275)
    rows = []
    for i, count in enumerate((2, 3, 5, 7, 12, 18, 26, 37)):
        for _ in range(count):
            truth = rng.randint(20, 50)
            rows.append([f"S{i}", truth, truth + rng.randint(3, 6),
                         truth + rng.randint(7, 10) if i < 6 else truth + rng.randint(0, 2)])
    rng.shuffle(rows)
    return rows


def evaluate(code, case, seed, record):
    if case in (frozen.REAL, frozen.CLASS):
        return frozen.evaluate(code, case, seed, record)
    rows = panel_rows(case)
    by_site = defaultdict(list)
    for site, truth, old, new in rows:
        by_site[site].append((abs(old-truth), abs(new-truth)))
    units = {s: list(map(statistics.mean, zip(*pairs))) for s, pairs in by_site.items()}
    # Scale site contributions so their unweighted mean is the requested estimand.
    weights = {s: 1 if case == PANEL else len(units)*len(pairs)/len(rows) for s, pairs in by_site.items()}
    weighted = {s: [weights[s]*x for x in pair] for s, pair in units.items()}
    overall = list(map(statistics.mean, zip(*weighted.values())))
    if code is not None:
        result = run_code(code, {"rows": rows}, required_fields={"units", "overall"})
        record["executions"].append(dict(seconds=result.duration_s, rss=result.runner_peak_memory_bytes,
                                         error=result.validation_error))
        if not result.ok:
            raise ValueError(str(result.validation_error) + " " + str(result.stderr)[-400:])
        got = result.parsed
        if not isinstance(got["units"], dict) or set(got["units"]) != set(units):
            raise ValueError("site keys differ from input")
        for actual, expected in [(got["overall"], overall), *((got["units"][s], p) for s,p in units.items())]:
            if not (isinstance(actual, list) and len(actual) == 2 and
                    all(type(a) in (int,float) and math.isclose(a,b,abs_tol=1e-8) for a,b in zip(actual,expected))):
                raise ValueError("site or overall scores disagree with numeric check")
    log = frozen.test_units(weighted, seed)
    return log | dict(unit_scores=units, overall=overall, site_weights=weights,
                      inference_basis="paired site contributions at fixed observed site weights")
