def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))

    def balanced_accuracy(records):
        tp = fp = tn = fn = 0
        for y, pred in records:
            if y == 1 and pred == 1:
                tp += 1
            elif y == 0 and pred == 1:
                fp += 1
            elif y == 0 and pred == 0:
                tn += 1
            else:
                fn += 1
        pos_total = tp + fn
        neg_total = tn + fp
        if pos_total == 0 or neg_total == 0:
            return None
        recall_pos = tp / pos_total
        recall_neg = tn / neg_total
        return (recall_pos + recall_neg) / 2.0

    result = {}
    for group, records in groups.items():
        baseline_records = [(y, b) for (y, b, c) in records]
        candidate_records = [(y, c) for (y, b, c) in records]
        baseline_score = balanced_accuracy(baseline_records)
        candidate_score = balanced_accuracy(candidate_records)
        if baseline_score is not None and candidate_score is not None:
            result[group] = [baseline_score, candidate_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
