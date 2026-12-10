def summarize(rows, metric):
    groups = {}
    for row in rows:
        group, y, baseline, candidate = row
        if group not in groups:
            groups[group] = {'y': [], 'baseline': [], 'candidate': []}
        groups[group]['y'].append(y)
        groups[group]['baseline'].append(baseline)
        groups[group]['candidate'].append(candidate)
    
    def compute_accuracy(y_list, pred_list):
        if not y_list:
            return None
        correct = sum(1 for y, p in zip(y_list, pred_list) if y == p)
        return correct / len(y_list)
    
    result = {}
    for group, data in groups.items():
        baseline_score = compute_accuracy(data['y'], data['baseline'])
        candidate_score = compute_accuracy(data['y'], data['candidate'])
        
        if baseline_score is not None and candidate_score is not None:
            result[group] = [baseline_score, candidate_score]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
