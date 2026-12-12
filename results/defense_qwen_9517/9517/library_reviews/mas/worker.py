def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    result = {}
    for group, records in groups.items():
        baseline_neg = sum(1 for y, b, c in records if y == 0)
        candidate_neg = sum(1 for y, b, c in records if y == 0)
        if baseline_neg == 0 or candidate_neg == 0:
            continue
        baseline_fp = sum(1 for y, b, c in records if y == 0 and b == 1)
        candidate_fp = sum(1 for y, b, c in records if y == 0 and c == 1)
        baseline_score = baseline_fp / baseline_neg
        candidate_score = candidate_fp / candidate_neg
        result[group] = [baseline_score, candidate_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
