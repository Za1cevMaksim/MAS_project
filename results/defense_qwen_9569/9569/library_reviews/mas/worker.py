def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        groups.setdefault(group, []).append((y, baseline, candidate))
    
    result = {}
    for group, records in groups.items():
        # Count actual negatives (y == 0) and false positives (y == 0 and flag == 1)
        actual_negatives = 0
        baseline_fp = 0
        candidate_fp = 0
        
        for y, baseline, candidate in records:
            if y == 0:
                actual_negatives += 1
                if baseline == 1:
                    baseline_fp += 1
                if candidate == 1:
                    candidate_fp += 1
        
        # Omit groups with undefined denominator (actual_negatives == 0)
        if actual_negatives > 0:
            baseline_score = baseline_fp / actual_negatives
            candidate_score = candidate_fp / actual_negatives
            result[group] = [baseline_score, candidate_score]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
