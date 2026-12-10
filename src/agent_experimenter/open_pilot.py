"""Run the three-file comparison and invoke the separate assessment afterwards."""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .frozen import ROOT, VARIANTS
from .open_study import run


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",default=os.getenv("AGENT_EXPERIMENTER_MODEL","qwen/qwen3.8-27b"))
    p.add_argument("--base-url",default=os.getenv("AGENT_EXPERIMENTER_BASE_URL","http://127.0.0.1:1234/v1"))
    p.add_argument("--seed",type=int,default=9517)
    args=p.parse_args()
    bundle=Path(tempfile.mkdtemp(prefix="open_pilot_",dir=ROOT/"results"))
    fixtures=ROOT/"benchmark/open_pilot"
    print(bundle,flush=True)
    directories=[]
    for name in ("defects","quality","unlabelled"):
        folder=bundle/name
        folder.mkdir()
        directories.append(folder)
        for variant in VARIANTS:
            result=run(args,fixtures/(name+".csv"),fixtures/(name+".json"),variant,folder/variant)
            print(name,variant,result["status"],flush=True)
    with (bundle/"comparison.md").open("w") as report:
        subprocess.run([sys.executable,"-m","agent_experimenter.open_audit",*map(str,directories)],
                       stdout=report,check=True)
    print(bundle/"comparison.md")


if __name__=="__main__":
    main()
