"""Evaluate objective extraction and primary metric choice on fixed wording sets."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

from .frozen import ROOT
from .objective import CRITERIA, MEASURES, plan_design, read_objective
from .open_data import prepare, read_table
from .open_study import DESIGN, PLAN, dump
from .revised import ask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=os.getenv("AGENT_EXPERIMENTER_MODEL", "qwen/qwen3.8-27b"))
    parser.add_argument("--base-url", default=os.getenv("AGENT_EXPERIMENTER_BASE_URL", "http://127.0.0.1:1234/v1"))
    parser.add_argument("--seed", type=int, default=9517)
    parser.add_argument("--objective-only", action="store_true", help="evaluate selection before the planning call")
    parser.add_argument("--legacy", action="store_true", help="original one-call planner for a matched control")
    parser.add_argument("--suite", choices=("original", "transfer", "holdout", "challenge", "all"), default="all")
    args = parser.parse_args()
    if args.legacy and args.objective_only:
        parser.error("--legacy has no separate objective stage")
    fixtures = ROOT/"benchmark/open_pilot"
    brief = json.loads((fixtures/"defects.json").read_text())
    table = fixtures/"defects.csv"
    profile, _, _ = prepare(read_table(table), brief["columns"])
    folder = Path(tempfile.mkdtemp(dir=ROOT/"results", prefix="intent_probe_"))
    print(folder, flush=True)
    source_sha256 = {name: hashlib.sha256(Path(__file__).with_name(name+".py").read_bytes()).hexdigest()
                     for name in ("intent_probe", "objective", "open_study", "revised")}
    summary = []
    for suite, name in (("original","intent_cases"), ("transfer","intent_transfer"), ("holdout","intent_holdout"),
                        ("challenge","intent_challenge")):
        if args.suite not in (suite, "all"):
            continue
        for case in json.loads((fixtures/(name+".json")).read_text()):
            trace = dict(model=args.model, seed=args.seed, calls=[])
            context = dict(brief=brief | {"observation":case["observation"]}, profile=profile)
            def query(role, prompt, payload, schema):
                answer, issues = ask(args, trace, role, prompt, payload, schema)
                if issues:
                    answer, issues = ask(args,trace,role,prompt+" Correct the format errors.",
                                         payload | dict(previous=answer,contract_errors=issues),schema)
                if issues:
                    raise ValueError(str(issues))
                return answer
            selected = None
            try:
                if args.legacy:
                    plan = query("methodologist", DESIGN, context, PLAN)
                elif args.objective_only:
                    objective, selected = read_objective(query, "methodologist", context["brief"])
                    trace["research_objective"] = objective
                    plan = None
                else:
                    plan, objective, _, _ = plan_design(query, "methodologist", context, PLAN, DESIGN)
                    trace["research_objective"] = objective
                if plan is not None:
                    trace["plan"] = plan
                    selected = plan["metric"]
            except Exception as exc:
                trace["error"] = str(exc)
            objective = trace.get("research_objective", {})
            selection = None
            for call in trace["calls"]:
                if not call.get("contract_errors") and call.get("output_text"):
                    answer = json.loads(call["output_text"])
                    if isinstance(answer, dict) and "criterion" in answer:
                        selection = answer
                        break
            passage = selection["passage_id"] if selection else None
            criterion = selection["criterion"] if selection else None
            population = ("unsupported" if criterion == "unsupported" else
                          CRITERIA.get(criterion, (None, "unspecified", None))[1] if criterion else None)
            expected_population = next((pair[1] for pair, metric in MEASURES.items()
                                        if metric == case["expected"]), case["expected"])
            matched = selected == case["expected"]
            if case["expected"] == "unspecified":
                matched = population == "unspecified" and (args.objective_only or selected is not None)
            elif case["expected"] == "unsupported":
                matched = criterion == "unsupported" and selected is None
            item = dict(suite=suite, case=case["id"], expected=case["expected"], selected=selected,
                        matched=matched, passage_id=passage, passage_matched=passage in case["passages"],
                        criterion=criterion, denominator=population, denominator_matched=population==expected_population,
                        call_count=len(trace["calls"]),
                        seconds=sum(c["seconds"] for c in trace["calls"]),
                        tokens=sum(c.get("usage",{}).get("total_tokens",0) for c in trace["calls"]))
            dump(folder/(case["id"]+".json"), trace | item)
            summary.append(item)
            print(case["id"], selected, item["matched"], flush=True)
    dump(folder/"summary.json",dict(model=args.model,seed=args.seed,legacy=args.legacy,objective_only=args.objective_only,
         data_sha256=hashlib.sha256(table.read_bytes()).hexdigest(),
         source_sha256=source_sha256,results=summary))


if __name__=="__main__":
    main()
