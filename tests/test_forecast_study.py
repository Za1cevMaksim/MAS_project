import unittest

from agent_experimenter.forecast_replay import compute, label, month_id
from agent_experimenter.forecast_study import bind

SOURCE = """
def forecast(history, target, plan):
    months='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    def index(text):
        year,month=text.split()
        return int(year)*12+months.index(month)
    target_index=index(target)
    groups={}
    for row in history:
        t=index(row['Month'])
        if t>=target_index:
            raise ValueError('future visible')
        groups.setdefault(row['State'],{})[t]=float(row['Turnover'])
    return {g:[v[target_index-1],v[target_index-12]] for g,v in groups.items()}

def region_error(actual,predicted,metric):
    return sum(abs(a-b) for a,b in zip(actual,predicted))/len(actual)
"""


class RawForecastTests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(State=g,Month=label(t),Industry="Test",Turnover=str(t%23+n)) for
                   t in range(month_id("2020 Jan"),month_id("2022 Apr")) for n,g in enumerate(("A","B","C"))]
        self.plan=dict(industry="Test",start="2022 Jan",end="2022 Mar",baseline="last_month",
                       candidate="seasonal_lag12",metric="MAE")

    def test_history_cutoff_and_changed_target(self):
        first,_=compute(self.rows,self.plan,bind(SOURCE),7)
        self.rows[-1]["Turnover"]="9999"
        second,_=compute(self.rows,self.plan,bind(SOURCE),7)
        self.assertNotEqual(first["unit_scores"],second["unit_scores"])
        for a,b in zip(first["forecasts"],second["forecasts"],strict=True):
            self.assertEqual([a["baseline"],a["candidate"]],[b["baseline"],b["candidate"]])

    def test_using_current_month_is_rejected(self):
        with self.assertRaises(ValueError):
            compute(self.rows,self.plan,bind(SOURCE.replace("v[target_index-1]","v[target_index]")),7)

    def test_incorrect_error_formula_is_rejected(self):
        with self.assertRaisesRegex(ValueError,"region_error"):
            compute(self.rows,self.plan,bind(SOURCE.replace("abs(a-b)","(a-b)**2")),7)

    def test_named_forecasts_equivalent_to_ordered_pairs(self):
        named=SOURCE.replace("[v[target_index-1],v[target_index-12]]",
                             "{'candidate':v[target_index-12], 'baseline':v[target_index-1]}")
        log,_=compute(self.rows,self.plan,bind(named),7)
        original,_=compute(self.rows,self.plan,bind(SOURCE),7)
        self.assertEqual(log,original)

    def test_full_runner_repairs_swapped_evidence(self):
        import contextlib
        import csv
        import io
        import json
        import sys
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from agent_experimenter import forecast_study

        analyst_attempts=[]
        def model(args,trace,role,prompt,payload,schema):
            if role=="methodologist":
                self.assertNotIn("forecasts",payload)
                return dict(question="Do seasonal forecasts reduce error?",industry="Test",baseline="last_month",
                            candidate="seasonal_lag12",metric="MAE",evaluation_months="12",rationale="Monthly lag comparison"),[]
            if role=="engineer":
                return {"code":SOURCE},[]
            log=payload["log"]
            self.assertNotIn("forecasts",log)
            group=next(iter(log["regions"]))
            pair=log["regions"][group]
            analyst_attempts.append(role)
            # First answer deliberately misstates the measured baseline score.
            return dict(interpretation="The signed change is measured in million AUD.",evidence_region=group,
                        regional_baseline_error=pair["baseline"]+(1 if len(analyst_attempts)==1 else 0),
                        regional_candidate_error=pair["candidate"],limitation="Three groups.",
                        next_experiment="Evaluate the following year."),[]

        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"results").mkdir()
            data=root/"raw.csv"
            with data.open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=list(self.rows[0]))
                writer.writeheader()
                writer.writerows(self.rows)
            with patch.object(forecast_study.frozen,"ROOT",root),patch.object(forecast_study,"ask",side_effect=model),patch.object(
                    sys,"argv",["forecast-study","--data",str(data),"--observation","Does seasonality help?"]),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(forecast_study.main(),0)
            result=next((root/"results").iterdir())
            self.assertEqual(len(analyst_attempts),2)
            self.assertTrue(json.loads((result/"trace.json").read_text())["reproduced"])
            self.assertEqual(json.loads((result/"log.json").read_text())["forecast_count"],36)
