def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))

    def balanced_accuracy(records):
        tp = sum(1 for y, pred, _ in records if y == 1 and pred == 1)
        tn = sum(1 for y, pred, _ in records if y == 0 and pred == 0)
        fp = sum(1 for y, pred, _ in records if y == 0 and pred == 1)
        fn = sum(1 for y, pred, _ in records if y == 1 and pred == 0)
        tpr = tp / (tp + fn) if (tp + fn) > 0 else None
        tnr = tn / (tn + fp) if (tn + fp) > 0 else None
        if tpr is None or tnr is None:
            return None
        return (tpr + tnr) / 2

    result = {}
    for group, records in groups.items():
        baseline_records = [(y, b, c) for (y, b, c) in records]
        candidate_records = [(y, c, b) for (y, b, c) in records]
        baseline_score = balanced_accuracy(baseline_records)
        candidate_score = balanced_accuracy(candidate_records)
        if baseline_score is not None and candidate_score is not None:
            result[group] = [baseline_score, candidate_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
