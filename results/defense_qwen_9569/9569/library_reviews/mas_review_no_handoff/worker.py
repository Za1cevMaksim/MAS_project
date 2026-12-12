def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    
    result = {}
    for group, records in groups.items():
        if metric == "false_positive_rate":
            # FPR = FP / (FP + TN) = P(predict positive | actual negative)
            # FP: y=0, pred=1
            # TN: y=0, pred=0
            fp_b = sum(1 for y, b, c in records if y == 0 and b == 1)
            tn_b = sum(1 for y, b, c in records if y == 0 and b == 0)
            fp_c = sum(1 for y, b, c in records if y == 0 and c == 1)
            tn_c = sum(1 for y, b, c in records if y == 0 and c == 0)
            
            denom_b = fp_b + tn_b
            denom_c = fp_c + tn_c
            
            if denom_b == 0 or denom_c == 0:
                continue
            
            baseline_score = fp_b / denom_b
            candidate_score = fp_c / denom_c
            result[group] = [baseline_score, candidate_score]
        
        elif metric == "true_positive_rate":
            # TPR = TP / (TP + FN) = P(predict positive | actual positive)
            # TP: y=1, pred=1
            # FN: y=1, pred=0
            tp_b = sum(1 for y, b, c in records if y == 1 and b == 1)
            fn_b = sum(1 for y, b, c in records if y == 1 and b == 0)
            tp_c = sum(1 for y, b, c in records if y == 1 and c == 1)
            fn_c = sum(1 for y, b, c in records if y == 1 and c == 0)
            
            denom_b = tp_b + fn_b
            denom_c = tp_c + fn_c
            
            if denom_b == 0 or denom_c == 0:
                continue
            
            baseline_score = tp_b / denom_b
            candidate_score = tp_c / denom_c
            result[group] = [baseline_score, candidate_score]
        
        elif metric == "false_negative_rate":
            # FNR = FN / (FN + TP) = P(predict negative | actual positive)
            # FN: y=1, pred=0
            # TP: y=1, pred=1
            fn_b = sum(1 for y, b, c in records if y == 1 and b == 0)
            tp_b = sum(1 for y, b, c in records if y == 1 and b == 1)
            fn_c = sum(1 for y, b, c in records if y == 1 and c == 0)
            tp_c = sum(1 for y, b, c in records if y == 1 and c == 1)
            
            denom_b = fn_b + tp_b
            denom_c = fn_c + tp_c
            
            if denom_b == 0 or denom_c == 0:
                continue
            
            baseline_score = fn_b / denom_b
            candidate_score = fn_c / denom_c
            result[group] = [baseline_score, candidate_score]
        
        elif metric == "true_negative_rate":
            # TNR = TN / (TN + FP) = P(predict negative | actual negative)
            # TN: y=0, pred=0
            # FP: y=0, pred=1
            tn_b = sum(1 for y, b, c in records if y == 0 and b == 0)
            fp_b = sum(1 for y, b, c in records if y == 0 and b == 1)
            tn_c = sum(1 for y, b, c in records if y == 0 and c == 0)
            fp_c = sum(1 for y, b, c in records if y == 0 and c == 1)
            
            denom_b = tn_b + fp_b
            denom_c = tn_c + fp_c
            
            if denom_b == 0 or denom_c == 0:
                continue
            
            baseline_score = tn_b / denom_b
            candidate_score = tn_c / denom_c
            result[group] = [baseline_score, candidate_score]
        
        elif metric == "accuracy":
            # Accuracy = (TP + TN) / total
            tp_b = sum(1 for y, b, c in records if y == 1 and b == 1)
            tn_b = sum(1 for y, b, c in records if y == 0 and b == 0)
            tp_c = sum(1 for y, b, c in records if y == 1 and c == 1)
            tn_c = sum(1 for y, b, c in records if y == 0 and c == 0)
            
            total = len(records)
            if total == 0:
                continue
            
            baseline_score = (tp_b + tn_b) / total
            candidate_score = (tp_c + tn_c) / total
            result[group] = [baseline_score, candidate_score]
        
        elif metric == "precision":
            # Precision = TP / (TP + FP)
            tp_b = sum(1 for y, b, c in records if y == 1 and b == 1)
            fp_b = sum(1 for y, b, c in records if y == 0 and b == 1)
            tp_c = sum(1 for y, b, c in records if y == 1 and c == 1)
            fp_c = sum(1 for y, b, c in records if y == 0 and c == 1)
            
            denom_b = tp_b + fp_b
            denom_c = tp_c + fp_c
            
            if denom_b == 0 or denom_c == 0:
                continue
            
            baseline_score = tp_b / denom_b
            candidate_score = tp_c / denom_c
            result[group] = [baseline_score, candidate_score]
        
        elif metric == "f1_score":
            # F1 = 2 * (precision * recall) / (precision + recall)
            tp_b = sum(1 for y, b, c in records if y == 1 and b == 1)
            fp_b = sum(1 for y, b, c in records if y == 0 and b == 1)
            fn_b = sum(1 for y, b, c in records if y == 1 and b == 0)
            tp_c = sum(1 for y, b, c in records if y == 1 and c == 1)
            fp_c = sum(1 for y, b, c in records if y == 0 and c == 1)
            fn_c = sum(1 for y, b, c in records if y == 1 and c == 0)
            
            denom_prec_b = tp_b + fp_b
            denom_rec_b = tp_b + fn_b
            denom_prec_c = tp_c + fp_c
            denom_rec_c = tp_c + fn_c
            
            if denom_prec_b == 0 or denom_rec_b == 0 or denom_prec_c == 0 or denom_rec_c == 0:
                continue
            
            prec_b = tp_b / denom_prec_b
            rec_b = tp_b / denom_rec_b
            prec_c = tp_c / denom_prec_c
            rec_c = tp_c / denom_rec_c
            
            if prec_b + rec_b == 0 or prec_c + rec_c == 0:
                continue
            
            baseline_score = 2 * (prec_b * rec_b) / (prec_b + rec_b)
            candidate_score = 2 * (prec_c * rec_c) / (prec_c + rec_c)
            result[group] = [baseline_score, candidate_score]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
