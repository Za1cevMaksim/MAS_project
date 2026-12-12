"""Research on user-provided paired predictions without benchmark identifiers or gold plans."""
import argparse
import ast
import hashlib
import inspect
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import frozen, studies
from .open_data import METRICS, ROLES, eligible_groups, prepare, read_table, scores, verify
from .objective import criterion_contract, numbered_passages, objective_from_selection, plan_design, schema_for_objective
from .open_report import render
from .research import CODE, STRING, choice, obj
from .revised import ask
from .sandbox import run_code
from .study_analysis import interpret

PLAN = obj(question=STRING, metric=choice(*METRICS), rationale=STRING, ambiguity=STRING,
           sensitivity_metric=choice(*METRICS), limitation=STRING)
STUDY_VARIANTS = ("baseline", "workflow", "single", "mas", "mas_review")
ABLATIONS = ("mas_review_no_handoff",)
NUMERIC_PLAN = obj(question=STRING, metric=choice("mae"), group_weight=choice("equal", "by_rows"),
                   rationale=STRING, ambiguity=STRING, limitation=STRING)
NUMERIC_DESIGN = (
    "Formulate the comparison of paired numeric predictions as candidate minus baseline using MAE. "
    "group_weight=equal gives each group equal weight. group_weight=by_rows gives each complete row equal "
    "weight across groups. Inference is paired at group level in both designs. Write one short sentence per text field."
)
DESIGN = ("Formulate the research question. Choose a primary and a distinct sensitivity metric from the "
          "observation, explain why, competing interpretations and assumptions. Class 1 is the positive outcome defined in the data dictionary. "
          "Supported design: candidate minus baseline, equally weighted paired groups, two-sided test. "
          "Use only the brief and profile. Write one short sentence per text field. Limitations must be specific to these data.")
INTERFACE = ("Define a Python function summarize(rows, metric) which returns the group dictionary directly: "
             "{group:[baseline_score,candidate_score]}. Rows are complete records [group,y,baseline,candidate] "
             "with arbitrary string group IDs and binary integers. Compute the metric specified in the plan "
             "within each group; omit groups with an undefined denominator. The runner handles all stdin, "
             "JSON and printing. Return only function definitions. Use builtins only. Group records with "
             "a plain dictionary, for example groups.setdefault(group, []).append((y, baseline, candidate)). "
             "Implement the locked metric and return the requested dictionary. Do not call the function yourself.")
NUMERIC_INTERFACE = INTERFACE.replace(
    "binary integers", "finite numbers"
).replace(
    "Compute the metric specified in the plan within each group; omit groups with an undefined denominator.",
    "For each model within a group, average abs(prediction - y) over complete rows. "
    "Return these two group MAEs. The runner applies group weights after calling summarize.",
)
BASE_CODE = """import sys,json
data=json.load(sys.stdin)
groups={}
for g,y,b,c in data['rows']:
    groups.setdefault(g,[]).append((y,b,c))
units={}
for g,rows in groups.items():
    result=[]
    for j in (1,2):
        ok=[int(r[j]==r[0]) for r in rows]
        pos=[v for v,r in zip(ok,rows) if r[0]==1]
        neg=[v for v,r in zip(ok,rows) if r[0]==0]
        metric=data['metric']
        if metric=='accuracy':
            result.append(sum(ok)/len(ok))
        elif metric=='false_positive_rate':
            if neg:
                result.append(1-sum(neg)/len(neg))
        elif pos and (metric=='recall' or neg):
            recall=sum(pos)/len(pos)
            result.append(recall if metric=='recall' else (recall+sum(neg)/len(neg))/2)
    if len(result)==2:
        units[g]=result
print(json.dumps({'units': units}))
"""


def dump(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")


def formalize(plan, roles, measurement_unit=None):
    weight = plan.get("group_weight", "equal")
    metric = plan["metric"]
    aggregation = ("mean weighted by complete pair count" if weight == "by_rows"
                   else "mean with equal group weights")
    delta = (f"{aggregation} across eligible {roles['group']} groups of "
             f"{metric}({roles['candidate']}) minus {metric}({roles['baseline']})")
    scope = (dict(task_type="numeric", measurement_unit=measurement_unit) if measurement_unit is not None
             else dict(positive_label=1))
    return plan | scope | dict(estimand=delta, h0=f"{delta} = 0", h1=f"{delta} != 0",
                               alternative="two_sided", alpha=.05, group_weight=weight,
                               missing="complete paired observations", columns=roles)


def worker_program(source):
    """Bind I/O in trusted code; the generated function owns the metric implementation."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ValueError(f"invalid function syntax: {exc.msg}") from exc
    if any(not isinstance(node,(ast.FunctionDef,ast.Import,ast.ImportFrom)) for node in tree.body):
        raise ValueError("define summarize(rows, metric); stdin and stdout belong to the runner")
    functions = [node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="summarize"]
    if len(functions)!=1 or [a.arg for a in functions[0].args.args]!=["rows","metric"]:
        raise ValueError("expected exactly one function summarize(rows, metric)")
    return (source+"\n\nimport json, sys\npayload = json.load(sys.stdin)\n"
            "units = summarize(payload['rows'], payload['metric'])\nprint(json.dumps({'units':units}))\n")


def bundle(out, code):
    package = out/"runtime"
    package.mkdir()
    (package/"__init__.py").touch()
    for name in ("open_data","sandbox","contracts"):
        shutil.copyfile(Path(__file__).with_name(name+".py"),package/(name+".py"))
    (package/"inference.py").write_text("import itertools, random, statistics as st\n\n"+
            inspect.getsource(studies.inference)+"\n"+inspect.getsource(frozen.test_units))
    shutil.copyfile(Path(__file__).with_name("study_replay.py"),out/"experiment.py")
    if code is not None:
        (out/"worker.py").write_text(code)


def run(args, data, brief_path, variant, out):
    out.mkdir()
    trace = dict(variant=variant,seed=args.seed,model=args.model if variant!="baseline" else None,calls=[],
                 checks={},success=False,status="failed")
    start = time.monotonic()
    def query(role,prompt,payload,schema):
        speaker = "researcher" if variant=="single" else role
        value, problems = ask(args,trace,speaker,prompt,payload,schema)
        if problems:
            repair = payload | dict(previous=value,contract_errors=problems)
            value, problems = ask(args,trace,speaker,prompt+" Correct the reported response format errors.",repair,schema)
        if problems:
            raise ValueError(str(problems))
        return value
    try:
        trace["data_sha256"] = hashlib.sha256(data.read_bytes()).hexdigest()
        trace["brief_sha256"] = hashlib.sha256(brief_path.read_bytes()).hexdigest()
        manifest = dict(worker_contract=3,temperature=.1,max_tokens_per_call=2500,seed=args.seed,
                        model=trace["model"],variant=variant,analysis_contract=2,source_sha256={})
        for name in ("open_study","open_data","objective","open_report","revised","study_replay","sandbox",
                     "analysis_contract","study_analysis","studies","frozen","contracts"):
            file = Path(__file__).with_name(name+".py")
            manifest["source_sha256"][file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        dump(out/"manifest.json",manifest)
        brief = json.loads(brief_path.read_text())
        dump(out/"brief.json",brief)
        if not isinstance(brief.get("observation"),str) or not brief["observation"].strip():
            raise ValueError("brief requires an observation")
        task_type = brief.get("task_type", "binary")
        if task_type not in ("binary", "numeric"):
            raise ValueError("task_type must be binary or numeric")
        numeric = task_type == "numeric"
        unit = brief.get("measurement_unit") if numeric else None
        if numeric and (not isinstance(unit, str) or not unit.strip()):
            raise ValueError("numeric brief requires a measurement_unit")
        schema, design = (NUMERIC_PLAN, NUMERIC_DESIGN) if numeric else (PLAN, DESIGN)
        interface = NUMERIC_INTERFACE if numeric else INTERFACE
        table = read_table(data)
        roles = brief.get("columns")
        if roles is None:
            initial_profile, _, _ = prepare(table, {}, task_type)
            if variant=="baseline":
                aliases = {"group":["group","factory","plant","facility_id"],"truth":["truth","label","verified_fault"],
                           "baseline":["baseline","incumbent","current_flag"],"candidate":["candidate","challenger","trial_flag"]}
                roles = {k:next((x for x in choices if x in table[0]),None) for k,choices in aliases.items()}
            else:
                absent = "__absent__"
                while absent in table[0]:
                    absent += "_"
                names = choice(*table[0],absent)
                roles = query("methodologist",
                              "Map actual columns to their semantic roles using the data dictionary. "
                              "Use the absent sentinel when a role is unavailable. Never substitute predictions for truth.",
                              dict(brief=brief,profile=initial_profile,absent=absent),obj(**{k:names for k in ROLES}))
        if not isinstance(roles,dict):
            raise ValueError("columns must map semantic roles to CSV column names")
        trace["columns"] = roles
        profile, rows, reason = prepare(table, roles, task_type)
        dump(out/"profile.json",profile)
        if reason:
            trace.update(status="insufficient_data",reason=reason)
            (out/"report.md").write_text("# Недостаточно данных\n\n"+reason+"\n")
            return trace
        context = dict(brief=brief,profile=profile)
        if variant == "baseline" and numeric:
            plan = dict(question=brief["observation"], metric="mae", group_weight="equal",
                        rationale="Fixed route-level MAE reference workflow.",
                        ambiguity="Each group receives equal weight.",
                        limitation="Results depend on the groups observed in the table.")
        elif variant=="baseline":
            plan = dict(question=brief["observation"],metric="balanced_accuracy",sensitivity_metric="accuracy",
                        rationale="Fixed equal-class reference workflow.",ambiguity="Equal weight for both classes assumed.",
                        limitation="Equal group weights regardless of group size.")
        else:
            role = "methodologist"
            plan, objective, context, plan_schema = plan_design(query, role, context, schema, design, roles)
            trace["initial_objective"] = objective
            trace["initial_plan"] = plan
            if variant in ("single", "mas_review", *ABLATIONS):
                passages = numbered_passages(brief["observation"])
                self_check = ("Check your current plan against the researcher's original criterion."
                              if variant == "single" else
                              "Independently review the methodologist's plan against the researcher's original criterion.")
                criterion_prompt, criterion_fields = criterion_contract(brief)
                findings = {"type": "array", "items": obj(field=choice(*schema["properties"]), reason=STRING)}
                review = query(
                    "reviewer", self_check + " " + criterion_prompt + " List any material remaining plan problems.",
                    dict(passages=passages, ontology=brief.get("ontology", {}), profile=profile, plan=plan),
                    obj(**criterion_fields, findings=findings),
                )
                trace["review"] = review
                objective, reviewed_metric = objective_from_selection(brief, review)
                changed = objective != context["research_objective"]
                context = context | {"research_objective": objective}
                if changed or review["findings"] or plan["metric"] == plan.get("sensitivity_metric"):
                    plan_schema = schema_for_objective(schema, reviewed_metric, objective.get("group_weight"))
                    instruction = "Use the reviewed criterion to revise the plan."
                    if objective["criterion"] == "unspecified":
                        instruction += " State the assumption under which you choose the primary metric."
                    plan = query(role, design+" "+instruction, context | dict(previous=plan, review=review), plan_schema)
            trace["research_objective"] = objective
        if plan["metric"] == plan.get("sensitivity_metric"):
            remaining = [metric for metric in METRICS if metric!=plan["metric"]]
            correction = query("methodologist","Keep the primary metric. Select a different sensitivity measure "
                               "and explain which assumption it tests.",
                               context|dict(previous=plan,contract_errors=["duplicate primary and sensitivity metric"]),
                               obj(sensitivity_metric=choice(*remaining),sensitivity_rationale=STRING))
            plan = plan | correction
        if variant != "baseline":
            plan["research_objective"] = objective
        plan = formalize(plan, roles, unit)
        dump(out/"plan.json",plan)
        eligible = eligible_groups(profile,plan["metric"])
        if len(eligible)<2:
            trace.update(status="insufficient_data",reason="Fewer than two groups have defined primary scores")
            (out/"report.md").write_text(trace["reason"]+"\n")
            return trace
        trace["checks"]["plan_feasible"] = True
        trusted = variant == "workflow" or (variant == "baseline" and numeric)
        trace["mechanisms"] = {
            "plan_review": variant in ("single", "mas_review", *ABLATIONS),
            "methodologist_to_engineer": (
                "none" if trusted or variant == "baseline" else
                "metric_only" if variant in ABLATIONS else "plan_and_brief"
            ),
        }
        code = None
        if not trusted:
            example = ([["example_group", 12.5, 13.0, 10.0]] if numeric else
                       [["example_group", 1, 0, 1], ["example_group", 0, 0, 0]])
            payload = dict(plan=plan, brief=brief, interface=interface,
                           function_arguments_example={"rows": example, "metric": plan["metric"]})
            if variant in ABLATIONS:
                # The engineer still has the executable interface and the selected metric.
                del payload["plan"]
                del payload["brief"]
            expected = scores(rows, plan["metric"])
            for attempt in range(2):
                source = BASE_CODE if variant == "baseline" else query("engineer", interface, payload, CODE)["code"]
                try:
                    code = source if variant == "baseline" else worker_program(source)
                    execution = run_code(code, dict(rows=rows, metric=plan["metric"]), required_fields={"units"})
                    trace.setdefault("executions", []).append(dict(seconds=execution.duration_s,
                                                                  rss=execution.runner_peak_memory_bytes))
                    if not execution.ok:
                        raise ValueError(str(execution.validation_error)+" "+str(execution.stderr)[-400:])
                    verify(execution.parsed["units"], expected)
                    break
                except ValueError as exc:
                    if attempt or variant == "baseline":
                        raise
                    payload = payload | dict(previous_code=source, error=str(exc))
        trace["execution"] = "trusted" if trusted else "worker"
        bundle(out, code)
        dump(out/"settings.json", dict(seed=args.seed, execution=trace["execution"]))
        from .study_replay import compute
        log = compute(data,plan,code,args.seed)
        trace["checks"]["code"] = True
        replay = subprocess.run([sys.executable,str((out/"experiment.py").resolve()),str(data.resolve())],
                                cwd=out,capture_output=True,text=True,timeout=25)
        if replay.returncode or json.loads(replay.stdout)!=log:
            raise ValueError("exported experiment does not reproduce the numerical log")
        trace["checks"]["replay"] = True
        dump(out/"log.json",log)
        report = interpret(log, None if variant in ("baseline", "workflow") else query)
        dump(out/"analysis.json",report)
        (out/"report.md").write_text(render(plan,log,report))
        trace["checks"]["interpretation"] = True
        trace.update(status="completed",success=True)
    except Exception as exc:
        trace["error"] = f"{type(exc).__name__}: {exc}"
        (out/"report.md").write_text("# Исследование прервано\n\n"+trace["error"]+"\n")
    finally:
        trace["seconds"] = time.monotonic()-start
        trace["tokens"] = sum(c.get("usage",{}).get("total_tokens",0) for c in trace["calls"])
        dump(out/"trace.json",trace)
    return trace


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",required=True,type=Path)
    p.add_argument("--brief",required=True,type=Path)
    p.add_argument("--variant",choices=[*STUDY_VARIANTS, *ABLATIONS, "all"],default="mas_review")
    p.add_argument("--model",default=os.getenv("AGENT_EXPERIMENTER_MODEL","qwen/qwen3.8-27b"))
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--seed",type=int,default=9517)
    args=p.parse_args()
    if not args.data.is_file() or not args.brief.is_file():
        p.error("provide readable --data and --brief files")
    out=Path(tempfile.mkdtemp(dir=frozen.ROOT/"results",prefix="study7_"))
    print(out,flush=True)
    failed=False
    for v in STUDY_VARIANTS if args.variant=="all" else [args.variant]:
        result=run(args,args.data,args.brief,v,out/v)
        print(v,result["status"],result.get("error",""),flush=True)
        failed |= result["status"]=="failed"
    return int(failed)


if __name__=="__main__":
    sys.exit(main())
