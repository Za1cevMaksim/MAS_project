def summarize(rows, metric):
    groups = {}
    for row in rows:
        group_id = row[0]
        if group_id not in groups:
            groups[group_id] = []
        groups[group_id].append(row[1:])

    def balanced_accuracy(y_true, y_pred):
        tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
        tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)
        fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
        fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)

        if (tp + fn) == 0 or (tn + fp) == 0:
            return None

        tpr = tp / (tp + fn)
        tnr = tn / (tn + fp)
        return (tpr + tnr) / 2

    result = {}
    for group_id, data in groups.items():
        y_true = [d[0] for d in data]
        baseline_pred = [d[1] for d in data]
        candidate_pred = [d[2] for d in data]

        baseline_score = balanced_accuracy(y_true, baseline_pred)
        candidate_score = balanced_accuracy(y_true, candidate_pred)

        if baseline_score is not None and candidate_score is not None:
            result[group_id] = [baseline_score, candidate_score]

    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
