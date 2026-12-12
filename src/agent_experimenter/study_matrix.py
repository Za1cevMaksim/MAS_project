"""Run and independently audit the paired held-out study matrix."""
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from types import SimpleNamespace

from .frozen import ROOT, VARIANTS
from .open_study import ABLATIONS, STUDY_VARIANTS, dump, run

SUITES = {
    "final": (ROOT/"benchmark/final_study", VARIANTS,
              "Одна таблица контроля качества, две цели и вход без истинной метки."),
    "cross-domain": (ROOT/"benchmark/cross_domain", STUDY_VARIANTS,
                     "Две синтетические таблицы и четыре цели в оцифровке фондов и прогнозе времени прибытия."),
    "defense": (ROOT/"benchmark/cross_domain", (*VARIANTS, *ABLATIONS),
                "Четыре общие постановки. Вариант mas служит также абляцией проверки плана."),
}
DEFAULT_SEEDS = (9517, 9569)


def load(path):
    return json.loads(path.read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(fixtures, case, folder, trace, model, seed):
    data = fixtures/case["data"]
    if (trace["variant"] != folder.name or trace["seed"] != seed
            or trace["model"] != (None if folder.name == "baseline" else model)
            or trace["data_sha256"] != sha256(data)
            or trace["brief_sha256"] != sha256(fixtures/case["brief"])):
        raise ValueError(f"saved trace does not match scheduled episode: {folder}")

    calls = trace["calls"]
    repaired = any({"previous", "previous_code", "previous_report", "contract_errors"}.intersection(call["input"])
                   for call in calls)
    row = dict(case=case["id"], variant=folder.name, seed=seed, status=trace["status"],
               calls=len(calls), tokens=trace["tokens"], seconds=trace["seconds"], repaired=repaired)
    if trace.get("error"):
        row["error"] = trace["error"]
    if case["metric"] is None:
        stop = (trace["status"] == "insufficient_data" and "truth" in trace.get("reason", "")
                and not (folder/"log.json").exists())
        return row | dict(correct_stop=stop, technical=stop, rubric_ok=stop, first=stop and not repaired)

    plan_file = folder/"plan.json"
    plan = load(plan_file) if plan_file.exists() else {}
    row["metric"] = plan.get("metric")
    row["metric_correct"] = row["metric"] == case["metric"]
    row["group_weight"] = plan.get("group_weight")
    row["weight_correct"] = "group_weight" not in case or row["group_weight"] == case["group_weight"]
    row["objective_correct"] = row["metric_correct"] and row["weight_correct"]
    log_file = folder/"log.json"
    row.update(reproduced=False, conclusion_correct=False, group_count_correct=False, reference_correct=False)
    if log_file.exists():
        log = load(log_file)
        replay = subprocess.run(
            [sys.executable, str((folder/"experiment.py").resolve()), str(data.resolve())],
            cwd=folder, capture_output=True, timeout=25,
        )
        row["reproduced"] = replay.returncode == 0 and replay.stdout == log_file.read_bytes()
        row["group_count_correct"] = len(log["unit_scores"]) == case["eligible_groups"]
        row["reference_correct"] = (
            ("effect" not in case or math.isclose(log["effect"], case["effect"], rel_tol=1e-8, abs_tol=1e-8))
            and ("excluded_groups" not in case or sorted(case["excluded_groups"]) == log["excluded_groups"])
        )
        row.update(effect=log["effect"], p=log["p"], ci95=log["ci95"], groups=len(log["unit_scores"]))
        analysis_file = folder/"analysis.json"
        if analysis_file.exists():
            analysis = load(analysis_file)
            reject = log["p"] < log["alpha"]
            direction = ("lower" if log["effect"] < 0 else "higher") if reject else "unclear"
            row["conclusion_correct"] = (analysis["decision"] == ("reject" if reject else "insufficient")
                                         and analysis["direction"] == direction
                                         and analysis["measurement_unit"] == log["measurement_unit"])
            if group := analysis.get("evidence_group"):
                measured = analysis.get("group_evidence", {})
                before, after = log["unit_scores"][group]
                row["conclusion_correct"] &= (measured.get("baseline") == before
                                               and measured.get("candidate") == after)
            row["recommendation"] = analysis["recommendation_id"]
    row["technical"] = trace["status"] == "completed" and row["reproduced"] and row["conclusion_correct"]
    row["rubric_ok"] = row["technical"] and row["objective_correct"] and row["group_count_correct"] and row["reference_correct"]
    row["first"] = row["rubric_ok"] and not repaired
    return row


def write_report(folder, manifest, rows):
    lines = [
        "# Сквозное сравнение на новых постановках", "",
        f"Модель `{manifest['model']}`, seed {', '.join(map(str, manifest['seeds']))}.",
        SUITES[manifest["suite"]][2],
        f"Параллельных эпизодов {manifest['jobs']}. Критерии зафиксированы внутри проекта до запуска. В запросах доступны только описание, данные по контракту и результаты предыдущих этапов.",
        "",
        "| Вариант | Эпизоды | Метрика и агрегация, размеченные задачи | Воспроизведение, задачи с меткой | "
        "Технический итог | Рубрика сразу → итог | Вызовы | Токены | Секунды |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for variant in manifest["variants"]:
        episodes = [r for r in rows if r["variant"] == variant]
        labelled = [r for r in episodes if "objective_correct" in r]
        valid = sum(r["rubric_ok"] for r in episodes)
        lines.append(
            f"| {variant} | {len(episodes)} | {sum(r['objective_correct'] for r in labelled)}/{len(labelled)} "
            f"| {sum(r['reproduced'] for r in labelled)}/{len(labelled)} "
            f"| {sum(r['technical'] for r in episodes)}/{len(episodes)} "
            f"| {sum(r['first'] for r in episodes)} → {valid}/{len(episodes)} "
            f"| {sum(r['calls'] for r in episodes)} | {sum(r['tokens'] for r in episodes)} "
            f"| {sum(r['seconds'] for r in episodes):.1f} |"
        )
    lines.extend(["", "Технический итог для размеченного входа требует завершения, точного воспроизведения лога "
                  "и правильной атрибуции формального вывода и выбранной пары. "
                  "Рубрика дополнительно сверяет метрику, агрегацию, эффект и подходящие группы в пределах заданных эталонов. "
                  "Для входа без разметки засчитывается обоснованная остановка. "
                  "Первый успех считается без повторных вызовов для исправления. Токены и время включают все попытки.",
                  "", "| Seed | Задача | Вариант | Метрика | Вес групп | Статус | Рубрика |",
                  "|---:|---|---|---|---|---|---:|"])
    for row in rows:
        path = f"{row['seed']}/{row['case']}/{row['variant']}"
        lines.append(f"| {row['seed']} | {row['case']} | [{row['variant']}]({path}/trace.json) "
                     f"| {row.get('metric') or '—'} | {row.get('group_weight') or '—'} | {row['status']} | {'да' if row['rubric_ok'] else 'нет'} |")
    (folder/"comparison.md").write_text("\n".join(lines)+"\n")
    dump(folder/"summary.json", rows)


def run_episode(fixtures, args, case, variant, destination):
    if (destination/"trace.json").is_file():
        trace = load(destination/"trace.json")
    else:
        if destination.exists():
            preserved = Path(tempfile.mkdtemp(prefix=variant+"_incomplete_", dir=destination.parent))
            destination.rename(preserved)
        trace = run(args, fixtures/case["data"], fixtures/case["brief"], variant, destination)
    return evaluate(fixtures, case, destination, trace, args.model, args.seed)



def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", default=os.getenv("AGENT_EXPERIMENTER_MODEL", "qwen/qwen3.8-27b"))
    cli.add_argument("--base-url", default=os.getenv("AGENT_EXPERIMENTER_BASE_URL", "http://127.0.0.1:1234/v1"))
    cli.add_argument("--suite", choices=SUITES, default="final")
    cli.add_argument("--case", action="append", help="limit to one or more case IDs")
    cli.add_argument("--variant", choices=(*STUDY_VARIANTS, *ABLATIONS), action="append")
    cli.add_argument("--seed", action="append", type=int, dest="seeds")
    cli.add_argument("--jobs", type=int, default=1, help="parallel episodes on one model")
    cli.add_argument("--output", type=Path, help="directory to create or resume with exactly the same configuration")
    args = cli.parse_args()
    if args.jobs < 1:
        cli.error("--jobs must be positive")
    args.seeds = list(dict.fromkeys(args.seeds or DEFAULT_SEEDS))
    fixtures, defaults, _ = SUITES[args.suite]
    rubric = fixtures/"rubric.json"
    cases = load(rubric)
    if args.case:
        if unknown := set(args.case) - {case["id"] for case in cases}:
            cli.error(f"unknown cases for {args.suite}: {', '.join(sorted(unknown))}")
        cases = [case for case in cases if case["id"] in args.case]
    variants = list(dict.fromkeys(args.variant or defaults))
    names = {case[k] for case in cases for k in ("data", "brief")} | {rubric.name}
    sources = ("study_matrix", "open_study", "objective", "study_analysis", "open_report", "revised",
               "sandbox", "analysis_contract", "open_data", "study_replay", "frozen", "studies", "contracts", "research")
    manifest = dict(model=args.model, suite=args.suite, seeds=args.seeds, variants=variants, jobs=args.jobs,
                    cases=[case["id"] for case in cases],
                    inputs={name: sha256(fixtures/name) for name in sorted(names)},
                    source={name: sha256(Path(__file__).with_name(name+".py")) for name in sources})
    folder = args.output or Path(tempfile.mkdtemp(dir=ROOT/"results", prefix="study_final_"))
    folder.mkdir(parents=True, exist_ok=True)
    file = folder/"matrix.json"
    if file.exists():
        if load(file) != manifest:
            cli.error("existing output has a different matrix, fixture files or source")
    elif any(folder.iterdir()):
        cli.error("existing output has no matrix manifest")
    else:
        dump(file, manifest)
    print(folder, flush=True)
    jobs = []
    for seed in args.seeds:
        for case in cases:
            task = folder/str(seed)/case["id"]
            task.mkdir(parents=True, exist_ok=True)
            episode_args = SimpleNamespace(model=args.model, seed=seed, base_url=args.base_url)
            jobs.extend((fixtures, episode_args, case, variant, task/variant) for variant in variants)
    rows = []
    with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context("fork")) as executor:
        futures = [executor.submit(run_episode, *job) for job in jobs]
        for future in futures:
            row = future.result()
            rows.append(row)
            write_report(folder, manifest, rows)
            print(row["seed"], row["case"], row["variant"], row["status"], "rubric", row["rubric_ok"], flush=True)
    print(folder/"comparison.md", flush=True)


if __name__ == "__main__":
    main()
