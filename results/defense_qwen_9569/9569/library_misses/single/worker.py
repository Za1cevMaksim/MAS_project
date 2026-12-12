def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    result = {}
    for group, records in groups.items():
        n = len(records)
        if n == 0:
            continue
        tp_b = sum(1 for y, b, c in records if y == 1 and b == 1)
        tn_b = sum(1 for y, b, c in records if y == 0 and b == 0)
        tp_c = sum(1 for y, b, c in records if y == 1 and c == 1)
        tn_c = sum(1 for y, b, c in records if y == 0 and c == 0)
        pos_b = sum(1 for y, b, c in records if y == 1)
        neg_b = sum(1 for y, b, c in records if y == 0)
        pos_c = pos_b
        neg_c = neg_b
        if pos_b == 0 or neg_b == 0:
            continue
        tpr_b = tp_b / pos_b
        tnr_b = tn_b / neg_b
        tpr_c = tp_c / pos_c
        tnr_c = tn_c / neg_c
        baseline_score = (tpr_b + tnr_b) / 2.0
        candidate_score = (tpr_c + tnr_c) / 2.0
        result[group] = [baseline_score, candidate_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
