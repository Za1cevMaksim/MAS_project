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
    
    result = {}
    
    for group_id, data in groups.items():
        tp_baseline = 0
        fn_baseline = 0
        tp_candidate = 0
        fn_candidate = 0
        
        for y, baseline, candidate in data:
            if y == 1:
                if baseline == 1:
                    tp_baseline += 1
                else:
                    fn_baseline += 1
                if candidate == 1:
                    tp_candidate += 1
                else:
                    fn_candidate += 1
        
        baseline_denom = tp_baseline + fn_baseline
        candidate_denom = tp_candidate + fn_candidate
        
        if baseline_denom > 0 and candidate_denom > 0:
            baseline_recall = tp_baseline / baseline_denom
            candidate_recall = tp_candidate / candidate_denom
            result[group_id] = [baseline_recall, candidate_recall]
    
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
