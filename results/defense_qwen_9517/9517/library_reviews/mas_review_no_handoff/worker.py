def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    
    result = {}
    for group, records in groups.items():
        if metric == "accuracy":
            correct = sum(1 for y, b, c in records if b == y)
            total = len(records)
            if total == 0:
                continue
            baseline_score = correct / total
            correct_c = sum(1 for y, b, c in records if c == y)
            candidate_score = correct_c / total
        elif metric == "precision":
            tp_b = sum(1 for y, b, c in records if b == 1 and y == 1)
            fp_b = sum(1 for y, b, c in records if b == 1 and y == 0)
            denom_b = tp_b + fp_b
            if denom_b == 0:
                baseline_score = None
            else:
                baseline_score = tp_b / denom_b
            tp_c = sum(1 for y, b, c in records if c == 1 and y == 1)
            fp_c = sum(1 for y, b, c in records if c == 1 and y == 0)
            denom_c = tp_c + fp_c
            if denom_c == 0:
                candidate_score = None
            else:
                candidate_score = tp_c / denom_c
            if baseline_score is None or candidate_score is None:
                continue
        elif metric == "recall":
            tp_b = sum(1 for y, b, c in records if b == 1 and y == 1)
            fn_b = sum(1 for y, b, c in records if b == 0 and y == 1)
            denom_b = tp_b + fn_b
            if denom_b == 0:
                baseline_score = None
            else:
                baseline_score = tp_b / denom_b
            tp_c = sum(1 for y, b, c in records if c == 1 and y == 1)
            fn_c = sum(1 for y, b, c in records if c == 0 and y == 1)
            denom_c = tp_c + fn_c
            if denom_c == 0:
                candidate_score = None
            else:
                candidate_score = tp_c / denom_c
            if baseline_score is None or candidate_score is None:
                continue
        elif metric == "f1_score":
            tp_b = sum(1 for y, b, c in records if b == 1 and y == 1)
            fp_b = sum(1 for y, b, c in records if b == 1 and y == 0)
            fn_b = sum(1 for y, b, c in records if b == 0 and y == 1)
            denom_b = tp_b + fp_b
            if denom_b == 0:
                baseline_score = None
            else:
                precision_b = tp_b / denom_b
                denom_recall_b = tp_b + fn_b
                if denom_recall_b == 0:
                    recall_b = 0
                else:
                    recall_b = tp_b / denom_recall_b
                if precision_b + recall_b == 0:
                    baseline_score = 0
                else:
                    baseline_score = 2 * precision_b * recall_b / (precision_b + recall_b)
            tp_c = sum(1 for y, b, c in records if c == 1 and y == 1)
            fp_c = sum(1 for y, b, c in records if c == 1 and y == 0)
            fn_c = sum(1 for y, b, c in records if c == 0 and y == 1)
            denom_c = tp_c + fp_c
            if denom_c == 0:
                candidate_score = None
            else:
                precision_c = tp_c / denom_c
                denom_recall_c = tp_c + fn_c
                if denom_recall_c == 0:
                    recall_c = 0
                else:
                    recall_c = tp_c / denom_recall_c
                if precision_c + recall_c == 0:
                    candidate_score = 0
                else:
                    candidate_score = 2 * precision_c * recall_c / (precision_c + recall_c)
            if baseline_score is None or candidate_score is None:
                continue
        elif metric == "false_positive_rate":
            tn_b = sum(1 for y, b, c in records if b == 0 and y == 0)
            fp_b = sum(1 for y, b, c in records if b == 1 and y == 0)
            denom_b = tn_b + fp_b
            if denom_b == 0:
                baseline_score = None
            else:
                baseline_score = fp_b / denom_b
            tn_c = sum(1 for y, b, c in records if c == 0 and y == 0)
            fp_c = sum(1 for y, b, c in records if c == 1 and y == 0)
            denom_c = tn_c + fp_c
            if denom_c == 0:
                candidate_score = None
            else:
                candidate_score = fp_c / denom_c
            if baseline_score is None or candidate_score is None:
                continue
        elif metric == "false_negative_rate":
            tp_b = sum(1 for y, b, c in records if b == 1 and y == 1)
            fn_b = sum(1 for y, b, c in records if b == 0 and y == 1)
            denom_b = tp_b + fn_b
            if denom_b == 0:
                baseline_score = None
            else:
                baseline_score = fn_b / denom_b
            tp_c = sum(1 for y, b, c in records if c == 1 and y == 1)
            fn_c = sum(1 for y, b, c in records if c == 0 and y == 1)
            denom_c = tp_c + fn_c
            if denom_c == 0:
                candidate_score = None
            else:
                candidate_score = fn_c / denom_c
            if baseline_score is None or candidate_score is None:
                continue
        elif metric == "specificity":
            tn_b = sum(1 for y, b, c in records if b == 0 and y == 0)
            fp_b = sum(1 for y, b, c in records if b == 1 and y == 0)
            denom_b = tn_b + fp_b
            if denom_b == 0:
                baseline_score = None
            else:
                baseline_score = tn_b / denom_b
            tn_c = sum(1 for y, b, c in records if c == 0 and y == 0)
            fp_c = sum(1 for y, b, c in records if c == 1 and y == 0)
            denom_c = tn_c + fp_c
            if denom_c == 0:
                candidate_score = None
            else:
                candidate_score = tn_c / denom_c
            if baseline_score is None or candidate_score is None:
                continue
        elif metric == "balanced_accuracy":
            tp_b = sum(1 for y, b, c in records if b == 1 and y == 1)
            fn_b = sum(1 for y, b, c in records if b == 0 and y == 1)
            tn_b = sum(1 for y, b, c in records if b == 0 and y == 0)
            fp_b = sum(1 for y, b, c in records if b == 1 and y == 0)
            denom_pos_b = tp_b + fn_b
            denom_neg_b = tn_b + fp_b
            if denom_pos_b == 0 or denom_neg_b == 0:
                baseline_score = None
            else:
                recall_b = tp_b / denom_pos_b
                specificity_b = tn_b / denom_neg_b
                baseline_score = (recall_b + specificity_b) / 2
            tp_c = sum(1 for y, b, c in records if c == 1 and y == 1)
            fn_c = sum(1 for y, b, c in records if c == 0 and y == 1)
            tn_c = sum(1 for y, b, c in records if c == 0 and y == 0)
            fp_c = sum(1 for y, b, c in records if c == 1 and y == 0)
            denom_pos_c = tp_c + fn_c
            denom_neg_c = tn_c + fp_c
            if denom_pos_c == 0 or denom_neg_c == 0:
                candidate_score = None
            else:
                recall_c = tp_c / denom_pos_c
                specificity_c = tn_c / denom_neg_c
                candidate_score = (recall_c + specificity_c) / 2
            if baseline_score is None or candidate_score is None:
                continue
        else:
            continue
        result[group] = [baseline_score, candidate_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
