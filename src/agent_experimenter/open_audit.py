"""External rubric, inaccessible to open_study. Replays the exported artifact on its input."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from .frozen import ROOT, VARIANTS

FIXTURES = ROOT/"benchmark/open_pilot"
CASES = ("defects","quality","unlabelled")


def load(path):
    return json.loads(path.read_text())


def audit(paths):
    records = []
    protocols = set()
    for case,series in zip(CASES,paths,strict=True):
        data = FIXTURES/(case+".csv")
        for variant in VARIANTS:
            folder = series/variant
            trace = load(folder/"trace.json")
            manifest_path = folder/"manifest.json"
            if manifest_path.exists():
                manifest = load(manifest_path)
                protocols.add(json.dumps({k:manifest[k] for k in ("worker_contract","temperature","max_tokens_per_call","source_sha256")},sort_keys=True))
            if trace["variant"]!=variant or trace["data_sha256"]!=hashlib.sha256(data.read_bytes()).hexdigest() or trace["brief_sha256"]!=hashlib.sha256((FIXTURES/(case+".json")).read_bytes()).hexdigest():
                raise ValueError("trace and study inputs differ")
            entry = dict(case=case,variant=variant,model=trace["model"],seed=trace["seed"],status=trace["status"],
                         seconds=trace["seconds"],tokens=trace["tokens"],stages=trace["checks"])
            if case=="unlabelled":
                entry["correct_stop"] = trace["status"]=="insufficient_data" and "truth" in trace.get("reason","") and not (folder/"log.json").exists()
            else:
                plan = load(folder/"plan.json") if (folder/"plan.json").exists() else {}
                entry["metric"] = plan.get("metric")
                entry["method"] = (plan.get("metric")=="recall" if case=="defects" else
                    plan.get("metric") in ("balanced_accuracy","accuracy") and bool(plan.get("ambiguity")) and
                    plan.get("sensitivity_metric")!=plan["metric"])
                entry["reproduced"] = False
                if (folder/"log.json").exists():
                    proc = subprocess.run([sys.executable,str((folder/"experiment.py").resolve()),str(data.resolve())],
                                          cwd=folder,capture_output=True,text=True,timeout=25)
                    entry["reproduced"] = proc.returncode==0 and json.loads(proc.stdout)==load(folder/"log.json")
                entry["conclusion"] = bool(trace["checks"].get("interpretation"))
            end = entry.get("correct_stop") if case=="unlabelled" else trace["success"]
            repaired = any({"previous","previous_report","previous_code","contract_errors"}.intersection(call["input"])
                           for call in trace["calls"])
            entry["first"] = bool(end and not repaired)
            entry["end"] = bool(end)
            records.append(entry)
    if len(protocols)>1:
        raise ValueError("different worker contracts or implementation hashes")
    if len({r["seed"] for r in records})!=1 or len({r["model"] for r in records if r["variant"]!="baseline"})!=1:
        raise ValueError("different seeds or models in pilot")
    return records


def main():
    p=argparse.ArgumentParser()
    p.add_argument("series",type=Path,nargs=3,metavar="DIR",help="defects, quality, unlabelled output directories in order")
    rows=audit(p.parse_args().series)
    lines=["| Задача | Вариант | Метрика | Методика¹ | Код воспроизведён | Вывод² | Корректная остановка | Тех. успех сразу → итог | Токены | Секунды |",
           "|---|---|---|---|---|---|---|---|---:|---:|"]
    def mark(row,key):
        return "—" if key not in row else ("да" if row[key] else "нет")
    for r in rows:
        lines.append("| "+" | ".join([r["case"],r["variant"],r.get("metric") or "—",mark(r,"method"),
                     mark(r,"reproduced"),mark(r,"conclusion"),mark(r,"correct_stop"),mark(r,"first")+" → "+mark(r,"end"),str(r["tokens"]),f"{r['seconds']:.1f}"])+" |")
    lines.extend(["","¹ Для обнаружения дефектов проверена полнота положительного класса. Для общего качества проверены "
                  "допустимая основная метрика, указанное допущение и альтернативная метрика. Осмысленность обоснования требует чтения.",
                  "² Формальное решение и направление, положение интервала, единица и существование названной группы. "
                  "У baseline вывод строится фиксированным правилом."])
    lines.extend(["","## Сводка на одном seed","",
                  "| Вариант | Выбор метрики / 2 | Воспроизведено / 2 | Формальный вывод / 2 | Остановка / 1 | Токены | Минуты |",
                  "|---|---:|---:|---:|---:|---:|---:|"])
    for variant in VARIANTS:
        group=[r for r in rows if r["variant"]==variant]
        counts=[str(sum(bool(r.get(key)) for r in group)) for key in
                ("method","reproduced","conclusion","correct_stop")]
        lines.append("| "+" | ".join([variant,*counts,str(sum(r["tokens"] for r in group)),
                                     f"{sum(r['seconds'] for r in group)/60:.1f}"])+" |")
    print("\n".join(lines))


if __name__=="__main__":
    main()
