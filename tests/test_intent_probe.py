import unittest

from agent_experimenter.open_data import eligible_groups, scores
from agent_experimenter.open_study import BASE_CODE
from agent_experimenter.sandbox import run_code


class IntentTests(unittest.TestCase):
    def test_false_alarm_rate_uses_negative_denominator(self):
        rows=[["A",0,0,1],["A",0,1,1],["B",1,0,1]]
        metric="false_positive_rate"
        profile={"groups":{"A":{"positive":0,"negative":2},"B":{"positive":1,"negative":0}}}
        self.assertEqual(eligible_groups(profile,metric),{"A"})
        expected={"A":[0.5,1.0]}
        self.assertEqual(scores(rows,metric),expected)
        result=run_code(BASE_CODE,dict(rows=rows,metric=metric),required_fields={"units"})
        self.assertTrue(result.ok,result.validation_error)
        self.assertEqual(result.parsed["units"],expected)

    def test_objective_repair_and_metric_constraint(self):
        from agent_experimenter.objective import plan_design
        from agent_experimenter.open_study import PLAN, DESIGN
        observation="Report recall separately. Count unnecessary inspections among healthy products."
        replies=iter([
            {"passage_id":"2"},
            dict(error_to_reduce="false_alarm",
                 denominator="actual_positives",error_cost_priority="excess inspections"),
            dict(error_to_reduce="false_alarm",
                 denominator="actual_negatives",error_cost_priority="excess inspections"),
            {"metric":"false_positive_rate"},
        ])
        calls=[]
        def query(role,prompt,payload,schema):
            calls.append((payload,schema))
            return next(replies)
        context={"brief":{"observation":observation},"profile":{"rows":100}}
        plan,objective,_,schema=plan_design(query,"methodologist",context,PLAN,DESIGN)
        self.assertEqual(calls[0][0]["passages"]["2"], objective["primary_evidence"])
        self.assertEqual(calls[1][0]["primary_passage"],"Count unnecessary inspections among healthy products.")
        self.assertEqual(len(calls[2][0]["contract_errors"]),1)
        self.assertNotIn("profile",calls[1][0])
        self.assertEqual(schema["properties"]["metric"]["enum"],["false_positive_rate"])
        self.assertEqual(plan["metric"],"false_positive_rate")
        self.assertEqual(objective["denominator"],"actual_negatives")

    def test_ambiguous_intent_preserves_choice(self):
        from agent_experimenter.objective import plan_design
        from agent_experimenter.open_study import PLAN, DESIGN
        def query(role,prompt,payload,schema):
            if "passage_id" in schema["properties"]:
                return {"passage_id":"1"}
            if "denominator" in schema["properties"]:
                return dict(error_to_reduce="unspecified",
                            denominator="unspecified",error_cost_priority="unknown")
            self.assertIn("assumption",prompt)
            return {"metric":"accuracy"}
        _,_,_,schema=plan_design(query,"methodologist",{"brief":{"observation":"Is it better?"}},PLAN,DESIGN)
        self.assertEqual(schema["properties"]["metric"],PLAN["properties"]["metric"])

    def test_unsupported_denominator_does_not_get_forced_to_supported_metric(self):
        from agent_experimenter.objective import plan_design
        from agent_experimenter.open_study import PLAN, DESIGN
        calls=[]
        def query(role,prompt,payload,schema):
            calls.append(payload)
            if "passage_id" in schema["properties"]:
                return {"passage_id":"1"}
            return dict(error_to_reduce="false_alarm",
                        denominator="other",error_cost_priority="wasted investigations")
        with self.assertRaisesRegex(ValueError,"outside the supported measures"):
            plan_design(query,"methodologist",{"brief":{"observation":"Count false alarms among alerts."}},PLAN,DESIGN)
        self.assertEqual(len(calls),3)
        self.assertIn("contract_errors",calls[-1])

    def test_probe_preserves_failed_call_trace_and_cost(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from agent_experimenter import intent_probe

        def fail(args, trace, role, prompt, payload, schema):
            trace["calls"].append(dict(role=role, seconds=2, usage={"total_tokens":7}))
            raise ValueError("model error")

        with tempfile.TemporaryDirectory() as folder:
            with patch("sys.argv", ["probe","--legacy","--suite","original"]), \
                 patch.object(intent_probe.tempfile, "mkdtemp", return_value=folder), \
                 patch.object(intent_probe, "ask", side_effect=fail), patch("builtins.print"):
                intent_probe.main()
            trace=json.loads((Path(folder)/"missed_events.json").read_text())
            self.assertEqual(trace["calls"][0]["role"],"methodologist")
            self.assertEqual((trace["call_count"],trace["tokens"],trace["seconds"]), (1,7,2))
            self.assertFalse(trace["matched"])

    def test_passages_preserve_punctuation_and_source_spelling(self):
        from agent_experimenter.objective import numbered_passages

        text = "Вес 0.25.\nУчитывайте подтверждённый брак;   годные покажите отдельно!"
        self.assertEqual(numbered_passages(text), {
            "1": "Вес 0.25.", "2": "Учитывайте подтверждённый брак;",
            "3": "годные покажите отдельно!",
        })
