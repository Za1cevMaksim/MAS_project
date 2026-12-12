def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    result = {}
    for group, records in groups.items():
        n = len(records)
        baseline_mae = sum(abs(baseline - y) for y, baseline, candidate in records) / n
        candidate_mae = sum(abs(candidate - y) for y, baseline, candidate in records) / n
        result[group] = [baseline_mae, candidate_mae]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
