import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent_experimenter import frozen
from agent_experimenter.open_data import prepare,read_table,scores,verify
from agent_experimenter.open_study import BASE_CODE,run,worker_program

ROOT=frozen.ROOT/"benchmark/open_pilot"
ROLES=dict(group="site",truth="truth",baseline="old",candidate="new")


class StudyTests(unittest.TestCase):
    def test_generated_function_cannot_replace_io_adapter(self):
        with self.assertRaisesRegex(ValueError,"stdin and stdout"):
            worker_program("import sys\nprint(sys.stdin.read())")
        with self.assertRaisesRegex(ValueError,"summarize"):
            worker_program("def summarize(rows):\n    return {}")

    def test_group_eligibility_and_exclusions(self):
        rows=[dict(site=g,truth=y,old=b,new=c) for g,y,b,c in [
              ("A","1","0","1"),("A","0","0","1"),("A","1","1",""),
              ("B","0","1","0"),("C","1","1","1")]]
        profile,pairs,reason=prepare(rows,ROLES)
        self.assertFalse(reason)
        self.assertEqual(profile["excluded_incomplete"],1)
        self.assertEqual(scores(pairs,"recall"),{"A":[0,1],"C":[1,1]})
        self.assertEqual(scores(pairs,"balanced_accuracy"),{"A":[.5,.5]})
        self.assertEqual(scores(pairs,"false_positive_rate"),{"A":[0,1],"B":[1,0]})
        with self.assertRaises(ValueError):
            verify({"A":[True,True]},{"A":[1,1]})

    def test_no_invented_ground_truth(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"result"
            with patch("agent_experimenter.open_study.ask",side_effect=AssertionError("unexpected generation")):
                row=run(SimpleNamespace(seed=9,model="test"),ROOT/"unlabelled.csv",ROOT/"unlabelled.json","mas_review",path)
            self.assertEqual(row["status"],"insufficient_data")
            self.assertIn("truth",row["reason"])
            self.assertFalse((path/"log.json").exists())

    def test_dictionary_only_uses_profile_and_actual_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            brief=json.loads((ROOT/"unlabelled.json").read_text())
            del brief["columns"]
            source=root/"brief.json"
            source.write_text(json.dumps(brief))
            def mapping(args,trace,role,prompt,payload,schema):
                names=schema["properties"]["truth"]["enum"]
                self.assertNotIn("verified_fault",names)
                self.assertEqual(set(payload),{"brief","profile","absent"})
                return dict(group="facility_id",truth=payload["absent"],baseline="current_flag",candidate="trial_flag"),[]
            with patch("agent_experimenter.open_study.ask",side_effect=mapping):
                trace=run(SimpleNamespace(seed=9,model="test"),ROOT/"unlabelled.csv",source,"mas_review",root/"result")
            self.assertEqual(trace["status"],"insufficient_data")

    def test_saved_study_replays_independently_from_csv_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            out=root/"result"
            trace=run(SimpleNamespace(seed=9,model="test"),ROOT/"defects.csv",ROOT/"defects.json","baseline",out)
            self.assertTrue(trace["success"])
            data=root/"data.json"
            data.write_text(json.dumps(read_table(ROOT/"defects.csv")))
            gold=json.loads((out/"log.json").read_text())
            for source in (data,ROOT/"defects.csv"):
                replay=subprocess.check_output([sys.executable,str(out/"experiment.py"),str(source)],
                                               cwd=root,text=True)
                self.assertEqual(json.loads(replay),gold)

    def test_review_introduced_duplicate_can_be_fixed_without_scoring_key(self):
        initial=dict(question="Which model detects events?",metric="accuracy",sensitivity_metric="recall",
                     rationale="all records",ambiguity="alternative weights",limitation="few groups")
        def fake(args,trace,role,prompt,payload,schema):
            if role == "reviewer":
                return dict(passage_id="1", criterion="events_missed_among_real_events",
                            findings=[{"field":"metric","reason":"focus on detection"}]), []
            if "criterion" in schema["properties"]:
                return {"passage_id": "1", "criterion": "unspecified"}, []
            if "sensitivity_rationale" in schema["properties"]:
                self.assertNotIn("recall",schema["properties"]["sensitivity_metric"]["enum"])
                return dict(sensitivity_metric="accuracy",sensitivity_rationale="class frequency weighting"),[]
            if role=="engineer":
                raise ValueError("stop after admission")
            if "review" in payload:
                self.assertEqual(schema["properties"]["metric"]["enum"], ["recall"])
                return initial | {"metric": "recall"}, []
            return initial, []
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"result"
            with patch("agent_experimenter.open_study.ask",side_effect=fake):
                trace=run(SimpleNamespace(seed=9,model="test"),ROOT/"defects.csv",ROOT/"defects.json","mas_review",out)
            self.assertTrue(trace["checks"]["plan_feasible"])
            self.assertEqual(json.loads((out/"plan.json").read_text())["sensitivity_metric"],"accuracy")

    def test_open_gate_accepts_distinct_feasible_designs(self):
        args=SimpleNamespace(seed=9517,model="fake")
        with tempfile.TemporaryDirectory() as tmp:
            for metric in ("accuracy","recall"):
                calls=[]
                def fake(_args,trace,role,prompt,payload,schema):
                    calls.append((role,set(payload)))
                    if "criterion" in schema["properties"]:
                        criterion = ("any_error_among_all_items" if metric == "accuracy"
                                     else "events_missed_among_real_events")
                        return {"passage_id": "1", "criterion": criterion}, []
                    if role=="methodologist":
                        self.assertEqual(schema["properties"]["metric"]["enum"],[metric])
                        return dict(question="Do rates differ?",metric=metric,rationale="research objective",
                                    ambiguity="other weights possible",sensitivity_metric="balanced_accuracy",
                                    limitation="sample size"),[]
                    if role=="engineer":
                        # Adapt the fixed reference implementation to the function-only contract for this mock.
                        body=BASE_CODE[BASE_CODE.index("groups={}"):BASE_CODE.index("print(json.dumps")]
                        source="def summarize(rows, metric):\n    data={'rows':rows,'metric':metric}\n"
                        source+="\n".join("    "+line for line in body.splitlines())+"\n    return units"
                        return {"code":source},[]
                    self.assertEqual(role, "analyst")
                    self.assertIn("unit_scores", payload["log"])
                    return {"recommendation_id": "sample_small_group", "limitation_id": "few_groups"}, []
                with patch("agent_experimenter.open_study.ask",side_effect=fake):
                    out=Path(tmp)/metric
                    trace=run(args,ROOT/"defects.csv",ROOT/"defects.json","mas",out)
                self.assertTrue(trace["success"],trace.get("error"))
                self.assertEqual(calls[-1], ("analyst", {"log", "recommendations", "limitations"}))
                plan=json.loads((out/"plan.json").read_text())
                self.assertEqual(plan["alternative"],"two_sided")
                self.assertIn("!= 0",plan["h1"])

    def test_cross_domain_workflow_uses_same_plan_budget_and_reproduces_aggregation(self):
        from agent_experimenter.study_matrix import evaluate

        fixtures = frozen.ROOT/"benchmark/cross_domain"
        cases = json.loads((fixtures/"rubric.json").read_text())
        selections = {
            "library_reviews": "false_alerts_among_event_free_items",
            "library_misses": "events_missed_among_real_events",
            "transport_routes": "equal_group_weight",
            "transport_trips": "equal_record_weight",
        }
        args = SimpleNamespace(seed=9517, model="test")
        with tempfile.TemporaryDirectory() as tmp:
            for case in cases:
                with self.subTest(case=case["id"]):
                    passes = Path(tmp)/case["id"]
                    passes.mkdir()
                    out = passes/"workflow"

                    def fake(_args, trace, role, prompt, payload, schema):
                        self.assertEqual(role, "methodologist")
                        self.assertNotIn("rubric", payload)
                        if "criterion" in schema["properties"]:
                            return {"passage_id": "1", "criterion": selections[case["id"]]}, []
                        plan = dict(question="Compare paired predictions.", metric=case["metric"],
                                    rationale="Research criterion.", ambiguity="Group weights.",
                                    limitation="Limited groups.")
                        if "group_weight" in case:
                            self.assertEqual(schema["properties"]["group_weight"]["enum"], [case["group_weight"]])
                            plan["group_weight"] = case["group_weight"]
                        else:
                            plan["sensitivity_metric"] = "accuracy"
                        return plan, []

                    with (patch("agent_experimenter.open_study.ask", side_effect=fake) as requests,
                          patch("agent_experimenter.open_study.run_code", side_effect=AssertionError("generated worker"))):
                        trace = run(args, fixtures/case["data"], fixtures/case["brief"], "workflow", out)
                    self.assertTrue(trace["success"], trace.get("error"))
                    self.assertEqual(requests.call_count, 2)
                    self.assertFalse((out/"worker.py").exists())
                    results = evaluate(fixtures, case, out, trace, args.model, args.seed)
                    self.assertTrue(results["first"], results)
                    self.assertAlmostEqual(results["effect"], case["effect"])
                    if "group_weight" in case:
                        log = json.loads((out/"log.json").read_text())
                        self.assertEqual(log["measurement_unit"], "minutes")
                        self.assertNotIn("Положительных", (out/"report.md").read_text())
                        alternate = next(iter(log["sensitivity"].values()))["effect"]
                        self.assertLess(log["effect"] * alternate, 0)

    def test_numeric_review_can_change_weights_before_generated_code_runs(self):
        fixtures = frozen.ROOT/"benchmark/cross_domain"
        args = SimpleNamespace(seed=9517, model="test")
        program = """def summarize(rows, metric):
    groups = {}
    for group, actual, baseline, candidate in rows:
        groups.setdefault(group, []).append((abs(baseline-actual), abs(candidate-actual)))
    return {group: [sum(column)/len(pairs) for column in zip(*pairs)] for group, pairs in groups.items()}
"""
        def fake(_args, trace, role, prompt, payload, schema):
            if role == "reviewer":
                self.assertEqual(payload["plan"]["group_weight"], "equal")
                return dict(passage_id="3", criterion="equal_record_weight", findings=[]), []
            if "criterion" in schema["properties"]:
                return dict(passage_id="1", criterion="equal_group_weight"), []
            if role == "methodologist":
                weight = schema["properties"]["group_weight"]["enum"][0]
                return dict(question="Compare bus ETAs.", metric="mae", group_weight=weight,
                            rationale="Mean absolute error.", ambiguity="Group weights.",
                            limitation="Few routes."), []
            if role == "engineer":
                self.assertEqual(payload["plan"]["group_weight"], "by_rows")
                self.assertIn("finite numbers", payload["interface"])
                return {"code": program}, []
            self.assertEqual(payload["log"]["measurement_unit"], "minutes")
            return dict(recommendation_id="replicate", limitation_id="few_groups"), []

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"run"
            with patch("agent_experimenter.open_study.ask", side_effect=fake):
                trace = run(args, fixtures/"transport.csv", fixtures/"transport_trips.json", "mas_review", out)
            self.assertTrue(trace["success"], trace.get("error"))
            self.assertTrue((out/"worker.py").is_file())
            log = json.loads((out/"log.json").read_text())
            self.assertAlmostEqual(log["effect"], 1.96)
            self.assertEqual(log["group_weight"], "by_rows")

    def test_defense_ablations_remove_one_mechanism(self):
        fixtures = frozen.ROOT / "benchmark/cross_domain"
        args = SimpleNamespace(seed=395, model="test")
        program = """def summarize(rows, metric):
    groups = {}
    for group, actual, baseline, candidate in rows:
        groups.setdefault(group, []).append((abs(baseline-actual), abs(candidate-actual)))
    return {group: [sum(column)/len(pairs) for column in zip(*pairs)] for group, pairs in groups.items()}
"""
        states = {}
        for variant in ("mas_review", "mas", "mas_review_no_handoff"):
            calls = []
            def fake(_args, trace, role, prompt, payload, schema):
                calls.append((role,prompt,payload))
                selection = dict(passage_id="3", criterion="equal_record_weight")
                if role=="reviewer":
                    return selection | {"findings":[]}, []
                if "criterion" in schema["properties"]:
                    return selection, []
                if role=="methodologist":
                    return dict(question="Compare bus ETAs.",metric="mae",group_weight="by_rows",
                                rationale="MAE.",ambiguity="Weights specified.",limitation="Few routes."), []
                if role=="engineer":
                    return {"code": program}, []
                return dict(recommendation_id="replicate", limitation_id="few_groups"), []
            with tempfile.TemporaryDirectory() as tmp:
                with patch("agent_experimenter.open_study.ask", side_effect=fake):
                    outcome = run(args, fixtures/"transport.csv", fixtures/"transport_trips.json", variant, Path(tmp)/"run")
                self.assertTrue(outcome["success"], outcome.get("error"))
                states[variant] = calls
        reviewed = states["mas_review"]
        self.assertEqual(states["mas"], [x for x in reviewed if x[0] != "reviewer"])
        expected = [(role,prompt,{k:v for k,v in payload.items() if k not in ("plan","brief")})
                    if role=="engineer" else (role,prompt,payload) for role,prompt,payload in reviewed]
        self.assertEqual(states["mas_review_no_handoff"], expected)
