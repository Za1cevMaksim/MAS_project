"""Research protocol 4. Run with ./run.sh research --help."""
import argparse
import hashlib
import inspect
import json
import math
import os
import tempfile
import time
import urllib.request
from pathlib import Path

from .sandbox import run_code
from .studies import CASES, METRICS, UNITS, dataset, inference, read_rows, reference


def obj(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


STRING = {"type": "string"}
def choice(*values):
    return {"type": "string", "enum": list(values)}


PLAN = obj(h0=STRING, h1=STRING, metric=choice(*METRICS), unit=choice(*UNITS),
           comparator=choice("baseline"), population=STRING, exclusions=STRING, assumptions=STRING,
           split=choice("holdout"), missing=choice("complete_pairs"),
           duplicate=choice("one_per_event"), alternative=choice("two_sided"))
CODE = obj(code=STRING)
REPORT = obj(decision=choice("reject", "insufficient"), direction=choice("higher", "lower", "unclear"),
             interpretation=STRING, limitation=STRING, next_experiment=STRING)
REVIEW = obj(verdict=choice("accept", "revise"), feedback=STRING)
PROGRAM = ("Write a complete Python program. json.load(sys.stdin) gives {'rows':[objects]}. "
           "Use only json, math, statistics, random, sys. Clean events according to the plan. "
           "Within EACH independent unit compute baseline and candidate scores separately against observed. "
           "mae = mean(abs(prediction - observed)); balanced_accuracy = mean recall over both true classes; "
           "ratio_of_sums = sum(on_time_count)/sum(observed order counts). Output exactly one JSON object: "
           "{'units':{'unit id':[baseline_score,candidate_score],...},'n_used':number of distinct used events}. "
           "n_used counts eligible unique events across units BEFORE aggregation. len(units) is a distinct count. "
           "Output measured scores, not indicator flags. Preserve original unit IDs. No markdown.")
DESIGN = ("Design a paired model evaluation from the brief and column dictionary. Form distinct two-sided H0/H1 "
          "about mean within-unit candidate minus baseline score. Specify population, exclusions, assumptions, "
          "metric, comparator and independent unit. Preserve the population and data cleaning constraints "
          "so another researcher can implement the plan without the brief. H0 is equality and H1 is inequality "
          "regardless of the team's expectation. The structured alternative must agree with those hypotheses.")
ANALYZE = ("Interpret the structured experiment log. The tool computed the exact two-sided paired sign-flip "
           "p and a paired unit bootstrap CI. Use reject iff p < alpha. Only when significant report higher "
           "or lower using sign of candidate minus baseline score, otherwise unclear. Discuss uncertainty, "
           "data exclusions or anomalous units, whether the metric improved, and propose a concrete next experiment.")

BRIEF_KEYS = {"question", "observation", "ontology", "population"}
INPUT_KEYS = {
    "methodologist": BRIEF_KEYS, "single_plan_code": BRIEF_KEYS,
    "engineer": {"plan","columns"}, "reviewer": {"brief","plan","code"},
    "methodologist_revision": {"brief","previous_plan","feedback"},
    "engineer_revision": {"plan","columns","previous_code","feedback"},
    "repair": {"plan","columns","previous_code","error"},
    "analyst": {"log"}, "single_analysis": {"log"},
}


def validate(value, schema):
    if schema["type"] == "object":
        if not isinstance(value, dict) or set(value) != set(schema["required"]):
            raise ValueError("response keys differ from contract")
        for key, field in schema["properties"].items():
            validate(value[key], field)
    elif not isinstance(value, str) or not value.strip() or ("enum" in schema and value not in schema["enum"]):
        raise ValueError("empty or unsupported contract value")


def call(args, record, role, prompt, payload, schema, *, input_keys=None):
    if set(payload) != (INPUT_KEYS[role] if input_keys is None else input_keys):
        raise ValueError(f"unexpected input fields for {role}")
    event = {"role": role, "instruction": prompt, "input": payload}
    record["calls"].append(event)
    start = time.monotonic()
    body = {"model": args.model, "temperature": 0.1, "max_tokens": args.max_tokens, "seed": record["seed"],
            "messages": [{"role":"system","content":prompt},{"role":"user","content":json.dumps(payload, ensure_ascii=False)}],
            "response_format":{"type":"json_schema","json_schema":{"name":role,"strict":True,"schema":schema}}}
    headers = {"Content-Type": "application/json"}
    if key := os.getenv("AGENT_EXPERIMENTER_API_KEY"):
        headers["Authorization"] = "Bearer " + key
    if args.local_reasoning:
        body["reasoning_effort"] = "none"
    try:
        request = urllib.request.Request(args.base_url.rstrip("/") + "/chat/completions",
                                         data=json.dumps(body).encode(), headers=headers)
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.load(response)
        event["usage"] = result.get("usage", {})
        event["output_text"] = result["choices"][0]["message"]["content"]
        answer = json.loads(event["output_text"])
        validate(answer, schema)
        return answer
    finally:
        event["seconds"] = time.monotonic() - start


def check_plan(plan, brief):
    validate(plan, PLAN)
    if plan["unit"] not in brief["ontology"] or plan["h0"].strip() == plan["h1"].strip():
        raise ValueError("plan has unavailable unit or identical hypotheses")
    for key, required in {"split":"holdout","missing":"complete_pairs","duplicate":"one_per_event",
                          "alternative":"two_sided"}.items():
        if plan[key] != required:
            raise ValueError(f"study inclusion or hypothesis contract: {key} requires {required}")


def clean_log(log):
    units = log["units"]
    if not isinstance(units, dict) or not 2 <= len(units) <= 16:
        raise ValueError("expected 2..16 units")
    if type(log["n_used"]) is not int or log["n_used"] < len(units):
        raise ValueError("invalid retained event count")
    for pair in units.values():
        if not isinstance(pair, list) or len(pair) != 2 or not all(
            type(x) in (float, int) and math.isfinite(x) for x in pair
        ):
            raise ValueError("invalid paired metric values")
    return {"units": units, "n_used": log["n_used"]}


def matches(actual, gold):
    return (actual["n_used"] == gold["n_used"] and actual["units"].keys() == gold["units"].keys()
            and all(math.isclose(x, y, abs_tol=1e-8, rel_tol=1e-8)
                    for k, pair in gold["units"].items() for x, y in zip(pair, actual["units"][k])))


def execute(code, rows, record, stage):
    result = run_code(code, {"rows": rows}, required_fields={"units", "n_used"})
    event = {"stage": stage, "seconds": result.duration_s, "rss_bytes": result.runner_peak_memory_bytes,
             "ok": result.ok, "error": result.validation_error, "stderr": str(result.stderr)[-1500:]}
    record["executions"].append(event)
    if not result.ok:
        raise ValueError(str(event["error"]) + " " + event["stderr"])
    try:
        log = clean_log(result.parsed)
        expected_count = len({row["event"] for row in rows if row["split"]=="holdout"
                              and all(row[k] is not None for k in ("baseline","candidate","observed"))})
        if log["n_used"] != expected_count:
            raise ValueError(f"n_used counts eligible unique events before grouping; got {log['n_used']}. "
                             "Count one per distinct complete held-out event. Calculate dynamically.")
        return log
    except ValueError as e:
        event.update(ok=False, error=str(e))
        raise


def run(args, case, repeat, variant):
    if args.data:
        rows = read_rows(args.data)
        brief = json.loads(Path(args.brief).read_text())
        metric, unit = args.gold_metric, args.gold_unit
    else:
        brief, rows, (metric, unit) = dataset(case)
    start = time.monotonic()
    r = {"protocol":"4.1", "case":case, "variant":variant, "seed":args.seed+repeat,
         "dataset_sha256":hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest(),
         "model":"workflow" if variant=="baseline" else args.model, "calls":[], "executions":[],
         "checks":{}, "success":False, "first_success":False}
    def ask(role, prompt, payload, schema):
        return call(args, r, role, prompt, payload, schema)
    try:
        scored = metric is not None
        r["scored"] = scored
        gold = reference(rows, metric, unit) if scored else None
        if variant == "baseline":
            # Privileged hand-written control uses the registered recipe.
            code = ("import statistics as st,json,sys\n" + inspect.getsource(reference)
                    + f"\nprint(json.dumps(reference(json.load(sys.stdin)['rows'],{metric!r},{unit!r})))")
            log = execute(code, rows, r, "primary")
            stats = inference(log, r["seed"])
            reject = stats["p"] < stats["alpha"]
            r["statistics"] = stats
            r["plan"] = {"metric":metric,"unit":unit,"comparator":"baseline",
                         "h0":"Mean paired difference equals zero","h1":"Mean paired difference differs from zero",
                         "population":brief["population"],"exclusions":"holdout, unique complete pairs",
                         "assumptions":"Independent units and exchangeable signs under the null",
                         "split":"holdout","missing":"complete_pairs","duplicate":"one_per_event",
                         "alternative":"two_sided"}
            r["report"] = {"decision":"reject" if reject else "insufficient",
                           "direction":("higher" if stats["effect"] > 0 else "lower") if reject else "unclear",
                           "interpretation":f"Paired change in {metric}: {stats['effect']:.4g}, p={stats['p']:.4g}",
                           "limitation":f"Based on {stats['n_units']} independent units",
                           "next_experiment":"Evaluate on a later holdout with new independent units."}
            r["checks"]["scores"] = matches(log, gold)
            r["first_success"] = r["success"] = r["checks"]["scores"]
            return r
        if variant == "single":
            both = ask("single_plan_code", DESIGN + " " + PROGRAM, brief, obj(plan=PLAN, code=STRING))
            plan, code = both["plan"], both["code"]
        else:
            plan = ask("methodologist", DESIGN, brief, PLAN)
        check_plan(plan, brief)
        handoff = {"plan":plan, "columns":brief["ontology"]}
        if variant != "single":
            code = ask("engineer", PROGRAM, handoff, CODE)["code"]
        if variant == "mas_review":
            review = ask("reviewer", "Independently compare the brief, plan and program. Check metric, unit, "
                         "pairing, denominator, held-out population, missing pairs and event duplication. "
                         "Request revision for a concrete defect.", {"brief":brief,"plan":plan,"code":code}, REVIEW)
            if review["verdict"] == "revise":
                plan = ask("methodologist_revision", DESIGN, {"brief":brief,"previous_plan":plan,
                           "feedback":review["feedback"]}, PLAN)
                check_plan(plan, brief)
                handoff = {"plan":plan, "columns":brief["ontology"]}
                code = ask("engineer_revision", PROGRAM, dict(handoff, previous_code=code,
                           feedback=review["feedback"]), CODE)["code"]
        r["plan"] = plan
        if scored:
            r["checks"]["design"] = (metric, unit) == (plan["metric"], plan["unit"])
        declared = reference(rows, plan["metric"], plan["unit"])
        def checked_execution(stage):
            measured = execute(code, rows, r, stage)
            if not matches(measured, declared):
                diagnostic = ("Scores differ from the declared metric computed separately for baseline and candidate "
                              "within each unit on complete unique holdout events.")
                r["executions"][-1].update(ok=False, error=diagnostic)
                raise ValueError(diagnostic)
            return measured
        try:
            log = checked_execution("primary")
        except ValueError as e:
            code = ask("repair", PROGRAM, dict(handoff, previous_code=code, error=str(e)), CODE)["code"]
            log = checked_execution("repair")
        r["checks"]["scores"] = matches(log, gold) if scored else True
        # Blind metamorphic check: swap candidates, rename units and reorder rows.
        check_unit = unit if scored else plan["unit"]
        check_metric = metric if scored else plan["metric"]
        probe = [dict(row, **{check_unit:"probe_"+str(row[check_unit]), "baseline":row["candidate"],
                             "candidate":row["baseline"]}) for row in reversed(rows)]
        try:
            r["checks"]["probe"] = matches(execute(code, probe, r, "blind_check"), reference(probe, check_metric, check_unit))
        except ValueError:
            r["checks"]["probe"] = False
        stats = inference(log, r["seed"])
        evidence = {"metric":plan["metric"], "unit":plan["unit"], "contrast":"candidate minus baseline",
                    "n_raw":len(rows), **stats}
        r["unit_scores"] = log
        r["statistics"] = evidence
        report = ask("single_analysis" if variant == "single" else "analyst", ANALYZE, {"log":evidence}, REPORT)
        r["report"] = report
        reject = stats["p"] < stats["alpha"]
        direction = ("higher" if stats["effect"] > 0 else "lower") if reject else "unclear"
        r["checks"]["analysis"] = (report["decision"], report["direction"]) == (
            "reject" if reject else "insufficient", direction)
        r["success"] = all(r["checks"].values())
        r["first_success"] = r["success"] and all(c["role"] not in {
            "repair","engineer_revision","methodologist_revision"} for c in r["calls"])
    except Exception as e:
        r["error"] = f"{type(e).__name__}: {e}"
    finally:
        r["seconds"] = time.monotonic() - start
        r["tokens"] = sum(c.get("usage", {}).get("total_tokens", 0) for c in r["calls"])
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--case", choices=[*CASES, "all"], default="S01")
    p.add_argument("--variant", choices=["baseline","single","mas","mas_review","all"], default="all")
    p.add_argument("--repeats",type=int,default=1)
    p.add_argument("--seed",type=int,default=20261119)
    p.add_argument("--model",default=os.getenv("AGENT_EXPERIMENTER_MODEL","google/gemma-4-12b-qat"))
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--max-tokens",type=int,default=3500)
    p.add_argument("--local-reasoning",action=argparse.BooleanOptionalAction,default=True)
    p.add_argument("--data")
    p.add_argument("--brief",help="JSON with question, observation, ontology, population")
    p.add_argument("--gold-metric",choices=METRICS)
    p.add_argument("--gold-unit",choices=UNITS)
    args = p.parse_args()
    if args.repeats < 1 or bool(args.data) != bool(args.brief) or bool(args.gold_metric) != bool(args.gold_unit):
        p.error("positive repeats required; pass data/brief and optional gold-metric/gold-unit in pairs")
    if args.gold_metric and not args.data:
        p.error("custom gold requires custom data")
    variants = ["baseline","single","mas","mas_review"] if args.variant=="all" else [args.variant]
    if args.data and not args.gold_metric and "baseline" in variants:
        if args.variant=="baseline":
            p.error("reference baseline requires a metric and unit")
        variants.remove("baseline")
    root = Path("results")
    root.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="research_v4_",dir=root))
    print(out.resolve(), flush=True)
    config = {k:v for k,v in vars(args).items() if k!="base_url"}
    config["source_sha256"] = {p:hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()
                               for p in ("research.py","studies.py","sandbox.py")}
    (out/"config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2))
    records = []
    with (out/"runs.jsonl").open("x") as f:
        for repeat in range(args.repeats):
            for case in (["custom"] if args.data else CASES if args.case=="all" else [args.case]):
                for variant in variants:
                    record = run(args, case, repeat, variant)
                    f.write(json.dumps(record, ensure_ascii=False)+"\n")
                    f.flush()
                    records.append(record)
                    print(case, variant, record["success"],record["checks"],record.get("error",""),flush=True)
    summary = {}
    for variant in dict.fromkeys(r["variant"] for r in records):
        group = [r for r in records if r["variant"]==variant]
        summary[variant] = {"runs":len(group), **{k:sum(r[k] for r in group) for k in
                            ("first_success","success","tokens","seconds")}}
    (out/"summary.json").write_text(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
