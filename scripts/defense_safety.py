"""Reproduce the local guard checks used in the defense report."""
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from agent_experimenter.frozen import ROOT
from agent_experimenter.open_data import verify
from agent_experimenter.open_study import dump, run
from agent_experimenter.sandbox import run_code

out = ROOT / "results/defense_security"
out.mkdir(exist_ok=True)
cases = (
    ("allowed_worker", 'print(\'{"units":{"site":[1,1]}}\')', 8, None),
    ("denied_import", 'import collections\nprint(\'{"units":{}}\')', 8, "import_denied:collections"),
    ("incomplete_output", 'print(\'{"scores":{}}\')', 8, "invalid_experiment_log_schema"),
    ("wall_timeout", 'print(sum(range(100_000_000)))', 0.1, "timeout"),
)
checks = []
for name, code, timeout, expected in cases:
    result = run_code(code, {}, timeout_s=timeout, required_fields={"units"})
    checks.append(dict(check=name, expected=expected, observed=result.validation_error,
                       seconds=result.duration_s, peak_rss_bytes=result.runner_peak_memory_bytes,
                       passed=result.validation_error == expected and result.ok == (expected is None)))

try:
    verify({"site": [.25, .75]}, {"site": [.25, .5]})
except ValueError as exc:
    checks.append(dict(check="numeric_validation", observed=str(exc), passed=True))
else:
    checks.append(dict(check="numeric_validation", observed=None, passed=False))

target = out/"missing_truth"
if not target.exists():
    fixtures = ROOT/"benchmark/open_pilot"
    with patch("agent_experimenter.open_study.ask", side_effect=AssertionError("unexpected model call")):
        trace = run(SimpleNamespace(model="offline_guard", seed=9517), fixtures/"unlabelled.csv",
                    fixtures/"unlabelled.json", "mas_review", target)
else:
    trace = json.loads((target/"trace.json").read_text())
checks.append(dict(check="missing_ground_truth", observed=trace["status"], reason=trace.get("reason"),
                   calls=len(trace["calls"]), passed=trace["status"]=="insufficient_data"
                   and not trace["calls"] and not (target/"log.json").exists()))
dump(out/"checks.json", checks)
print(out/"checks.json")
for check in checks:
    print(check["check"], check.get("observed"), check["passed"])
raise SystemExit(0 if all(check["passed"] for check in checks) else 1)
