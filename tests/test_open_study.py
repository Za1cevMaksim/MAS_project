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
            if "passage_id" in schema["properties"]:
                return {"passage_id":"1"}, []
            if "denominator" in schema["properties"]:
                return dict(error_to_reduce="unspecified",
                            denominator="unspecified",error_cost_priority="unknown"),[]
            if role=="reviewer":
                return {"findings":[{"field":"metric","reason":"focus on detection"}]},[]
            if "sensitivity_rationale" in schema["properties"]:
                self.assertNotIn("recall",schema["properties"]["sensitivity_metric"]["enum"])
                return dict(sensitivity_metric="accuracy",sensitivity_rationale="class frequency weighting"),[]
            if role=="engineer":
                raise ValueError("stop after admission")
            return (initial | {"metric":"recall"} if "review" in payload else initial),[]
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
                    if "passage_id" in schema["properties"]:
                        return {"passage_id":"1"}, []
                    if "denominator" in schema["properties"]:
                        event, denominator = (("any_wrong_decision","all_observations") if metric=="accuracy"
                                              else ("missed_positive","actual_positives"))
                        return dict(error_to_reduce=event,
                                    denominator=denominator,error_cost_priority="user priority"),[]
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
                    log=payload["log"]
                    reject=log["p"]<.05
                    return dict(decision="reject" if reject else "insufficient",
                                direction=("higher" if log["effect"]>0 else "lower") if reject else "unclear",
                                measurement_unit="fraction",interpretation="paired fraction",limitation="small sites",
                                next_experiment="collect more labels",evidence_group=next(iter(log["unit_scores"])),
                                ci_position="includes_zero" if log["ci95"][0]<=0<=log["ci95"][1] else "excludes_zero"),[]
                with patch("agent_experimenter.open_study.ask",side_effect=fake):
                    out=Path(tmp)/metric
                    trace=run(args,ROOT/"defects.csv",ROOT/"defects.json","mas",out)
                self.assertTrue(trace["success"],trace.get("error"))
                self.assertEqual(calls[-1],("analyst",{"log"}))
                plan=json.loads((out/"plan.json").read_text())
                self.assertEqual(plan["alternative"],"two_sided")
                self.assertIn("!= 0",plan["h1"])
