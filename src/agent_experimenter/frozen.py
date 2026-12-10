"""Frozen v5 pilot. Forecast targets are withheld at each monthly origin."""
import argparse
import csv
import hashlib
import json
import math
import os
import random
import statistics as st
import tempfile
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from .research import CODE, STRING, call, choice, obj
from .sandbox import run_code
from .studies import inference

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT/"benchmark/aus_retail.csv"
SHA = "82e57a40d6ad5853fb7ecd69b11c1f7197fbf044700e97697b068a222dc5140f"
REAL = "retail2018"
CLASS = "inspection"
VARIANTS = ("baseline","single","mas","mas_review")
PLAN5 = obj(h0=STRING,h1=STRING,observation_unit=choice("state_month","inspection"),
            independent_unit=choice("state","factory"),measurement_unit=choice("million AUD","fraction"),
            metric=choice("mae","balanced_accuracy","accuracy"),better=choice("lower","higher"),
            aggregation=choice("months_then_states","classes_then_factories","pool_rows"),
            comparator=choice("previous_month","seasonal_lag12","incumbent_classifier"),
            evaluation=choice("rolling_2018","heldout_inspections"),example_score=STRING)
REVIEW5 = obj(field=choice("accept",*PLAN5["required"]),reason=STRING)
REPORT5 = obj(decision=choice("reject","insufficient"),direction=choice("lower","higher","unclear"),
              measurement_unit=choice("million AUD","fraction"),interpretation=STRING,
              limitation=STRING,next_experiment=STRING)


def design(case):
    if case == REAL:
        return ("Forecast monthly cafe turnover. Does using the same month last year improve on naive persistence "
                "(last available month)? Evaluate 2018 month by month using only prior months. "
                "Measure typical absolute error and give every state equal weight. Turnover is in million AUD. "
                "Worked example: truth [8,12], candidate [7,9]. Give candidate score as a decimal.",
                dict(observation_unit="state_month",independent_unit="state",measurement_unit="million AUD",
                     metric="mae",better="lower",aggregation="months_then_states",comparator="previous_month",
                     evaluation="rolling_2018"),2.0)
    return ("Compare incumbent and challenger classifiers on held-out inspections. Give both true classes "
            "equal weight within each factory, then give each factory equal weight. Measure fraction correct. "
            "Worked example: nine common items correct, one rare item wrong. Give candidate score as a decimal.",
            dict(observation_unit="inspection", independent_unit="factory",measurement_unit="fraction",
                 metric="balanced_accuracy",better="higher",aggregation="classes_then_factories",
                 comparator="incumbent_classifier",evaluation="heldout_inspections"),0.5)


def issues(plan, case):
    _,expected,witness = design(case)
    bad = [k for k,v in expected.items() if plan[k]!=v]
    try:
        ok = math.isclose(float(plan["example_score"]),witness,abs_tol=1e-8)
    except ValueError:
        ok = False
    if not ok:
        bad.append("example_score")
    if plan["h0"].strip()==plan["h1"].strip():
        bad.append("h1")
    return bad


def batches(case):
    if case==REAL:
        if hashlib.sha256(DATA.read_bytes()).hexdigest()!=SHA:
            raise ValueError("source checksum changed")
        states = defaultdict(dict)
        with DATA.open() as f:
            for r in csv.DictReader(f):
                if r["Industry"]=="Cafes, restaurants and catering services":
                    month=datetime.strptime(r["Month"],"%Y %b")
                    states[r["State"]][month.year*12+month.month-1]=float(r["Turnover"])
        for m in range(2018*12,2019*12):
            history={s:[series[i] for i in range(m-12,m)] for s,series in states.items()}
            yield {"history":history}, {s:[abs(states[s][m]-v[-1]),abs(states[s][m]-v[0])]
                                       for s,v in history.items()}, {s:series[m] for s,series in states.items()}
    else:
        rng=random.Random(8741)
        rows=[]
        expected={}
        for i in range(24):
            key=f"F{100+i}"
            block=[]
            for label,n in ((0,21+i),(1,2+i%4)):
                for j in range(n):
                    block.append([key,label,int(rng.random() < (.04 if not label else .32)),
                                  int(rng.random() < (.13 if not label else .78))])
            expected[key]=[st.mean(st.mean(r[c]==y for r in block if r[1]==y) for y in (0,1))
                           for c in (2,3)]
            rows.extend(block)
        rng.shuffle(rows)
        yield {"rows":rows},expected,None


def test_units(scores,seed):
    if len(scores)<=16:
        s=inference({"units":scores,"n_used":len(scores)},seed)
        return {k:s[k] for k in ("effect","p","ci95","iqr_flagged_units")} | {"test":"exact paired sign flip"}
    rng=random.Random(seed)
    deltas=[b-a for a,b in scores.values()]
    extreme=sum(abs(sum(rng.choice((-1,1))*v for v in deltas))>=abs(sum(deltas))-1e-12 for _ in range(9999))
    draws=sorted(st.mean(rng.choices(deltas,k=len(deltas))) for _ in range(2000))
    q1,_,q3=st.quantiles(deltas,n=4,method="inclusive")
    return dict(effect=st.mean(deltas),p=(1+extreme)/10000,ci95=[draws[49],draws[1949]],
                iqr_flagged_units=[k for k,(a,b) in scores.items() if not q1-1.5*(q3-q1)<=b-a<=q3+1.5*(q3-q1)],
                test="Monte Carlo paired sign flip, 9999 draws")


def evaluate(code,case,seed,record):
    accumulated=defaultdict(list)
    for data,expected,targets in batches(case):
        if code is None:
            values=expected
        else:
            result=run_code(code,data,required_fields={"units"})
            record["executions"].append({"seconds":result.duration_s,"rss":result.runner_peak_memory_bytes,
                                         "error":result.validation_error})
            if not result.ok:
                raise ValueError(str(result.validation_error)+" "+str(result.stderr)[-400:])
            values=result.parsed["units"]
            if not isinstance(values,dict) or set(values)!=set(expected):
                raise ValueError("unit keys mismatch")
            for k,pair in values.items():
                if not isinstance(pair,list) or len(pair)!=2 or not all(type(x) in (float,int) and math.isfinite(x) for x in pair):
                    raise ValueError("need finite numeric pairs")
                if targets is not None:
                    hist=data["history"][k]
                    if pair != [hist[-1],hist[0]]:
                        raise ValueError("forecast violates declared lag rule")
                    values[k]=[abs(x-targets[k]) for x in pair]
                if not all(math.isclose(a,b,abs_tol=1e-8) for a,b in zip(values[k],expected[k])):
                    raise ValueError("unit scores fail independent numeric check")
        for k,pair in values.items():
            accumulated[k].append(pair)
    scores={k:[st.mean(col) for col in zip(*pairs)] for k,pairs in accumulated.items()}
    return test_units(scores,seed) | {"unit_scores":scores}


def episode(args,case,variant,seed):
    question,gold,witness=design(case)
    r=dict(case=case,variant=variant,seed=seed,calls=[],executions=[],checks={},success=False)
    start=time.monotonic()
    def ask(role,prompt,data,schema,keys):
        return call(args,r,role,prompt,data,schema,input_keys=keys)
    try:
        if variant=="baseline":
            r["log"]=evaluate(None,case,seed,r)
            r["success"]=True
            return r
        solo=variant=="single"
        role="researcher" if solo else "methodologist"
        plan=ask(role,"Formalize two-sided hypotheses, aggregation order, baseline, evaluation and units. "
                 "Compute the worked example.",{"brief":question},PLAN5,{"brief"})
        bad=issues(plan,case)
        r["initial_plan"]=plan
        r["initial_issues"]=bad
        if variant in ("single","mas_review"):
            review=ask(role if solo else "reviewer","Check plan against the brief and worked example. "
                       "Name the first incorrect field or accept.",{"brief":question,"plan":plan},
                       REVIEW5,{"brief","plan"})
            r["review"]=review
            if review["field"]!="accept":
                old=plan
                plan=ask(role,"Correct the named field and dependent fields, recompute the worked example.",
                         {"brief":question,"previous":old,"review":review},PLAN5,{"brief","previous","review"})
                r["field_repaired"]=old[review["field"]]!=plan[review["field"]] and review["field"] not in issues(plan,case)
        r["plan"]=plan
        r["final_issues"]=issues(plan,case)
        r["checks"]["plan"]=not r["final_issues"]
        if not r["checks"]["plan"]:
            return r
        contract=("Input {history:{state:[12 previous monthly turnovers in chronological order]}}. "
                  "Return forecasts for next month, [baseline,candidate] per state." if case==REAL else
                  "Input {rows:[[factory,true_class,incumbent_prediction,challenger_prediction],...]}. "
                  "Return [incumbent_score,challenger_score] per factory.")
        prompt="Write a standalone Python program. Use json.load(sys.stdin), print JSON {units:{id:[number,number]}}. Imports only json,sys,statistics,math."
        handoff={"plan":plan,"interface":contract}
        code=ask(role if solo else "engineer",prompt,handoff,CODE,{"plan","interface"})["code"]
        try:
            log=evaluate(code,case,seed,r)
        except ValueError as e:
            code=ask(role if solo else "engineer_repair",prompt,handoff|{"previous_code":code,"error":str(e)},CODE,
                     {"plan","interface","previous_code","error"})["code"]
            log=evaluate(code,case,seed,r)
        r["checks"]["code"]=True
        log.update(measurement_unit=plan["measurement_unit"], independent_unit=plan["independent_unit"],
                   metric=plan["metric"],better=plan["better"],contrast="candidate minus baseline",alpha=.05)
        r["log"]=log
        report=ask(role if solo else "analyst","Interpret the numerical log, anomalies and uncertainty. "
                   "Copy measurement_unit exactly and use it literally in interpretation with the effect. "
                   "Use unclear direction when p >= alpha. Suggest a concrete next experiment.",
                   {"log":log},REPORT5,{"log"})
        r["report"]=report
        reject=log["p"]<.05
        r["checks"]["interpretation"]=(report["decision"]==("reject" if reject else "insufficient")
            and report["direction"]==(("lower" if log["effect"]<0 else "higher") if reject else "unclear")
            and report["measurement_unit"]==gold["measurement_unit"] and gold["measurement_unit"] in report["interpretation"])
        r["success"]=all(r["checks"].values())
    except Exception as e:
        r["error"]=str(e)
    finally:
        r["seconds"]=time.monotonic()-start
        r["tokens"]=sum(c.get("usage",{}).get("total_tokens",0) for c in r["calls"])
    return r


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",default=os.getenv("AGENT_EXPERIMENTER_MODEL","google/gemma-4-12b-qat"))
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--local-reasoning",action=argparse.BooleanOptionalAction,default=True)
    p.add_argument("--case",choices=[REAL,CLASS,"all"],default="all")
    p.add_argument("--variant",choices=[*VARIANTS,"all"],default="all")
    p.add_argument("--repeats",type=int,default=1)
    args=p.parse_args()
    args.max_tokens=2500
    if args.repeats<1:
        p.error("positive repeats required")
    out=Path(tempfile.mkdtemp(prefix="frozen5_",dir=ROOT/"results"))
    print(out,flush=True)
    manifest={"model":args.model,"seed_start":9517,"repeats":args.repeats,"max_tokens":2500,
              "case":args.case,"variant":args.variant,"local_reasoning":args.local_reasoning,"data_hash":SHA,
              "sources":{p:hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()
                         for p in ("frozen.py","research.py","studies.py","sandbox.py")}}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
    with (out/"runs.jsonl").open("x") as f:
        for i in range(args.repeats):
            for case in ((REAL,CLASS) if args.case=="all" else [args.case]):
                for variant in (VARIANTS if args.variant=="all" else [args.variant]):
                    r=episode(args,case,variant,9517+i)
                    f.write(json.dumps(r,ensure_ascii=False)+"\n")
                    f.flush()
                    print(case,variant,r["success"],r.get("final_issues"),r.get("error",""),flush=True)


if __name__=="__main__":
    main()
