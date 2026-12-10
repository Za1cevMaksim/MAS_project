"""Research on user-provided paired binary predictions. No case identifiers or gold plans."""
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

from . import analysis_contract, frozen, studies
from .open_data import METRICS, ROLES, eligible_groups, prepare, read_table, scores, verify
from .objective import plan_design
from .open_report import render
from .research import CODE, STRING, choice, obj
from .revised import ask
from .sandbox import run_code

PLAN = obj(question=STRING, metric=choice(*METRICS), rationale=STRING, ambiguity=STRING,
           sensitivity_metric=choice(*METRICS), limitation=STRING)
REVIEW = obj(findings={"type":"array","items":obj(field=choice(*PLAN["properties"]),reason=STRING)})
REPORT = obj(**frozen.REPORT5["properties"],ci_position=choice("includes_zero","excludes_zero"),
             evidence_group=STRING)
DESIGN = ("Formulate the research question. Choose a primary and a distinct sensitivity metric from the "
          "observation, explain why, competing interpretations and assumptions. Class 1 is the positive outcome defined in the data dictionary. "
          "Supported design: candidate minus baseline, equally weighted paired groups, two-sided test. "
          "Use only the brief and profile. Limitations must be specific to these data.")
INTERFACE = ("Define a Python function summarize(rows, metric) which returns the group dictionary directly: "
             "{group:[baseline_score,candidate_score]}. Rows are complete records [group,y,baseline,candidate] "
             "with arbitrary string group IDs and binary integers. Compute the metric specified in the plan "
             "within each group; omit groups with an undefined denominator. The runner handles all stdin, "
             "JSON and printing. Return only function definitions and optional imports of math or statistics. "
             "Do not call the function yourself.")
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


def formalize(plan, roles):
    metric = plan["metric"]
    delta = f"mean across eligible {roles['group']} groups of {metric}({roles['candidate']}) minus {metric}({roles['baseline']})"
    return plan | dict(estimand=delta,h0=f"{delta} = 0",h1=f"{delta} != 0",
                       alternative="two_sided",alpha=.05,group_weight="equal",positive_label=1,
                       missing="complete paired observations",columns=roles)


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
    (out/"worker.py").write_text(code)


def interpret_log(log, query):
    evidence = log | {
        "statistical_facts": analysis_contract.evidence(log),
        "unit_scores": {g: {"baseline": b, "candidate": c, "candidate_minus_baseline": c-b}
                        for g,(b,c) in log["unit_scores"].items()},
    }
    prompt = ("Interpret this paired comparison. direction is a statistical score label: when p < alpha, "
              "use higher for positive candidate_minus_baseline and lower for negative. Otherwise use unclear. "
              "It does not express causality. Use reject iff p < alpha, otherwise insufficient. "
              "State the effect with the literal unit fraction. Discuss sensitivity, false alarms, missingness, "
              "and group sizes. Justify the next experiment with a measured observation from evidence_group. "
              "Use the named baseline and candidate values for that group.")
    message = {"log": evidence}
    for attempt in range(2):
        report = query("analyst",prompt,message,REPORT)
        problems = analysis_contract.errors(report,log)
        if report["evidence_group"] not in log["unit_scores"]:
            problems.append("unknown evidence_group")
        if not problems:
            return report
        message = dict(log=evidence,previous_report=report,verification_errors=problems)
    raise ValueError(str(problems))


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
        manifest = dict(worker_contract=2,temperature=.1,max_tokens_per_call=2500,seed=args.seed,
                        model=trace["model"],variant=variant,source_sha256={})
        for name in ("open_study","open_data","objective","open_report","revised","study_replay","sandbox",
                     "analysis_contract","studies","frozen","contracts"):
            file = Path(__file__).with_name(name+".py")
            manifest["source_sha256"][file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        dump(out/"manifest.json",manifest)
        brief = json.loads(brief_path.read_text())
        dump(out/"brief.json",brief)
        if not isinstance(brief.get("observation"),str) or not brief["observation"].strip():
            raise ValueError("brief requires an observation")
        table = read_table(data)
        roles = brief.get("columns")
        if roles is None:
            initial_profile, _, _ = prepare(table,{})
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
        profile, rows, reason = prepare(table,roles)
        dump(out/"profile.json",profile)
        if reason:
            trace.update(status="insufficient_data",reason=reason)
            (out/"report.md").write_text("# Недостаточно данных\n\n"+reason+"\n")
            return trace
        context = dict(brief=brief,profile=profile)
        if variant=="baseline":
            plan = dict(question=brief["observation"],metric="balanced_accuracy",sensitivity_metric="accuracy",
                        rationale="Fixed equal-class reference workflow.",ambiguity="Equal weight for both classes assumed.",
                        limitation="Equal group weights regardless of group size.")
        else:
            role = "methodologist"
            plan, objective, context, plan_schema = plan_design(query,role,context,PLAN,DESIGN)
            trace["research_objective"] = objective
            trace["initial_plan"] = plan
            if variant in ("single","mas_review"):
                review = query("reviewer","Inspect the question, primary outcome, ambiguity and sensitivity against "
                               "the brief. Return all material problems, or an empty findings list.",context|{"plan":plan},REVIEW)
                trace["review"] = review
                if review["findings"] or plan["metric"]==plan["sensitivity_metric"]:
                    plan = query(role,DESIGN+" Revise inconsistent choices.",context|dict(previous=plan,review=review),plan_schema)
        if plan["metric"]==plan["sensitivity_metric"]:
            remaining = [metric for metric in METRICS if metric!=plan["metric"]]
            correction = query("methodologist","Keep the primary metric. Select a different sensitivity measure "
                               "and explain which assumption it tests.",
                               context|dict(previous=plan,contract_errors=["duplicate primary and sensitivity metric"]),
                               obj(sensitivity_metric=choice(*remaining),sensitivity_rationale=STRING))
            plan = plan | correction
        if variant != "baseline":
            plan["research_objective"] = objective
        plan = formalize(plan,roles)
        dump(out/"plan.json",plan)
        eligible = eligible_groups(profile,plan["metric"])
        if len(eligible)<2:
            trace.update(status="insufficient_data",reason="Fewer than two groups have defined primary scores")
            (out/"report.md").write_text(trace["reason"]+"\n")
            return trace
        trace["checks"]["plan_feasible"] = True
        payload = dict(plan=plan,brief=brief,interface=INTERFACE,
                       function_arguments_example={"rows":[["example_group",1,0,1],["example_group",0,0,0]],
                                           "metric":plan["metric"]})
        for attempt in range(2):
            source = BASE_CODE if variant=="baseline" else query("engineer",INTERFACE,payload,CODE)["code"]
            try:
                code = source if variant=="baseline" else worker_program(source)
                execution = run_code(code,dict(rows=rows,metric=plan["metric"]),required_fields={"units"})
                trace.setdefault("executions",[]).append(dict(seconds=execution.duration_s,rss=execution.runner_peak_memory_bytes))
                if not execution.ok:
                    raise ValueError(str(execution.validation_error)+" "+str(execution.stderr)[-400:])
                verify(execution.parsed["units"],scores(rows,plan["metric"]))
                break
            except ValueError as exc:
                if attempt or variant=="baseline":
                    raise
                payload = payload | dict(previous_code=source,error=str(exc))
        trace["checks"]["code"] = True
        bundle(out,code)
        dump(out/"settings.json",dict(seed=args.seed))
        from .study_replay import compute
        log = compute(data,plan,code,args.seed)
        replay = subprocess.run([sys.executable,str((out/"experiment.py").resolve()),str(data.resolve())],
                                cwd=out,capture_output=True,text=True,timeout=25)
        if replay.returncode or json.loads(replay.stdout)!=log:
            raise ValueError("exported experiment does not reproduce the numerical log")
        trace["checks"]["replay"] = True
        dump(out/"log.json",log)
        facts = analysis_contract.evidence(log)
        log["statistical_facts"] = facts
        if variant=="baseline":
            group = min(log["unit_scores"],key=lambda g:log["unit_scores"][g][1]-log["unit_scores"][g][0])
            report = dict(decision="reject" if facts["test_rejects_h0"] else "insufficient",
                          interpretation=f"Mean paired change {log['effect']:.4f} fraction.",
                          limitation=f"Eligible groups: {len(eligible)}.",next_experiment=f"Check additional observations in {group}.",
                          evidence_group=group)
        else:
            report = interpret_log(log,query)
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
    p.add_argument("--variant",choices=[*frozen.VARIANTS,"all"],default="mas_review")
    p.add_argument("--model",default=os.getenv("AGENT_EXPERIMENTER_MODEL","qwen/qwen3.8-27b"))
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--seed",type=int,default=9517)
    args=p.parse_args()
    if not args.data.is_file() or not args.brief.is_file():
        p.error("provide readable --data and --brief files")
    out=Path(tempfile.mkdtemp(dir=frozen.ROOT/"results",prefix="study7_"))
    print(out,flush=True)
    failed=False
    for v in frozen.VARIANTS if args.variant=="all" else [args.variant]:
        result=run(args,args.data,args.brief,v,out/v)
        print(v,result["status"],result.get("error",""),flush=True)
        failed |= result["status"]=="failed"
    return int(failed)


if __name__=="__main__":
    sys.exit(main())
