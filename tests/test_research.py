import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent_experimenter import research
from agent_experimenter.studies import CASES, dataset, inference, read_rows, reference


class ResearchTests(unittest.TestCase):
    def test_benchmark_signals_and_false_pooled_effect(self):
        for case in CASES:
            brief, rows, spec = dataset(case)
            gold = reference(rows, *spec)
            stats = inference(gold, 42)
            self.assertEqual(stats["n_units"], 10)
            self.assertEqual(stats["n_used"], 336)
            self.assertEqual(stats["p"] < .05, int(case[1:]) % 2 == 1)
            self.assertNotIn("rows", brief)
        _, rows, (metric, unit) = dataset("S02")
        pooled = [dict(row, **{unit:"pooled"}) for row in rows]
        a, b = reference(pooled, metric, unit)["units"]["pooled"]
        self.assertGreater(b-a, .6)
        self.assertEqual(inference(reference(rows, metric, unit), 42)["effect"], 0)

    def test_csv_missing_zero(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "events.csv"
            path.write_text("observed,baseline,candidate\n1,0,\n")
            self.assertEqual(read_rows(path), [{"observed":1, "baseline":0, "candidate":None}])

    def test_frozen_fixture_effects_and_exact_sign_flip(self):
        expected = {"S01":(-.8,22/1024), "S02":(0,1), "S03":(.4,22/1024), "S04":(0,1)}
        for case,(effect,p) in expected.items():
            _,rows,spec = dataset(case)
            stats = inference(reference(rows,*spec),11)
            self.assertAlmostEqual(stats["effect"],effect)
            self.assertEqual(stats["p"],p)
            self.assertLess(stats["ci95"][0],stats["ci95"][1])

    def test_handoffs_and_reviewer_revision(self):
        payloads = []
        def scripted(args, record, role, prompt, payload, schema):
            payloads.append((role, copy.deepcopy(payload)))
            record["calls"].append({"role":role})
            if role.startswith("methodologist"):
                return dict(h0="equal",h1="different",metric="mae",unit="shop",comparator="baseline",
                            population="holdout", exclusions="deduplicate complete pairs",assumptions="independent shops",
                            split="holdout",missing="complete_pairs",duplicate="one_per_event",alternative="two_sided")
            if role=="reviewer":
                return {"verdict":"revise","feedback":"fix score grouping"}
            if role=="analyst":
                return dict(decision="reject",direction="lower",interpretation="lower error",
                            limitation="ten shops",next_experiment="new holdout")
            return {"code": """import sys,json,statistics
rows=json.load(sys.stdin)['rows']
events={r['event']:r for r in rows if r['split']=='holdout' and r['candidate'] is not None and r['baseline'] is not None}
groups={}
for r in events.values():
    groups.setdefault(r['shop'],[]).append(r)
scores={k:[statistics.mean(abs(r[c]-r['observed']) for r in g) for c in ('baseline','candidate')] for k,g in groups.items()}
print(json.dumps({'units':scores,'n_used':len(events)}))
"""}
        with patch.object(research,"call",scripted):
            r = research.run(SimpleNamespace(data=None,seed=42,model="fixture"),"S01",0,"mas_review")
        self.assertTrue(r["success"],r)
        self.assertFalse(r["first_success"])
        self.assertEqual([role for role,_ in payloads],["methodologist","engineer","reviewer",
            "methodologist_revision","engineer_revision","analyst"])
        self.assertEqual(set(payloads[1][1]), {"plan","columns"})
        self.assertEqual(set(payloads[-1][1]), {"log"})
        self.assertNotIn("rows",payloads[0][1])
        # An actual researcher may have no private answer key.
        brief, rows, _ = dataset("S01")
        with tempfile.TemporaryDirectory() as d:
            data_path, brief_path = Path(d)/"data.json", Path(d)/"brief.json"
            data_path.write_text(json.dumps(rows))
            brief_path.write_text(json.dumps(brief))
            args = SimpleNamespace(data=data_path,brief=brief_path,gold_metric=None,gold_unit=None,
                                   seed=42,model="fixture")
            with patch.object(research,"call",scripted):
                custom = research.run(args,"custom",0,"mas")
        self.assertTrue(custom["success"], custom)
        self.assertFalse(custom["scored"])
        self.assertNotIn("design", custom["checks"])

    def test_contract_and_numeric_oracle_reject_invalid_outputs(self):
        with self.assertRaises(ValueError):
            research.validate({"code":"x","gold":42}, research.CODE)
        with self.assertRaises(ValueError):
            research.clean_log({"units":{"a":[0,float("nan")],"b":[1,2]},"n_used":3})
        log = {"units":{"a":[1,2],"b":[2,1]},"n_used":4}
        wrong = copy.deepcopy(log)
        wrong["units"]["a"] = [2,1]
        self.assertFalse(research.matches(wrong,log))

    def test_executable_code_with_wrong_event_count_needs_repair(self):
        _, rows, _ = dataset("S01")
        record = {"executions":[]}
        code = """import json
print(json.dumps({'units':{'u00':[1,2],'u01':[2,3]},'n_used':2}))
"""
        with self.assertRaisesRegex(ValueError,"eligible unique events"):
            research.execute(code, rows, record, "primary")
        self.assertFalse(record["executions"][0]["ok"])

    def test_wrong_handoff_rejected_before_request(self):
        with self.assertRaisesRegex(ValueError,"unexpected input"):
            research.call(None, {}, "analyst", "", {"log":{}, "rows":[]}, research.REPORT)
