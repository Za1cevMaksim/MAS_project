"""Run a monthly forecasting experiment directly from a raw turnover CSV and an observation."""
import argparse
import ast
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import analysis_contract, frozen
from .forecast_replay import compute, label, month_id, read_csv
from .open_study import bundle, dump
from .research import CODE, STRING, obj, choice
from .revised import ask

PROMPT = ("Design an executable one-month-ahead rolling-origin test of the observation. Select "
          "one relevant industry, an ordinary comparator, seasonal candidate, evaluation length and error "
          "metric. In rationale explain only the choice of metric and forecasting methods. "
          "Each State is one independent paired unit; months are repeated observations inside each State. The runner documents this fixed two-sided design separately.")
ENGINEER = ("Write def forecast(history, target, plan) returning a dictionary keyed by the actual values of row['State']. For each distinct State compute two forecasts within that region and store them as [baseline, candidate]. Never average turnover across regions. "
            "history is a list of unordered dictionaries with string fields State, Month ('YYYY Mon'), "
            "Turnover. target is a 'YYYY Mon' string. Group by State, index by calendar month, convert "
            "turnover to float. Implement the plan's baseline and candidate lag rules for that target. "
            "Use builtins or statistics/math only. Months Jan through Dec. No datetime or calendar "
            "imports. Also define region_error(actual, predicted, metric) taking two lists of numbers and MAE or RMSE, returning one numeric regional error. Return only imports and function definitions; I/O is provided.")


def bind(source):
    tree=ast.parse(source)
    if any(not isinstance(node,(ast.FunctionDef,ast.Import,ast.ImportFrom)) for node in tree.body):
        raise ValueError("return function definitions and imports only")
    functions=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="forecast"]
    if len(functions)!=1 or len(functions[0].args.args)!=3:
        raise ValueError("expected forecast(history, target, plan)")
    if not any(isinstance(node,ast.FunctionDef) and node.name=="region_error" and len(node.args.args)==3 for node in tree.body):
        raise ValueError("expected region_error(actual, predicted, metric)")
    return source+"""
import sys,json
p=json.load(sys.stdin)
if 'history' in p:
    result={'forecasts':forecast(p['history'],p['target'],p['plan'])}
else:
    result={'scores':{g:[region_error(series['actual'],series[k],p['metric']) for k in ('baseline','candidate')]
                      for g,series in p['series'].items()}}
print(json.dumps(result))
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",type=Path,default=frozen.DATA)
    p.add_argument("--observation",default="Кажется, сезонность помогает прогнозировать месячный оборот кафе и ресторанов. Проверь это на прошлых данных.")
    p.add_argument("--model",default=os.getenv("AGENT_EXPERIMENTER_MODEL","qwen/qwen3.8-27b"))
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--seed",type=int,default=9517)
    args=p.parse_args()
    out=Path(tempfile.mkdtemp(dir=frozen.ROOT/"results",prefix="raw_forecast_"))
    print(out,flush=True)
    started=time.monotonic()
    trace=dict(seed=args.seed,model=args.model,observation=args.observation,calls=[],success=False)
    def query(role,prompt,payload,schema):
        answer,issues=ask(args,trace,role,prompt,payload,schema)
        if issues:
            answer,issues=ask(args,trace,role,prompt,payload|dict(previous=answer,errors=issues),schema)
        if issues:
            raise ValueError(str(issues))
        return answer
    try:
        rows=read_csv(args.data)
        trace["input_sha256"]=hashlib.sha256(args.data.read_bytes()).hexdigest()
        trace["source_sha256"]={name:hashlib.sha256(Path(__file__).with_name(name+".py").read_bytes()).hexdigest()
                                for name in ("forecast_study","forecast_replay","sandbox","frozen","studies","revised","analysis_contract")}
        sectors=sorted({r["Industry"] for r in rows})
        profile=dict(columns=list(rows[0]),industries=sectors,frequency="monthly",unit="million AUD",
                     periods=[label(f(month_id(r["Month"]) for r in rows)) for f in (min,max)])
        dump(out/"profile.json",profile)
        schema=obj(question=STRING,industry=choice(*sectors),baseline=choice("last_month","mean_last_3"),
                   candidate=choice("seasonal_lag12","mean_last_two_seasons"),metric=choice("MAE","RMSE"),
                   evaluation_months=choice("12","24"),rationale=STRING)
        plan=query("methodologist",PROMPT,dict(observation=args.observation,profile=profile),schema)
        end=max(month_id(r["Month"]) for r in rows if r["Industry"]==plan["industry"])
        delta=f"mean regional {plan['metric']}({plan['candidate']}) minus {plan['metric']}({plan['baseline']})"
        plan.update(start=label(end-int(plan["evaluation_months"])+1),end=label(end),seed=args.seed,
                    horizon_months=1,cutoff="strictly before target month",group="State",h0=delta+" = 0",h1=delta+" != 0")
        dump(out/"plan.json",plan)
        payload=dict(observation=args.observation,plan=plan,
                     example_return_shape={"Region A":[10.0,11.0],"Region B":[20.0,22.0]},
                     example_input={"history":[{"State":"Example","Month":"2010 Jan","Turnover":"12.4"}],"target":"2012 Jan"})
        for attempt in range(2):
            source=query("engineer",ENGINEER,payload,CODE)["code"]
            try:
                worker=bind(source)
                resources=[]
                trace.setdefault("execution_attempts",[]).append(resources)
                log,resources=compute(rows,plan,worker,args.seed,resources)
                break
            except (SyntaxError,ValueError) as exc:
                trace.setdefault("execution_errors",[]).append(str(exc))
                if attempt:
                    raise
                payload=payload|dict(previous_code=source,error=str(exc))
        bundle(out,worker)
        shutil.copyfile(Path(__file__).with_name("forecast_replay.py"),out/"experiment.py")
        dump(out/"log.json",log)
        trace["executions"]=resources
        replay=subprocess.run([sys.executable,str(out/"experiment.py"),str(args.data.resolve())],
                              check=True,capture_output=True,text=True,timeout=300)
        if json.loads(replay.stdout)!=log:
            raise ValueError("independent replay differs")
        trace["reproduced"]=True
        evidence={k:v for k,v in log.items() if k not in ("forecasts","unit_scores")}
        evidence["regions"]={g:dict(baseline=b,candidate=c,delta=c-b) for g,(b,c) in log["unit_scores"].items()}
        facts=analysis_contract.evidence(log)
        evidence.update(facts)
        evidence["score_direction"]=("lower" if log["effect"]<0 else "higher") if facts["test_rejects_h0"] else "unclear"
        evidence["decided_by_test"]="reject" if facts["test_rejects_h0"] else "insufficient"
        report_schema=obj(interpretation=STRING,evidence_region=choice(*evidence["regions"]),
                          regional_baseline_error={"type":"number"},regional_candidate_error={"type":"number"},
                          limitation=STRING,next_experiment=STRING)
        message=dict(log=evidence)
        for attempt in range(2):
            report=query("analyst","Interpret the measured log. The formal decision is already computed in "
                         "decided_by_test. Explain what the effect and uncertainty mean for forecast errors. "
                         "State the effect in million AUD. Select one evidence_region and copy its baseline "
                         "and candidate errors to the respective numeric fields (at least two decimal places). "
                         "Explain why that region warrants a next experiment, and identify a limitation.",
                         message,report_schema)
            regional=evidence["regions"][report["evidence_region"]]
            issues=[key for key in ("baseline","candidate") if not math.isclose(
                regional[key],report["regional_"+key+"_error"],abs_tol=.00500001)]
            if not issues and "million AUD" in report["interpretation"]:
                break
            if attempt:
                raise ValueError(f"analyst evidence or unit mismatch: {issues}")
            message=dict(log=evidence,previous=report,correction="Check the literal unit million AUD and "
                         "copy both named scores for the selected region. Mismatched score fields: "+str(issues))
        report.update(decision=evidence["decided_by_test"],direction=evidence["score_direction"],
                      ci_position="includes_zero" if facts["interval_contains_zero"] else "excludes_zero",
                      decision_source="paired test in runner")
        dump(out/"analysis.json",report)
        group=report["evidence_region"]
        b,c=log["unit_scores"][group]
        (out/"report.md").write_text("\n\n".join(["# "+plan["question"],args.observation,plan["rationale"],
                    f"{plan['industry']}, {plan['start']} — {plan['end']}. {log['forecast_count']} пар прогнозов. "
                    f"Единица парного теста — регион (n={len(log['unit_scores'])}); ошибки сначала агрегированы по месяцам внутри региона.",
                    "H0: "+plan["h0"],"H1: "+plan["h1"],
                    f"{plan['metric']}, кандидат минус baseline: {log['effect']:.3f} млн AUD; "
                    f"95% CI [{log['ci95'][0]:.3f}, {log['ci95'][1]:.3f}], p = {log['p']:.5g}.",
                    report["interpretation"],report["limitation"],f"{group}: baseline {b:.3f}, кандидат {c:.3f} млн AUD.",
                    report["next_experiment"]])+"\n")
        trace["success"]=True
    except Exception as exc:
        trace["error"]=str(exc)
    finally:
        trace["seconds"]=time.monotonic()-started
        trace["tokens"]=sum(c.get("usage",{}).get("total_tokens",0) for c in trace["calls"])
        dump(out/"trace.json",trace)
    print(trace["success"],trace.get("error",""),flush=True)
    return int(not trace["success"])


if __name__=="__main__":
    sys.exit(main())
