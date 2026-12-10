"""Create paired predictions from observed turnover with a strictly earlier information cutoff."""
import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    history = defaultdict(dict)
    with (HERE.parent/"aus_retail.csv").open() as stream:
        for row in csv.DictReader(stream):
            if row["Industry"] == "Takeaway food services":
                date = datetime.strptime(row["Month"], "%Y %b")
                history[row["State"]][date.year*12+date.month-1] = float(row["Turnover"])
    with (HERE/"downturns.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["region","target_month","decline_observed","recent_signal","seasonal_signal"])
        for region, series in sorted(history.items()):
            for t in range(2016*12, 2019*12):
                if all(k in series for k in (t,t-1,t-2,t-12,t-13)):
                    writer.writerow([region,f"{t//12}-{1+t%12:02}",int(series[t]<series[t-1]),
                                     int(series[t-1]<series[t-2]),int(series[t-12]<series[t-13])])


if __name__ == "__main__":
    main()
