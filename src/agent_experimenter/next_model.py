"""Run a second model on exactly the recorded local v5 matrix."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

from .frozen import ROOT, DATA
from .frozen_report import report


def main():
    p=argparse.ArgumentParser()
    p.add_argument("model",help="exact identifier shown by LM Studio")
    p.add_argument("--reference",type=Path,default=ROOT/"results/frozen5_58ww1sp0")
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--dry-run",action="store_true",help="validate provenance and show command offline")
    p.add_argument("--no-local-reasoning",action="store_true")
    args=p.parse_args()
    reference=args.reference.resolve()
    report([reference])
    m=json.loads((reference/"manifest.json").read_text())
    if args.model==m["model"]:
        p.error("choose a different model identifier")
    for name,digest in m["sources"].items():
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()!=digest:
            p.error(f"frozen source changed: {name}")
    if hashlib.sha256(DATA.read_bytes()).hexdigest()!=m["data_hash"]:
        p.error("retail data differs from reference")
    command=[sys.executable,"-m","agent_experimenter.frozen","--case",m["case"],"--variant",m["variant"],
             "--repeats",str(m["repeats"]),"--model",args.model,"--base-url",args.base_url]
    if args.no_local_reasoning or not m["local_reasoning"]:
        command.append("--no-local-reasoning")
    print(f"Reference {reference.name}; model {args.model}; seed start {m['seed_start']}; "
          f"repeats {m['repeats']}; max_tokens {m['max_tokens']}",flush=True)
    if args.dry_run:
        return
    headers={}
    if key:=os.getenv("AGENT_EXPERIMENTER_API_KEY"):
        headers["Authorization"]="Bearer "+key
    request=urllib.request.Request(args.base_url.rstrip("/")+"/models",headers=headers)
    try:
        with urllib.request.urlopen(request,timeout=10) as resp:
            ids=[v["id"] for v in json.load(resp)["data"]]
    except (OSError,ValueError,KeyError) as exc:
        p.exit(2,f"Model list unavailable: {exc}\n")
    if args.model not in ids:
        p.exit(2,f"Requested model unavailable. Available: {ids}\n")
    with subprocess.Popen(command,cwd=ROOT,stdout=subprocess.PIPE,text=True) as proc:
        first=proc.stdout.readline().strip()
        print(first,flush=True)
        for line in proc.stdout:
            print(line,end="",flush=True)
        if proc.wait()!=0 or not first:
            raise SystemExit("Second model run interrupted; inspect its saved records.")
    out=Path(first)
    result=report([reference,out])
    (out/"comparison.md").write_text(result+"\n")
    print(result)
    print(out/"comparison.md")


if __name__=="__main__":
    main()
