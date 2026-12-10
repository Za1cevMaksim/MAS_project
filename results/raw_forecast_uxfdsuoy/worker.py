import math
import statistics

def forecast(history, target, plan):
    # Parse target month
    target_year, target_month_name = target.split()
    target_year = int(target_year)
    
    # Map month names to indices (0-11)
    month_map = {
        'Jan': 0, 'Feb': 1, 'Mar': 2, 'Apr': 3, 'May': 4, 'Jun': 5,
        'Jul': 6, 'Aug': 7, 'Sep': 8, 'Oct': 9, 'Nov': 10, 'Dec': 11
    }
    target_month_idx = month_map[target_month_name]
    
    # Group history by State
    states = {}
    for row in history:
        state = row['State']
        if state not in states:
            states[state] = []
        states[state].append(row)
    
    result = {}
    
    for state, rows in states.items():
        # Build a dictionary mapping (year, month_idx) to turnover
        data = {}
        for row in rows:
            year_str, month_name = row['Month'].split()
            year = int(year_str)
            month_idx = month_map[month_name]
            turnover = float(row['Turnover'])
            data[(year, month_idx)] = turnover
        
        # Baseline: last_month (value from previous month)
        baseline_val = None
        prev_year = target_year - 1 if target_month_idx == 0 else target_year
        prev_month_idx = 11 if target_month_idx == 0 else target_month_idx - 1
        if (prev_year, prev_month_idx) in data:
            baseline_val = data[(prev_year, prev_month_idx)]
        
        # Candidate: seasonal_lag12 (value from 12 months ago)
        candidate_val = None
        lag_year = target_year - 1
        if (lag_year, target_month_idx) in data:
            candidate_val = data[(lag_year, target_month_idx)]
        
        # If values are missing, use 0.0 as default (or could handle differently, but spec doesn't specify)
        if baseline_val is None:
            baseline_val = 0.0
        if candidate_val is None:
            candidate_val = 0.0
        
        result[state] = [baseline_val, candidate_val]
    
    return result

def region_error(actual, predicted, metric):
    if len(actual) == 0 or len(predicted) == 0:
        return 0.0
    
    if metric == 'MAE':
        errors = [abs(a - p) for a, p in zip(actual, predicted)]
        return sum(errors) / len(errors)
    elif metric == 'RMSE':
        squared_errors = [(a - p) ** 2 for a, p in zip(actual, predicted)]
        mean_squared_error = sum(squared_errors) / len(squared_errors)
        return math.sqrt(mean_squared_error)
    else:
        raise ValueError(f"Unknown metric: {metric}")
import sys,json
p=json.load(sys.stdin)
if 'history' in p:
    result={'forecasts':forecast(p['history'],p['target'],p['plan'])}
else:
    result={'scores':{g:[region_error(series['actual'],series[k],p['metric']) for k in ('baseline','candidate')]
                      for g,series in p['series'].items()}}
print(json.dumps(result))
