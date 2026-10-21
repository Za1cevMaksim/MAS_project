from __future__ import annotations


def build_experiment_code() -> str:
    """Return the dependency-free generic experiment used by the reference workflow."""
    return r'''import json
import math
import random
import statistics
import sys


def percentile(values, q):
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    return ordered[lo] if lo == hi else ordered[lo] * (hi - pos) + ordered[hi] * (pos - lo)


def outlier_indexes(values):
    if len(values) < 4:
        return []
    q1, q3 = percentile(values, 0.25), percentile(values, 0.75)
    iqr = q3 - q1
    if iqr <= 1e-12:
        return []
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return [index for index, value in enumerate(values) if value < lo or value > hi]


def estimate(a, b, design):
    if design == "paired_continuous":
        return statistics.mean(y - x for x, y in zip(a, b))
    return statistics.mean(b) - statistics.mean(a)


def permutation_pvalue(a, b, design, rng, repeats=3000):
    observed = estimate(a, b, design)
    extreme = 0
    if design == "paired_continuous":
        differences = [y - x for x, y in zip(a, b)]
        for _ in range(repeats):
            simulated = statistics.mean(value if rng.random() < 0.5 else -value for value in differences)
            extreme += abs(simulated) >= abs(observed) - 1e-15
    else:
        combined = list(a) + list(b)
        for _ in range(repeats):
            shuffled = combined[:]
            rng.shuffle(shuffled)
            simulated = statistics.mean(shuffled[len(a):]) - statistics.mean(shuffled[:len(a)])
            extreme += abs(simulated) >= abs(observed) - 1e-15
    return (extreme + 1) / (repeats + 1)


def bootstrap_ci(a, b, design, rng, repeats=1200):
    values = []
    for _ in range(repeats):
        if design == "paired_continuous":
            indexes = [rng.randrange(len(a)) for _ in a]
            aa = [a[index] for index in indexes]
            bb = [b[index] for index in indexes]
        else:
            aa = [a[rng.randrange(len(a))] for _ in a]
            bb = [b[rng.randrange(len(b))] for _ in b]
        values.append(estimate(aa, bb, design))
    return percentile(values, 0.025), percentile(values, 0.975)


def sensitivity_data(a, b, design, scale):
    if scale == "binary":
        return a, b, []
    if design == "paired_continuous":
        differences = [y - x for x, y in zip(a, b)]
        bad = set(outlier_indexes(differences))
        clean_a = [value for index, value in enumerate(a) if index not in bad]
        clean_b = [value for index, value in enumerate(b) if index not in bad]
        anomalies = [differences[index] for index in sorted(bad)]
    else:
        bad_a, bad_b = set(outlier_indexes(a)), set(outlier_indexes(b))
        clean_a = [value for index, value in enumerate(a) if index not in bad_a]
        clean_b = [value for index, value in enumerate(b) if index not in bad_b]
        anomalies = [a[index] for index in sorted(bad_a)] + [b[index] for index in sorted(bad_b)]
    if len(clean_a) < 2 or len(clean_b) < 2:
        return a, b, anomalies
    return clean_a, clean_b, anomalies


def main():
    task = json.load(sys.stdin)
    design = task["study_design"]
    scale = task["measurement_scale"]
    a = [float(value) for value in task["group_a"]]
    b = [float(value) for value in task["group_b"]]
    if len(a) < 2 or len(b) < 2:
        raise ValueError("Both samples need at least two observations")
    if design == "paired_continuous" and len(a) != len(b):
        raise ValueError("Paired samples must have equal length")
    if scale == "binary" and any(value not in (0.0, 1.0) for value in a + b):
        raise ValueError("Binary samples must contain only 0 and 1")
    seed = int(task["seed"])
    rng = random.Random(seed)
    test_type = {
        "independent_continuous": "permutation_independent",
        "paired_continuous": "permutation_paired",
        "independent_binary": "permutation_binary",
    }[design]
    primary_estimate = estimate(a, b, design)
    primary_p = permutation_pvalue(a, b, design, rng)
    ci_low, ci_high = bootstrap_ci(a, b, design, rng)
    clean_a, clean_b, anomalies = sensitivity_data(a, b, design, scale)
    sensitivity_estimate = estimate(clean_a, clean_b, design)
    sensitivity_p = permutation_pvalue(clean_a, clean_b, design, rng)
    print(json.dumps({
        "test_type": test_type,
        "estimate_b_minus_a": primary_estimate,
        "p_value": primary_p,
        "anomalies": anomalies,
        "sensitivity_estimate_b_minus_a": sensitivity_estimate,
        "sensitivity_p_value": sensitivity_p,
        "bootstrap_ci_low": ci_low,
        "bootstrap_ci_high": ci_high,
        "alpha": float(task["alpha"]),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
'''
