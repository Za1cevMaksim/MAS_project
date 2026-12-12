def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))

    def compute_score(y, pred):
        tp = fp = tn = fn = 0
        for yi, pi in zip(y, pred):
            if yi == 1 and pi == 1:
                tp += 1
            elif yi == 0 and pi == 1:
                fp += 1
            elif yi == 0 and pi == 0:
                tn += 1
            elif yi == 1 and pi == 0:
                fn += 1

        if metric == "accuracy":
            denom = tp + fp + tn + fn
            if denom == 0:
                return None
            return (tp + tn) / denom
        elif metric == "precision":
            denom = tp + fp
            if denom == 0:
                return None
            return tp / denom
        elif metric == "recall":
            denom = tp + fn
            if denom == 0:
                return None
            return tp / denom
        elif metric == "f1":
            prec_denom = tp + fp
            rec_denom = tp + fn
            if prec_denom == 0 or rec_denom == 0:
                return None
            precision = tp / prec_denom
            recall = tp / rec_denom
            if precision + recall == 0:
                return None
            return 2 * precision * recall / (precision + recall)
        else:
            return None

    result = {}
    for group, records in groups.items():
        y = [r[0] for r in records]
        baseline = [r[1] for r in records]
        candidate = [r[2] for r in records]

        baseline_score = compute_score(y, baseline)
        candidate_score = compute_score(y, candidate)

        if baseline_score is None or candidate_score is None:
            continue

        result[group] = [baseline_score, candidate_score]

    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
