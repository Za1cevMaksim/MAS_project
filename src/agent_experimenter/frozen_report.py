"""Aggregate only complete comparable v5 matrices; exclude missing cells from claims."""
import argparse
import json
from pathlib import Path
from .frozen import REAL, CLASS, VARIANTS


def report(paths):
    settings=None
    seen=set()
    paired=[]
    reviews=[]
    lines=["| Модель | Вариант | План до → после | Код | Вывод | Итог | Вызовы | Токены | Время, с |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for path in paths:
        m=json.loads((path/"manifest.json").read_text())
        model=m.pop("model")
        # Provider-specific reasoning flag may differ; recorded for inspection.
        m.pop("local_reasoning")
        if settings is not None and m!=settings:
            raise ValueError("different experimental settings")
        if model in seen:
            raise ValueError("duplicate model series")
        settings=m
        seen.add(model)
        cases=[REAL,CLASS] if m["case"]=="all" else [m["case"]]
        variants=VARIANTS if m["variant"]=="all" else [m["variant"]]
        expected={(c,v,m["seed_start"]+i) for c in cases for v in variants for i in range(m["repeats"])}
        rows=[json.loads(s) for s in (path/"runs.jsonl").read_text().splitlines()]
        if len(rows)!=len(expected) or {(r["case"],r["variant"],r["seed"]) for r in rows}!=expected:
            raise ValueError("incomplete or duplicated matrix")
        for v in variants:
            rr=[r for r in rows if r["variant"]==v]
            plan=sum(r.get("initial_issues")==[] for r in rr)
            final=sum(r.get("final_issues")==[] for r in rr)
            code=sum(r["checks"].get("code",False) for r in rr)
            interpretation=sum(r["checks"].get("interpretation",False) for r in rr)
            counts=["—","—","—"] if v=="baseline" else [f"{plan} → {final}",str(code),str(interpretation)]
            lines.append("| "+" | ".join([model,v,*counts,f"{sum(r['success'] for r in rr)}/{len(rr)}",
                         str(sum(len(r["calls"]) for r in rr)),str(sum(r["tokens"] for r in rr)),
                         f"{sum(r['seconds'] for r in rr):.1f}"])+" |")
            if v in ("single","mas_review"):
                corrected=sum(bool(r.get("initial_issues")) and r.get("final_issues")==[] for r in rr)
                damaged=sum(r.get("initial_issues")==[] and bool(r.get("final_issues")) for r in rr)
                requested=sum(r.get("review",{}).get("field","accept")!="accept" for r in rr)
                field_ok=sum(r.get("field_repaired",False) for r in rr)
                reviews.append(f"{model}, {v}: запросов правки {requested}, указанное поле исправлено "
                               f"{field_ok}, план полностью исправлен {corrected}, верный план испорчен {damaged}.")
        indexed={(r["case"],r["seed"],r["variant"]):r["success"] for r in rows}
        for left,right in (("mas_review","single"),("mas_review","mas")):
            if left in variants and right in variants:
                pairs=[(indexed[c,left_seed,left],indexed[c,left_seed,right]) for c in cases
                       for left_seed in range(m["seed_start"],m["seed_start"]+m["repeats"])]
                paired.append(f"{model}, {left} / {right}: побед {sum(a>b for a,b in pairs)} / "
                              f"{sum(a<b for a,b in pairs)}, ничьих {sum(a==b for a,b in pairs)}.")
    return "\n".join(lines+[""]+reviews+[""]+paired)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("runs",nargs="+",type=Path)
    print(report(p.parse_args().runs))
