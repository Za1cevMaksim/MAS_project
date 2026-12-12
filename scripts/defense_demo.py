"""Show a recorded agent decision and verify its exported calculation offline."""
import csv
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
summary = json.loads((root/"results/defense_summary.json").read_text())
example = summary["example"]
episode = root/example["path"]
data = root/example["data"]
brief = json.loads((episode/"brief.json").read_text())
plan = json.loads((episode/"plan.json").read_text())
print("Вход:", brief["observation"], flush=True)
with data.open(encoding="utf-8", newline="") as stream:
    first = next(csv.DictReader(stream))
print("Первая строка:", {column: first[column] for column in brief["columns"].values()}, flush=True)
print("Решение методолога:", plan["research_objective"]["primary_evidence"], flush=True)
print("Метрика:", plan["metric"], "Агрегация:", plan["group_weight"], flush=True)
result = subprocess.run([sys.executable, str(episode/"experiment.py"), str(data)], check=True,
                        cwd=episode, capture_output=True)
if result.stdout != (episode/"log.json").read_bytes():
    raise SystemExit("ERROR: replay differs from saved log")
log = json.loads(result.stdout)
print(f"Парных групп: {len(log['unit_scores'])}. Полных пар: {log['profile']['complete_pairs']}.")
print(f"MAE baseline: {log['overall'][0]:.4f}, MAE кандидата: {log['overall'][1]:.4f} {log['measurement_unit']}.")
print(f"Кандидат минус baseline: {log['effect']:+.4f}, 95% CI={log['ci95']}, p={log['p']:.6g}.")
print("Группы с необычной разностью по IQR:", ", ".join(log["iqr_flagged_units"]) or "—")
print("OK: численный лог воспроизведён побайтно.")
