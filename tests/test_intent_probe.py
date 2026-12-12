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

    def test_objective_binds_false_alarm_denominator_and_metric(self):
        from agent_experimenter.objective import plan_design
        from agent_experimenter.open_study import PLAN, DESIGN

        observation = "Report recall separately. Count unnecessary inspections among healthy products."
        calls = []

        def query(role, prompt, payload, schema):
            calls.append((payload, schema))
            if "criterion" in schema["properties"]:
                return {"passage_id": "2", "criterion": "false_alerts_among_event_free_items"}
            return {"metric": "false_positive_rate"}

        context = {"brief": {"observation": observation}, "profile": {"rows": 100}}
        plan, objective, _, schema = plan_design(query, "methodologist", context, PLAN, DESIGN)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][0]["passages"]["2"], objective["primary_evidence"])
        self.assertNotIn("profile", calls[0][0])
        self.assertEqual(calls[1][0]["research_objective"], objective)
        self.assertEqual(schema["properties"]["metric"]["enum"], ["false_positive_rate"])
        self.assertEqual(plan["metric"], "false_positive_rate")
        self.assertEqual(objective["denominator"], "actual_negatives")

    def test_ambiguous_intent_preserves_choice(self):
        from agent_experimenter.objective import plan_design
        from agent_experimenter.open_study import PLAN, DESIGN

        def query(role, prompt, payload, schema):
            if "criterion" in schema["properties"]:
                return {"passage_id": "1", "criterion": "unspecified"}
            self.assertIn("assumption", prompt)
            return {"metric": "accuracy"}

        context = {"brief": {"observation": "Is it better?"}}
        _, objective, _, schema = plan_design(query, "methodologist", context, PLAN, DESIGN)
        self.assertEqual(objective["denominator"], "unspecified")
        self.assertEqual(schema["properties"]["metric"], PLAN["properties"]["metric"])

    def test_unsupported_criterion_stops_before_plan(self):
        from agent_experimenter.objective import plan_design
        from agent_experimenter.open_study import PLAN, DESIGN

        calls = []

        def query(role, prompt, payload, schema):
            calls.append(payload)
            return {"passage_id": "1", "criterion": "unsupported"}

        context = {"brief": {"observation": "Count false alarms among alerts."}}
        with self.assertRaisesRegex(ValueError, "outside the supported measures"):
            plan_design(query, "methodologist", context, PLAN, DESIGN)
        self.assertEqual(len(calls), 1)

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

    def test_api_receives_cyrillic_in_message_text(self):
        import io
        import json
        from types import SimpleNamespace
        from unittest.mock import patch
        from agent_experimenter.research import STRING
        from agent_experimenter.revised import ask

        payload = {"observation": "Доля годных изделий"}
        reply = {"choices": [{"message": {"content": '"ok"'}}]}

        def mock_urlopen(request, timeout):
            request_body = json.loads(request.data)
            message = request_body["messages"][1]["content"]
            self.assertIn("Доля годных изделий", message)
            self.assertEqual(json.loads(message), payload)
            return io.BytesIO(json.dumps(reply).encode())

        args = SimpleNamespace(model="test", base_url="http://localhost/v1")
        with patch("agent_experimenter.revised.urllib.request.urlopen", side_effect=mock_urlopen):
            value, issues = ask(args, {"seed": 1, "calls": []}, "methodologist", "test", payload, STRING)
        self.assertEqual((value, issues), ("ok", []))
