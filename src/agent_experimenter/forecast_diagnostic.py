"""Conditional downstream test; supplied plan is disclosed in the output."""
import argparse
import json
import os
import tempfile
from pathlib import Path

from .frozen import ROOT, REAL, CODE, REPORT5, call, design, evaluate


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",default=os.getenv("AGENT_EXPERIMENTER_MODEL","google/gemma-4-12b-qat"))
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--local-reasoning",action=argparse.BooleanOptionalAction,default=True)
    args=p.parse_args()
    args.max_tokens=2500
    _,plan,witness=design(REAL)
    plan.update(h0="Mean paired difference in MAE equals zero",h1="Mean paired difference differs from zero",
                example_score=str(witness))
    out=Path(tempfile.mkdtemp(prefix="conditional5_",dir=ROOT/"results"))
    r=dict(model=args.model,case=REAL,seed=9517,calls=[],executions=[],supplied_plan=plan,
           condition="human verified contract",success=False)
    try:
        payload={"plan":plan,"interface":"history maps arbitrary territory names to 12 numbers each, oldest first. "
                 "Iterate over all key/value pairs. Copy the territory names unchanged. "
                 "For each territory return its last value and its first value, in that order. "
                 "The only top-level stdin key is history."}
        prompt=("Write a standalone Python program using json and sys. Start with "
                "history = json.load(sys.stdin)['history']. Territory names are the keys of history. "
                "Use all items. Print one JSON object with top-level key units.")
        for attempt in range(2):
            code=call(args,r,"engineer",prompt,payload,CODE,input_keys=set(payload))["code"]
            try:
                log=evaluate(code,REAL,9517,r)
                break
            except ValueError as e:
                if attempt:
                    raise
                payload.update(code=code,error=str(e))
        log.update(metric="mae",measurement_unit="million AUD",independent_unit="state",
                   contrast="candidate minus baseline",better="lower",alpha=.05)
        r["log"]=log
        report=call(args,r,"analyst","Interpret the effect in million AUD. State uncertainty, concrete regional "
                    "differences, limitation and next experiment. Use unclear direction when p >= alpha.",
                    {"log":log},REPORT5,input_keys={"log"})
        r["report"]=report
        r["success"]=(report["measurement_unit"]=="million AUD" and "million AUD" in report["interpretation"]
                      and report["decision"]=="insufficient" and report["direction"]=="unclear")
    except Exception as e:
        r["error"]=str(e)
    (out/"diagnostic.json").write_text(json.dumps(r,indent=2,ensure_ascii=False))
    print(out,r["success"],r.get("error",""),flush=True)


if __name__=="__main__":
    main()
