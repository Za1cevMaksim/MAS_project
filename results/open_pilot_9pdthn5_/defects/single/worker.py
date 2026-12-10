def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        if group not in groups:
            groups[group] = []
        groups[group].append((y, baseline, candidate))
    
    def balanced_accuracy(y, pred):
        tp = fp = tn = fn = 0
        for truth, p in zip(y, pred):
            if truth == 1 and p == 1:
                tp += 1
            elif truth == 0 and p == 1:
                fp += 1
            elif truth == 0 and p == 0:
                tn += 1
            else:
                fn += 1
        if (tp + fn) == 0 or (tn + fp) == 0:
            return None
        sensitivity = tp / (tp + fn)
        specificity = tn / (tn + fp)
        return (sensitivity + specificity) / 2
    
    result = {}
    for group, records in groups.items():
        y = [r[0] for r in records]
        baseline = [r[1] for r in records]
        candidate = [r[2] for r in records]
        
        ba_baseline = balanced_accuracy(y, baseline)
        ba_candidate = balanced_accuracy(y, candidate)
        
        if ba_baseline is not None and ba_candidate is not None:
            result[group] = [ba_baseline, ba_candidate]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
