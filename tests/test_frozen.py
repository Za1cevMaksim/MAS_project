import unittest
import json
import tempfile
from pathlib import Path
from agent_experimenter.frozen import CLASS,REAL,batches,design,evaluate,issues
from agent_experimenter.frozen_report import report


class FrozenTests(unittest.TestCase):
    def test_counterexample_and_units(self):
        _,gold,_=design(CLASS)
        plan=gold|dict(h0="equal",h1="different",example_score="0.90")
        self.assertEqual(issues(plan,CLASS),["example_score"])
        plan.update(example_score=".5",measurement_unit="million AUD")
        self.assertEqual(issues(plan,CLASS),["measurement_unit"])

    def test_forecast_origins(self):
        all_months=list(batches(REAL))
        self.assertEqual(len(all_months),12)
        for (x,_,actual),(next_x,_,_) in zip(all_months,all_months[1:]):
            self.assertEqual(set(x),{"history"})
            for state,history in x["history"].items():
                self.assertEqual(len(history),12)
                self.assertEqual(history[1:]+[actual[state]],next_x["history"][state])

    def test_large_group_inference(self):
        log=evaluate(None,CLASS,9517,{})
        self.assertEqual(len(log["unit_scores"]),24)
        self.assertGreater(log["effect"],0)
        self.assertTrue(0<log["p"]<=1)

    def test_constant_forecast_fails(self):
        with self.assertRaisesRegex(ValueError,"lag rule"):
            evaluate("import json,sys\nh=json.load(sys.stdin)['history']\nprint(json.dumps({'units':{k:[1,1] for k in h}}))",
                     REAL,9517,{"executions":[]})

    def test_comparison_rejects_incomplete_and_duplicate_cells(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            manifest=dict(model="dummy",case=REAL,variant="baseline",seed_start=1,repeats=1,local_reasoning=True)
            (path/"manifest.json").write_text(json.dumps(manifest))
            record=dict(case=REAL,variant="baseline",seed=1,calls=[],checks={},success=True,tokens=0,seconds=.1)
            for records in ([],[record,record]):
                (path/"runs.jsonl").write_text("".join(json.dumps(r)+"\n" for r in records))
                with self.assertRaisesRegex(ValueError,"incomplete or duplicated"):
                    report([path])
            (path/"runs.jsonl").write_text(json.dumps(record)+"\n")
            self.assertIn("1/1",report([path]))
