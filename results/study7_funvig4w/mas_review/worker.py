def summarize(rows, metric):
    groups = {}
    for row in rows:
        group_id = row[0]
        y = row[1]
        baseline = row[2]
        candidate = row[3]
        if group_id not in groups:
            groups[group_id] = []
        groups[group_id].append((y, baseline, candidate))
    
    def compute_balanced_accuracy(y_true, y_pred):
        tp = tn = fp = fn = 0
        for yt, yp in zip(y_true, y_pred):
            if yt == 1 and yp == 1:
                tp += 1
            elif yt == 0 and yp == 0:
                tn += 1
            elif yt == 0 and yp == 1:
                fp += 1
            else:
                fn += 1
        
        if tp + fn == 0 or tp + fp == 0:
            return None
        
        tpr = tp / (tp + fn)
        tnr = tn / (tn + fp)
        
        return (tpr + tnr) / 2
    
    result = {}
    for group_id, data in groups.items():
        y_true = [d[0] for d in data]
        baseline_preds = [d[1] for d in data]
        candidate_preds = [d[2] for d in data]
        
        baseline_score = compute_balanced_accuracy(y_true, baseline_preds)
        candidate_score = compute_balanced_accuracy(y_true, candidate_preds)
        
        if baseline_score is not None and candidate_score is not None:
            result[group_id] = [baseline_score, candidate_score]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
