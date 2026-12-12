def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    
    result = {}
    for group, records in groups.items():
        # Count actual negatives (y == 0)
        actual_negatives = sum(1 for (y, b, c) in records if y == 0)
        
        # Omit groups with undefined denominator (no actual negatives)
        if actual_negatives == 0:
            continue
        
        # Count false positives for baseline (y == 0 and baseline == 1)
        baseline_fp = sum(1 for (y, b, c) in records if y == 0 and b == 1)
        
        # Count false positives for candidate (y == 0 and candidate == 1)
        candidate_fp = sum(1 for (y, b, c) in records if y == 0 and c == 1)
        
        # Compute false positive rate for each
        baseline_fpr = baseline_fp / actual_negatives
        candidate_fpr = candidate_fp / actual_negatives
        
        result[group] = [baseline_fpr, candidate_fpr]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
