import math
import statistics

def forecast(history, target, plan):
    # Parse target month
    target_parts = target.split()
    target_year = int(target_parts[0])
    target_month_name = target_parts[1]
    
    # Map month names to numbers (1-12)
    month_map = {
        'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6,
        'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
    }
    target_month_num = month_map[target_month_name]
    
    # Group history by State
    states = {}
    for row in history:
        state = row['State']
        if state not in states:
            states[state] = []
        states[state].append(row)
    
    result = {}
    
    for state, rows in states.items():
        # Build a dictionary keyed by (year, month_num) -> turnover
        data = {}
        for row in rows:
            parts = row['Month'].split()
            year = int(parts[0])
            month_name = parts[1]
            month_num = month_map[month_name]
            turnover = float(row['Turnover'])
            data[(year, month_num)] = turnover
        
        # Baseline: last_month (value from previous month)
        baseline_val = None
        prev_year = target_year - 1 if target_month_num == 1 else target_year
        prev_month = 12 if target_month_num == 1 else target_month_num - 1
        if (prev_year, prev_month) in data:
            baseline_val = data[(prev_year, prev_month)]
        
        # Candidate: seasonal_lag12 (value from 12 months ago)
        candidate_val = None
        lag_year = target_year - 1
        if (lag_year, target_month_num) in data:
            candidate_val = data[(lag_year, target_month_num)]
        
        # If either is missing, we cannot compute a valid forecast pair.
        # However, the problem implies we should return something. 
        # Typically in such tasks, if data is missing, we might return None or 0.
        # Given the example return shape has numbers, and the prompt says "compute two forecasts",
        # we assume the data exists for the required lags. If not, we'll default to 0.0 to avoid errors.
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
        raise ValueError("Unknown metric")
import sys,json
p=json.load(sys.stdin)
if 'history' in p:
    result={'forecasts':forecast(p['history'],p['target'],p['plan'])}
else:
    result={'scores':{g:[region_error(series['actual'],series[k],p['metric']) for k in ('baseline','candidate')]
                      for g,series in p['series'].items()}}
print(json.dumps(result))
