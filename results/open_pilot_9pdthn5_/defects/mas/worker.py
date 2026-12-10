def summarize(rows, metric):
    groups = {}
    for row in rows:
        group_id, y, baseline, candidate = row
        if group_id not in groups:
            groups[group_id] = []
        groups[group_id].append((y, baseline, candidate))

    def compute_balanced_accuracy(y_list, pred_list):
        tp = fp = tn = fn = 0
        for y, pred in zip(y_list, pred_list):
            if y == 1 and pred == 1:
                tp += 1
            elif y == 0 and pred == 1:
                fp += 1
            elif y == 0 and pred == 0:
                tn += 1
            elif y == 1 and pred == 0:
                fn += 1

        if (tp + fn) == 0 or (tn + fp) == 0:
            return None

        tpr = tp / (tp + fn)
        tnr = tn / (tn + fp)
        return (tpr + tnr) / 2

    result = {}
    for group_id, data in groups.items():
        y_list = [d[0] for d in data]
        baseline_list = [d[1] for d in data]
        candidate_list = [d[2] for d in data]

        baseline_score = compute_balanced_accuracy(y_list, baseline_list)
        candidate_score = compute_balanced_accuracy(y_list, candidate_list)

        if baseline_score is not None and candidate_score is not None:
            result[group_id] = [baseline_score, candidate_score]

    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
