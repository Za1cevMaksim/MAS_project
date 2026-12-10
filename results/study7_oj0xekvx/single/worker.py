import json, sys, math, statistics

def main():
    data = json.load(sys.stdin)
    rows = data if isinstance(data, list) else data.get('rows', [])
    
    # Group rows by facility_id
    groups = {}
    for row in rows:
        if len(row) < 4:
            continue
        group, y, baseline, candidate = row[0], row[1], row[2], row[3]
        if group not in groups:
            groups[group] = []
        groups[group].append((y, baseline, candidate))
    
    units = {}
    for group, records in groups.items():
        # Compute recall for baseline and candidate
        # Recall = TP / (TP + FN) = TP / (actual positives)
        # Positive = 1
        
        # For baseline
        tp_baseline = 0
        fn_baseline = 0
        for y, baseline, candidate in records:
            if y == 1:
                if baseline == 1:
                    tp_baseline += 1
                else:
                    fn_baseline += 1
        
        # For candidate
        tp_candidate = 0
        fn_candidate = 0
        for y, baseline, candidate in records:
            if y == 1:
                if candidate == 1:
                    tp_candidate += 1
                else:
                    fn_candidate += 1
        
        # Check if denominator is defined (i.e., there are actual positives)
        denom_baseline = tp_baseline + fn_baseline
        denom_candidate = tp_candidate + fn_candidate
        
        # Drop groups with undefined denominator for this metric
        # The metric is recall, so denominator is actual positives
        # If either baseline or candidate has undefined denominator, we need to handle it
        # But the problem says "Drop groups with undefined denominator for this metric"
        # Since we compute separately for each prediction column, we need to check each
        # However, the output format requires both scores, so if either is undefined, we should drop the group
        # Actually, re-reading: "Compute the named primary metric separately for each prediction column within each group. ... Drop groups with undefined denominator for this metric."
        # This suggests that if the denominator is undefined for a column, that column's score is undefined.
        # But the output format is [baseline_score, candidate_score], so if either is undefined, we should drop the group.
        
        if denom_baseline == 0 or denom_candidate == 0:
            continue
        
        recall_baseline = tp_baseline / denom_baseline
        recall_candidate = tp_candidate / denom_candidate
        
        units[group] = [recall_baseline, recall_candidate]
    
    print(json.dumps({"units": units}))

if __name__ == "__main__":
    main()
