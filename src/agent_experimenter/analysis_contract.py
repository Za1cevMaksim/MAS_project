"""Facts derived solely from the experimental log available to the analyst."""
def evidence(log):
    lo, hi = log["ci95"]
    return dict(test_rejects_h0=log["p"] < log["alpha"],
                interval_contains_zero=lo <= 0 <= hi,
                effect=log["effect"], measurement_unit=log["measurement_unit"])


def errors(answer, log):
    facts = evidence(log)
    decision = "reject" if facts["test_rejects_h0"] else "insufficient"
    direction = "unclear"
    if facts["test_rejects_h0"]:
        direction = "lower" if log["effect"] < 0 else "higher"
    problems = []
    for key, expected in dict(decision=decision, direction=direction,
                              measurement_unit=log["measurement_unit"]).items():
        if answer[key] != expected:
            problems.append(f"{key}={answer[key]!r} conflicts with the numerical log and reporting rule")
    if log["measurement_unit"] not in answer["interpretation"]:
        problems.append("interpretation must include the measurement unit verbatim")
    if answer["ci_position"] != ("includes_zero" if facts["interval_contains_zero"] else "excludes_zero"):
        problems.append("ci_position conflicts with the logged bounds")
    return problems
