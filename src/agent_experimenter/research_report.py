"""Compare completed, scored protocol-4 runs with matching provenance."""
import argparse
import json
from pathlib import Path


def compare(paths):
    by_key = {}
    version = None
    for path in paths:
        config = json.loads((path / "config.json").read_text())
        signature = (config["source_sha256"], config["model"], config["max_tokens"], config["local_reasoning"])
        if version is not None and signature != version:
            raise ValueError("incompatible model, protocol source or generation settings")
        version = signature
        for line in (path / "runs.jsonl").read_text().splitlines():
            r = json.loads(line)
            key = (r["case"], r["dataset_sha256"], r["seed"], r["variant"])
            if key in by_key or not r.get("scored"):
                raise ValueError(f"duplicate or unscored observation: {key}")
            by_key[key] = r
    if not by_key:
        raise ValueError("no observations")
    matched = {key[:3] for key in by_key}
    print("| Variant | First | Final | Runs | Tokens | Seconds |")
    print("|---|---:|---:|---:|---:|---:|")
    for variant in ("baseline","single","mas","mas_review"):
        if not all((*key,variant) in by_key for key in matched):
            raise ValueError(f"incomplete comparison for {variant}")
        rows = [by_key[(*key,variant)] for key in matched]
        first, final, tokens, seconds = (sum(r[k] for r in rows) for k in
                                         ("first_success","success","tokens","seconds"))
        print(f"| {variant} | {first} | {final} | {len(rows)} | {tokens} | {seconds:.1f} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("runs", nargs="+", type=Path)
    compare(parser.parse_args().runs)
