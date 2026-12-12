def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    result = {}
    for group, records in groups.items():
        baseline_score = None
        candidate_score = None
        if metric == 'recall':
            baseline_tp = sum(1 for y, b, c in records if y == 1 and b == 1)
            baseline_pos = sum(1 for y, b, c in records if y == 1)
            if baseline_pos > 0:
                baseline_score = baseline_tp / baseline_pos
            candidate_tp = sum(1 for y, b, c in records if y == 1 and c == 1)
            candidate_pos = sum(1 for y, b, c in records if y == 1)
            if candidate_pos > 0:
                candidate_score = candidate_tp / candidate_pos
        if baseline_score is not None and candidate_score is not None:
            result[group] = [baseline_score, candidate_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
