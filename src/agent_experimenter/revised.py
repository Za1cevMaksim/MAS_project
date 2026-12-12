"""Protocol 6. Keep v5 sources and reference matrices immutable."""
import argparse
import hashlib
import json
import math
import os
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from .revised_report import report as series_report
from .review_tool import example_check
from . import analysis_contract
from . import frozen
from .research import obj, choice, STRING, CODE
from .revised_cases import CASES, DEV, design, evaluate, interface

FIELDS = dict(frozen.PLAN5["properties"])
for key, extra in dict(observation_unit=["record"], independent_unit=["site"], measurement_unit=["hours"],
                       aggregation=["rows_then_sites"], comparator=["existing_prediction"],
                       evaluation=["heldout_records"]).items():
    FIELDS[key] = choice(*FIELDS[key]["enum"], *extra)
FIELDS["example_score"] = {"type":"number"}
PLAN = obj(**FIELDS)
FINDING = obj(field=choice(*FIELDS), evidence=STRING, correction=STRING)
REVIEW = obj(findings={"type":"array","items":FINDING})
AUTHOR = ("Design a paired evaluation with two-sided H0/H1. Identify the existing baseline, metric, "
          "weighting within and across units, and evaluation population. Compute the worked example. "
          "Check that the named metric, aggregation and example agree.")
AUDIT = ("Audit the entire plan against the brief. Independently recompute the example. Check hypotheses, "
         "metric name, weighting order, comparator and units together. Return every contradiction with "
         "field, evidence from the brief, and actionable correction. Use an empty list if all agree.")


def defects(value, schema, path="$"):
    kind = schema["type"]
    if kind == "object" and isinstance(value, dict):
        errors = []
        for key, spec in schema["properties"].items():
            if key in value:
                errors.extend(defects(value[key], spec, f"{path}.{key}"))
            else:
                errors.append(f"{path}.{key}: missing required field")
        errors.extend(f"{path}.{key}: unexpected field" for key in value.keys()-schema["properties"].keys())
        return errors
    if kind == "array" and isinstance(value, list):
        return [e for i, item in enumerate(value) for e in defects(item,schema["items"],f"{path}[{i}]")]
    if kind == "number" and type(value) in (float,int) and math.isfinite(value):
        return []
    if kind == "string" and isinstance(value,str) and value.strip() and value in schema.get("enum",[value]):
        return []
    return [f"{path}: expected {schema}, received {repr(value)[:160]}"]


def ask(args, row, role, prompt, payload, schema):
    event = dict(role=role, instruction=prompt, input=payload)
    row["calls"].append(event)
    start = time.monotonic()
    body = dict(model=args.model, seed=row["seed"], temperature=0.1, max_tokens=2500,
                reasoning_effort="none", messages=[dict(role="system",content=prompt),
                dict(role="user",content=json.dumps(payload,ensure_ascii=False))], response_format=dict(type="json_schema",
                json_schema=dict(name=role,strict=True,schema=schema)))
    headers = {"Content-Type":"application/json"}
    if key := os.getenv("AGENT_EXPERIMENTER_API_KEY"):
        headers["Authorization"] = "Bearer " + key
    try:
        req = urllib.request.Request(args.base_url.rstrip("/")+"/chat/completions",
                                     data=json.dumps(body).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=240) as resp:
            reply = json.load(resp)
        event["usage"] = reply.get("usage",{})
        raw = reply["choices"][0]["message"]["content"]
        event["output_text"] = raw
        try:
            value = json.loads(raw)
        except (TypeError, ValueError):
            value = raw
        event["contract_errors"] = defects(value,schema)
        return value, event["contract_errors"]
    except urllib.error.HTTPError as exc:
        resource = exc.read(2000).decode(errors="replace")
        event["http_error"] = dict(status=exc.code, body=resource)
        raise
    finally:
        event["seconds"] = time.monotonic()-start


def score(plan, case):
    _, expected, example = design(case)
    values = plan if isinstance(plan,dict) else {}
    fields = {k:values.get(k)==v for k,v in expected.items()}
    n = values.get("example_score")
    fields["example_score"] = type(n) in (float,int) and math.isclose(n,example,abs_tol=1e-8)
    fields["distinct_hypotheses"] = all(isinstance(values.get(k),str) and values[k].strip() for k in ("h0","h1")) and values["h0"].strip()!=values["h1"].strip()
    return fields


def planning(args, row, brief):
    case, variant = row["case"], row["variant"]
    role = "researcher" if variant=="single" else "methodologist"
    plan, errors = ask(args,row,role,AUTHOR,{"brief":brief},PLAN)
    row["initial_plan"] = plan
    row["initial_fields"] = score(plan,case)
    row["initial_valid"] = not errors
    if errors:
        plan, errors = ask(args,row,role,AUTHOR+" Repair the contract errors.",dict(brief=brief,
                           previous=plan,contract_errors=errors),PLAN)
    if not errors and variant in ("single","mas_review"):
        reviewer = "reviewer" if variant=="mas_review" else role
        prefix = "Independently review another researcher's plan. " if variant=="mas_review" else "Self-check your plan. "
        audit_input = dict(brief=brief,plan=plan)
        conflicts = []
        if getattr(args,"review_tool",False):
            evidence = example_check(case,plan)
            audit_input["public_check"] = evidence
            conflicts = evidence["internal_conflicts"]
        review, problems = ask(args,row,reviewer,prefix+AUDIT,audit_input,REVIEW)
        if problems:
            raise ValueError("invalid review: "+"; ".join(problems))
        row["review"] = review
        if review["findings"] or conflicts:
            revision = dict(brief=brief,previous=plan,review=review)
            if "public_check" in audit_input:
                revision["public_check"] = audit_input["public_check"]
            plan, errors = ask(args,row,role,AUTHOR+" Revise the full plan using all findings.",
                               revision,PLAN)
    row["final_fields"] = score(plan,case)
    row["final_valid"] = not errors
    row["plan"] = plan
    row["checks"]["plan"] = not errors and all(row["final_fields"].values())
    return plan


def downstream(args, row, plan):
    case = row["case"]
    solo = row["variant"]=="single"
    brief, _, _ = design(case)
    payload = dict(brief=brief,plan=plan,interface=interface(case))
    for attempt in range(2):
        code, errors = ask(args,row,"researcher" if solo else "engineer",
                           "Write standalone Python reading JSON from stdin and printing one JSON object. "
                           "Imports allowed: json, sys, math, statistics. Follow the interface exactly.",payload,CODE)
        try:
            if errors:
                raise ValueError(str(errors))
            log = evaluate(code["code"],case,row["seed"],row)
            break
        except ValueError as exc:
            if attempt:
                raise
            payload = payload | dict(previous=code,error=str(exc))
    row["checks"]["code"] = True
    log.update(measurement_unit=plan["measurement_unit"], independent_unit=plan["independent_unit"],
               metric=plan["metric"], better=plan["better"],contrast="candidate minus baseline",alpha=.05)
    row["log"] = log
    log["statistical_facts"] = analysis_contract.evidence(log)
    report_fields = frozen.REPORT5["properties"] | {
        "measurement_unit": choice(log["measurement_unit"]),
        "ci_position": choice("includes_zero", "excludes_zero"),
    }
    report_schema = obj(**report_fields)
    prompt = ("Interpret this log. Report reject iff test_rejects_h0 is true, otherwise insufficient. "
              "If insufficient, direction must be unclear. Check CI inclusion using interval_contains_zero. "
              "The paired test and bootstrap interval are different procedures. Copy the unit literally with "
              "the effect. Explain discrepancies, limitations and a next experiment using only the log.")
    payload = {"log":log}
    for attempt in range(2):
        report, problems = ask(args,row,"researcher" if solo else "analyst",prompt,payload,report_schema)
        if not problems:
            problems = analysis_contract.errors(report,log)
        row["report"] = report
        row["checks"]["interpretation"] = not problems
        if not problems:
            break
        row.setdefault("analysis_errors",[]).append(problems)
        payload = {"log":log,"previous_report":report,"verification_errors":problems}



def episode(args, case, variant, seed):
    row = dict(case=case,variant=variant,seed=seed,calls=[],executions=[],checks={},success=False)
    start = time.monotonic()
    try:
        brief, expected, example = design(case)
        if variant=="baseline":
            row["log"] = evaluate(None,case,seed,row)
            row["success"] = True
        else:
            if variant=="conditional":
                plan = expected | dict(example_score=example,h0="Mean paired difference equals zero",
                                       h1="Mean paired difference differs from zero")
                row["supplied_plan"] = plan
            else:
                plan = planning(args,row,brief)
                if not row["checks"]["plan"]:
                    return row
            downstream(args,row,plan)
            row["success"] = all(row["checks"].values())
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        row["seconds"] = time.monotonic()-start
        row["tokens"] = sum(c.get("usage",{}).get("total_tokens",0) for c in row["calls"])
    return row


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model",default=os.getenv("AGENT_EXPERIMENTER_MODEL","qwen/qwen3.8-27b"))
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--review-tool",action=argparse.BooleanOptionalAction,default=True)
    p.add_argument("--suite",choices=["pilot","dev","final"],default="pilot")
    p.add_argument("--case",choices=CASES,help="one case from the selected suite")
    p.add_argument("--variant",choices=["all",*frozen.VARIANTS,"conditional"],default="all")
    p.add_argument("--repeats",type=int,default=1)
    args = p.parse_args()
    if args.repeats<1:
        p.error("positive repeats required")
    if args.variant!="baseline":
        headers = {}
        if key := os.getenv("AGENT_EXPERIMENTER_API_KEY"):
            headers["Authorization"] = "Bearer "+key
        req = urllib.request.Request(args.base_url.rstrip("/")+"/models", headers=headers)
        try:
            with urllib.request.urlopen(req,timeout=10) as resp:
                available = [item["id"] for item in json.load(resp)["data"]]
        except (OSError, ValueError, KeyError) as exc:
            p.exit(2,f"Could not list models at {args.base_url}: {exc}\n")
        if args.model not in available:
            p.exit(2,f"Model {args.model} unavailable. Available IDs: {available}\n")
    cases = {"pilot":DEV[:2],"dev":DEV,"final":CASES}[args.suite]
    if args.case:
        if args.case not in cases:
            p.error("case must belong to the selected suite")
        cases = (args.case,)
    variants = frozen.VARIANTS if args.variant=="all" else [args.variant]
    out = Path(tempfile.mkdtemp(dir=frozen.ROOT/"results",prefix="revised6_"))
    source = Path(__file__).parent
    files = [source/(name+".py") for name in ("revised","revised_cases","review_tool","analysis_contract","research","frozen","sandbox","studies")]
    manifest = dict(protocol=6,review_tool=args.review_tool,model=args.model,suite=args.suite,cases=cases,variants=variants,
                    repeats=args.repeats,seed_start=9517,max_tokens=2500,temperature=.1,reasoning_effort="none",
                    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [*files,frozen.DATA]})
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
    print(out,flush=True)
    with (out/"runs.jsonl").open("x") as stream:
        for i in range(args.repeats):
            for case in cases:
                for variant in variants:
                    row = episode(args,case,variant,9517+i)
                    stream.write(json.dumps(row,ensure_ascii=False)+"\n")
                    stream.flush()
                    print(case,variant,row["success"],row["checks"],row.get("error",""),flush=True)

    (out/"report.md").write_text(series_report([out])+"\n")


if __name__=="__main__":
    main()
