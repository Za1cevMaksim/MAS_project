from __future__ import annotations

import ast
import json
import resource
import subprocess
import sys
import tempfile
import time
import os
from pathlib import Path
from typing import Any

from .contracts import ExecutionResult


ALLOWED_IMPORTS = {"json", "math", "random", "statistics", "sys"}
DENIED_CALLS = {"eval", "exec", "compile", "open", "input", "__import__"}


def static_check(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [f"syntax_error:{exc.msg}:line_{exc.lineno}"]
    errors: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in ALLOWED_IMPORTS:
                    errors.append(f"import_denied:{alias.name}")
        elif isinstance(node, ast.ImportFrom):
            module = (node.module or "").split(".")[0]
            if module not in ALLOWED_IMPORTS:
                errors.append(f"import_denied:{node.module}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in DENIED_CALLS:
            errors.append(f"call_denied:{node.func.id}")
    return sorted(set(errors))


def _limit_process() -> None:
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_FSIZE, (2 * 1024 * 1024, 2 * 1024 * 1024))


def run_code(code: str, task: dict[str, Any], timeout_s: float = 8.0, *, required_fields=None) -> ExecutionResult:
    static_errors = static_check(code)
    if static_errors:
        return ExecutionResult(False, -1, "", "", 0.0, None, ";".join(static_errors))
    started = time.perf_counter()
    runner_peak_memory_bytes = 0
    with tempfile.TemporaryDirectory(prefix="agent-experimenter-") as tmp:
        script = Path(tmp) / "experiment.py"
        metrics = Path(tmp) / "runner_metrics.txt"
        script.write_text(code, encoding="utf-8")
        try:
            proc = subprocess.run(
                [
                    "/usr/bin/time", "-f", "%M", "-o", str(metrics),
                    sys.executable, "-I", str(script),
                ],
                input=json.dumps(task, ensure_ascii=False),
                text=True,
                capture_output=True,
                timeout=timeout_s,
                preexec_fn=_limit_process,
                cwd=tmp,
                env={"PATH": os.defpath, "LANG": "C.UTF-8"},
            )
        except subprocess.TimeoutExpired as exc:
            return ExecutionResult(False, -1, exc.stdout or "", exc.stderr or "", time.perf_counter() - started, None, "timeout")
        try:
            runner_peak_memory_bytes = int(metrics.read_text(encoding="utf-8").strip()) * 1024
        except (FileNotFoundError, ValueError):
            runner_peak_memory_bytes = 0
    duration = time.perf_counter() - started
    parsed = None
    validation_error = None
    if proc.returncode == 0:
        try:
            lines = [line for line in proc.stdout.splitlines() if line.strip()]
            parsed = json.loads(lines[-1]) if lines else None
            required = {
                "test_type", "estimate_b_minus_a", "p_value", "anomalies",
                "sensitivity_estimate_b_minus_a", "sensitivity_p_value",
                "bootstrap_ci_low", "bootstrap_ci_high", "alpha",
            }
            if required_fields is not None:
                required = set(required_fields)
            if not isinstance(parsed, dict) or not required.issubset(parsed):
                validation_error = "invalid_experiment_log_schema"
            else:
                parsed["runner_runtime_s"] = duration
                parsed["runner_peak_memory_bytes"] = runner_peak_memory_bytes
        except (json.JSONDecodeError, TypeError):
            validation_error = "invalid_json_output"
    else:
        validation_error = f"nonzero_exit:{proc.returncode}"
    return ExecutionResult(
        ok=proc.returncode == 0 and validation_error is None,
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        duration_s=duration,
        parsed=parsed,
        validation_error=validation_error,
        runner_peak_memory_bytes=runner_peak_memory_bytes,
    )
