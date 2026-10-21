from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backends import DemoBackend, LMStudioBackend
from .audit import write_audit
from .contracts import ModelCallError
from .reporting import write_report
from .variants import run_baseline, run_mas, run_single


def load_tasks(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def cmd_run(args: argparse.Namespace) -> None:
    if args.repeats < 1:
        raise ValueError("--repeats must be at least 1")
    tasks = load_tasks(Path(args.tasks))
    if args.task:
        tasks = [task for task in tasks if task["id"] in set(args.task)]
    if args.rerun_failed_from:
        failed = {
            (record["task_id"], record["variant"], int(record.get("repeat_index", 1)))
            for record in (json.loads(line) for line in Path(args.rerun_failed_from).read_text(encoding="utf-8").splitlines() if line.strip())
            if not record["final_success"]
        }
        repeat_indexes = sorted({repeat_index for _, _, repeat_index in failed})
    else:
        failed = None
        repeat_indexes = range(1, args.repeats + 1)
    backend = DemoBackend() if args.backend == "demo" else LMStudioBackend(args.model, args.base_url, args.max_tokens)
    variants = ["baseline", "single", "mas"] if args.variant == "all" else [args.variant]
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "runs.jsonl"
    mode = "a" if args.append or args.rerun_failed_from else "w"
    with output_path.open(mode, encoding="utf-8") as handle:
        for repeat_index in repeat_indexes:
            seed = args.seed_base + repeat_index - 1
            for task in tasks:
                for variant in variants:
                    if failed is not None and (task["id"], variant, repeat_index) not in failed:
                        continue
                    print(f"RUN repeat={repeat_index} seed={seed} task={task['id']} variant={variant}", flush=True)
                    try:
                        if variant == "baseline":
                            record = run_baseline(task, args.prompt_rate, args.completion_rate, repeat_index, seed)
                        elif variant == "single":
                            record = run_single(task, backend, args.prompt_rate, args.completion_rate, repeat_index, seed)
                        else:
                            record = run_mas(task, backend, args.prompt_rate, args.completion_rate, repeat_index, seed)
                        payload = record.to_dict()
                    except Exception as exc:
                        model_error = exc if isinstance(exc, ModelCallError) else None
                        payload = {
                            "protocol_version": "3.0",
                            "task_id": task["id"], "repeat_index": repeat_index, "seed": seed,
                            "variant": variant, "backend": args.backend, "model": args.model,
                            "first_attempt_success": False, "final_success": False, "conclusion_match": False,
                            "anomaly_match": False, "attempts": 1, "duration_s": 0.0,
                            "usage": {
                                "prompt_tokens": model_error.usage.prompt_tokens if model_error else 0,
                                "completion_tokens": model_error.usage.completion_tokens if model_error else 0,
                                "total_tokens": model_error.usage.total_tokens if model_error else 0,
                            },
                            "estimated_cost_usd": 0.0, "conclusion": "error",
                            "expected_conclusion": task["expected_conclusion"], "methodology_quality_score": 0.0,
                            "methodology": {}, "experiment_log": None, "analysis": {},
                            "failures": [f"runner_error:{type(exc).__name__}:{exc}"],
                            "generated_code": "", "attempt_history": [],
                            "model_error_role": model_error.role if model_error else "",
                            "model_error_raw_content": model_error.raw_content if model_error else "",
                        }
                        if model_error:
                            payload["duration_s"] = model_error.duration_s
                            payload["estimated_cost_usd"] = (
                                model_error.usage.prompt_tokens / 1_000_000 * args.prompt_rate
                                + model_error.usage.completion_tokens / 1_000_000 * args.completion_rate
                            )
                    handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
                    handle.flush()
                    print(f"DONE repeat={repeat_index} task={task['id']} variant={variant} success={payload['final_success']} tokens={payload['usage']['total_tokens']}", flush=True)
    print(f"Saved {output_path}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent-experimenter")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--tasks", default="benchmark/tasks.json")
    run.add_argument("--task", action="append")
    run.add_argument("--variant", choices=["all", "baseline", "single", "mas"], default="all")
    run.add_argument("--backend", choices=["demo", "lmstudio"], default="demo")
    run.add_argument("--model", default="google/gemma-4-12b-qat")
    run.add_argument("--base-url", default="http://127.0.0.1:1234/v1")
    run.add_argument("--max-tokens", type=int, default=3000)
    run.add_argument("--prompt-rate", type=float, default=0.0, help="USD per million prompt tokens")
    run.add_argument("--completion-rate", type=float, default=0.0, help="USD per million completion tokens")
    run.add_argument("--repeats", type=int, default=1, help="Independent repetitions with consecutive seeds")
    run.add_argument("--seed-base", type=int, default=20261022)
    run.add_argument("--output", required=True)
    run.add_argument("--append", action="store_true")
    run.add_argument("--rerun-failed-from")
    run.set_defaults(func=cmd_run)
    report = sub.add_parser("report")
    report.add_argument("--input", required=True)
    report.add_argument("--output", required=True)
    report.set_defaults(func=lambda args: write_report(Path(args.input), Path(args.output)))
    audit = sub.add_parser("audit")
    audit.add_argument("--input", required=True)
    audit.add_argument("--tasks", default="benchmark/tasks.json")
    audit.add_argument("--output", required=True)
    audit.set_defaults(func=lambda args: write_audit(Path(args.input), Path(args.tasks), Path(args.output)))
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)
