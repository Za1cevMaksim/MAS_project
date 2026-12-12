def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))

    def compute_score(records, model_key):
        tp = fp = tn = fn = 0
        for y, baseline, candidate in records:
            pred = baseline if model_key == 'baseline' else candidate
            if y == 1 and pred == 1:
                tp += 1
            elif y == 0 and pred == 1:
                fp += 1
            elif y == 0 and pred == 0:
                tn += 1
            elif y == 1 and pred == 0:
                fn += 1

        if metric == 'accuracy':
            total = tp + fp + tn + fn
            if total == 0:
                return None
            return (tp + tn) / total

        elif metric == 'precision':
            denom = tp + fp
            if denom == 0:
                return None
            return tp / denom

        elif metric == 'recall':
            denom = tp + fn
            if denom == 0:
                return None
            return tp / denom

        elif metric == 'f1':
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            if precision + recall == 0:
                return None
            return 2 * precision * recall / (precision + recall)

        elif metric == 'balanced_accuracy':
            tpr = tp / (tp + fn) if (tp + fn) > 0 else None
            tnr = tn / (tn + fp) if (tn + fp) > 0 else None
            if tpr is None or tnr is None:
                return None
            return (tpr + tnr) / 2

        elif metric == 'auc':
            # Compute AUC using trapezoidal rule on ROC curve
            # Sort by predicted score (here binary, so just two points)
            # For binary predictions, AUC = (TPR - FPR) / 2 + 0.5 if both classes present
            # More precisely: AUC = (TPR - FPR) / 2 + 0.5 when using threshold 0.5
            # But since predictions are binary, we can compute directly:
            # AUC = (TPR - FPR) / 2 + 0.5
            # However, standard formula for binary: AUC = (TPR - FPR) / 2 + 0.5
            # Let's compute TPR and FPR
            tpr = tp / (tp + fn) if (tp + fn) > 0 else None
            fpr = fp / (fp + tn) if (fp + tn) > 0 else None
            if tpr is None or fpr is None:
                return None
            return (tpr - fpr) / 2 + 0.5

        else:
            return None

    result = {}
    for group, records in groups.items():
        baseline_score = compute_score(records, 'baseline')
        candidate_score = compute_score(records, 'candidate')
        if baseline_score is not None and candidate_score is not None:
            result[group] = [baseline_score, candidate_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
