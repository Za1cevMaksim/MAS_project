def summarize(rows, metric):
    groups = {}
    for row in rows:
        g, y, b, c = row
        if g not in groups:
            groups[g] = {'y': [], 'b': [], 'c': []}
        groups[g]['y'].append(y)
        groups[g]['b'].append(b)
        groups[g]['c'].append(c)
    
    def calc_recall(y_list, pred_list):
        tp = sum(1 for y, p in zip(y_list, pred_list) if y == 1 and p == 1)
        total_pos = sum(1 for y in y_list if y == 1)
        if total_pos == 0:
            return None
        return tp / total_pos
    
    result = {}
    for g, data in groups.items():
        b_score = calc_recall(data['y'], data['b'])
        c_score = calc_recall(data['y'], data['c'])
        if b_score is not None and c_score is not None:
            result[g] = [b_score, c_score]
    return result

import json, sys
payload = json.load(sys.stdin)
units = summarize(payload['rows'], payload['metric'])
print(json.dumps({'units':units}))
