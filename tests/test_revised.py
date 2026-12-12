import unittest
from unittest.mock import patch
from agent_experimenter import revised as v
from agent_experimenter.revised_cases import PANEL, HOLDOUT, design, evaluate


class RevisedTests(unittest.TestCase):
    def test_numeric_score_and_full_review_schema(self):
        self.assertTrue(v.defects(True, {"type":"number"}))
        self.assertTrue(v.defects("", {"type":"number"}))
        problems = [{"field":k, "evidence":"Given requirement", "correction":"Recalculate"} for k in ("metric","aggregation")]
        self.assertEqual(v.defects({"findings":problems},v.REVIEW),[])
        self.assertEqual(v.defects({"findings":[]},v.REVIEW),[])

    def test_repair_before_review_without_transmitting_oracle(self):
        brief, fields, n = design(v.frozen.CLASS)
        correct = fields | dict(h0="equal",h1="different",example_score=n)
        invalid = correct | {"example_score":""}
        mistaken = correct | {"metric":"accuracy"}
        row = {"case":v.frozen.CLASS,"variant":"mas_review","checks":{}}
        responses = [(invalid,v.defects(invalid,v.PLAN)),(mistaken,[]),
                     ({"findings":[dict(field="metric",evidence="equal weights",correction="compare class recalls")]},[]),
                     (correct,[])]
        with patch.object(v,"ask",side_effect=responses) as calls:
            self.assertEqual(v.planning(None,row,brief),correct)
        repair = calls.call_args_list[1].args[4]
        self.assertEqual(set(repair),{"brief","previous","contract_errors"})
        self.assertIn("$.example_score",repair["contract_errors"][0])
        self.assertEqual([c.args[2] for c in calls.call_args_list],["methodologist","methodologist","reviewer","methodologist"])
        self.assertTrue(row["checks"]["plan"])

    def test_public_arithmetic_can_trigger_revision_after_empty_review(self):
        from types import SimpleNamespace
        brief, fields, n = design(v.frozen.CLASS)
        correct = fields | dict(h0="equal",h1="different",example_score=n)
        mistaken = correct | dict(metric="accuracy",example_score=.9)
        for variant in ("single","mas_review"):
            row = dict(case=v.frozen.CLASS,variant=variant,checks={})
            replies = [(mistaken,[]),({"findings":[]},[]),(correct,[])]
            with patch.object(v,"ask",side_effect=replies) as calls:
                v.planning(SimpleNamespace(review_tool=True),row,brief)
            self.assertTrue(row["checks"]["plan"])
            payload = calls.call_args_list[-1].args[4]
            self.assertEqual(payload["public_check"]["scores_by_rule"],{"accuracy":.9,"balanced_accuracy":.5})
            self.assertNotIn("expected_plan",payload)

    def test_engineer_receives_public_candidate_and_analyst_only_log(self):
        brief, fields, n = design(v.frozen.REAL)
        plan = fields | dict(h0="equal", h1="different", example_score=n)
        row = dict(case=v.frozen.REAL,variant="conditional",checks={},seed=9517)
        answer = dict(decision="insufficient",direction="unclear",ci_position="includes_zero",measurement_unit="million AUD",
                      interpretation="2 million AUD",limitation="one year",next_experiment="later period")
        with patch.object(v,"ask",side_effect=[({"code":"sample"},[]),(answer,[])]) as calls:
            with patch.object(v,"evaluate",return_value={"p":.5,"effect":2,"ci95":[-1,4]}):
                v.downstream(None,row,plan)
        self.assertEqual(calls.call_args_list[0].args[4]["brief"],brief)
        self.assertEqual(set(calls.call_args_list[1].args[4]),{"log"})
        self.assertTrue(all(row["checks"].values()))

    def test_panel_rejects_wrong_aggregation(self):
        for case,wrong in ((PANEL,True),(HOLDOUT,False)):
            pooled = """
import json,sys,statistics
groups = {}
rows = json.load(sys.stdin)['rows']
for site,y,a,b in rows:
    groups.setdefault(site, []).append([abs(a-y),abs(b-y)])
units = {s:list(map(statistics.mean,zip(*v))) for s,v in groups.items()}
pool = [pair for pairs in groups.values() for pair in pairs]
"""
            def program(pool):
                values = "pool" if pool else "units.values()"
                return pooled + "overall = list(map(statistics.mean,zip(*"+values+")))\nprint(json.dumps(dict(units=units,overall=overall)))"
            with self.assertRaisesRegex(ValueError,"numeric check"):
                evaluate(program(wrong),case,9517,{"executions":[]})
            self.assertEqual(evaluate(program(not wrong),case,9517,{"executions":[]}),
                             evaluate(None,case,9517,{}))

    def test_analyst_schema_supports_hours_in_panel(self):
        _, fields, example = design(HOLDOUT)
        plan = fields | dict(h0="equal", h1="different", example_score=example)
        row = dict(case=HOLDOUT, variant="conditional", checks={}, seed=9517)

        def reply(args, record, role, prompt, payload, schema):
            if role == "engineer":
                return {"code": "sample"}, []
            self.assertEqual(schema["properties"]["measurement_unit"]["enum"], ["hours"])
            answer = dict(decision="insufficient", direction="unclear", ci_position="includes_zero",
                          measurement_unit="hours", interpretation="Difference of two hours.",
                          limitation="Few sites.", next_experiment="Repeat across sites.")
            return answer, v.defects(answer, schema)

        log = dict(p=.5, effect=2, ci95=[-1,4])
        with patch.object(v, "ask", side_effect=reply), patch.object(v, "evaluate", return_value=log):
            v.downstream(None, row, plan)
        self.assertTrue(row["checks"]["interpretation"])
