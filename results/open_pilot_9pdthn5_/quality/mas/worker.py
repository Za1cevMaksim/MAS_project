def summarize(rows, metric):
    groups = {}
    for row in rows:
        group_id, y, baseline, candidate = row
        if group_id not in groups:
            groups[group_id] = []
        groups[group_id].append((y, baseline, candidate))
    
    result = {}
    
    for group_id, records in groups.items():
        baseline_correct = 0
        baseline_total = 0
        candidate_correct = 0
        candidate_total = 0
        
        for y, baseline_pred, candidate_pred in records:
            baseline_total += 1
            candidate_total += 1
            if baseline_pred == y:
                baseline_correct += 1
            if candidate_pred == y:
                candidate_correct += 1
        
        if baseline_total == 0 or candidate_total == 0:
            continue
        
        baseline_score = baseline_correct / baseline_total
        candidate_score = candidate_correct / candidate_total
        
        result[group_id] = [baseline_score, candidate_score]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
