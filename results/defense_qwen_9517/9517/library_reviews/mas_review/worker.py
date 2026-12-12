def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    
    result = {}
    for group, records in groups.items():
        # Count actual negatives (y == 0)
        negatives = [r for r in records if r[0] == 0]
        n_neg = len(negatives)
        
        # Omit groups with undefined denominator (no actual negatives)
        if n_neg == 0:
            continue
        
        # False positives: predicted positive (1) but actual negative (0)
        baseline_fp = sum(1 for r in negatives if r[1] == 1)
        candidate_fp = sum(1 for r in negatives if r[2] == 1)
        
        baseline_score = baseline_fp / n_neg
        candidate_score = candidate_fp / n_neg
        
        result[group] = [baseline_score, candidate_score]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
