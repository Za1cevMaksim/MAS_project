def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    result = {}
    for group, records in groups.items():
        baseline_score = None
        candidate_score = None
        baseline_neg = 0
        baseline_fp = 0
        candidate_neg = 0
        candidate_fp = 0
        for y, baseline, candidate in records:
            if y == 0:
                baseline_neg += 1
                candidate_neg += 1
                if baseline == 1:
                    baseline_fp += 1
                if candidate == 1:
                    candidate_fp += 1
        if baseline_neg > 0:
            baseline_score = baseline_fp / baseline_neg
        if candidate_neg > 0:
            candidate_score = candidate_fp / candidate_neg
        if baseline_score is not None and candidate_score is not None:
            result[group] = [baseline_score, candidate_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
