from __future__ import annotations

import json
import unittest
from pathlib import Path

from agent_experimenter.backends import DemoBackend, methodology_for
from agent_experimenter.audit import metric_semantically_valid, normalize_test_type
from agent_experimenter.sandbox import run_code, static_check
from agent_experimenter.stat_code import build_experiment_code
from agent_experimenter.variants import run_baseline, run_mas, run_single
from agent_experimenter.contracts import ModelCallError, ModelReply, Usage, validate_experiment_log
from agent_experimenter.benchmark import experiment_input, public_task
from agent_experimenter.reporting import paired_sign_test, summarize, wilson_interval


ROOT = Path(__file__).resolve().parents[1]


class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = json.loads((ROOT / "benchmark" / "tasks.json").read_text(encoding="utf-8"))

    def test_generated_template_passes_static_check(self):
        self.assertEqual(static_check(build_experiment_code()), [])

    def test_sandbox_rejects_dangerous_import(self):
        self.assertIn("import_denied:os", static_check("import os\nprint('{}')"))

    def test_template_runs_for_all_tasks(self):
        for task in self.tasks:
            with self.subTest(task=task["id"]):
                methodology = methodology_for(task)
                result = run_code(build_experiment_code(), experiment_input(task, methodology, 20261022))
                self.assertTrue(result.ok, result.validation_error or result.stderr)
                self.assertEqual(validate_experiment_log(result.parsed), [])
                self.assertGreater(result.parsed["runner_runtime_s"], 0)
                self.assertGreater(result.parsed["runner_peak_memory_bytes"], 0)

    def test_gold_labels_are_hidden_from_agents(self):
        for task in self.tasks:
            visible = public_task(task)
            self.assertFalse(any(key.startswith("expected_") for key in visible))
            self.assertNotIn("expect_anomaly", visible)

    def test_zero_runtime_and_memory_are_rejected(self):
        log = {
            "test_type": "permutation_independent",
            "estimate_b_minus_a": 1.0,
            "p_value": 0.01,
            "anomalies": [],
            "sensitivity_estimate_b_minus_a": 1.0,
            "sensitivity_p_value": 0.01,
            "bootstrap_ci_low": 0.5,
            "bootstrap_ci_high": 1.5,
            "runner_runtime_s": 0.0,
            "runner_peak_memory_bytes": 0,
        }
        errors = validate_experiment_log(log)
        self.assertIn("experiment_log_invalid:runner_runtime_s_nonpositive", errors)
        self.assertIn("experiment_log_invalid:runner_peak_memory_bytes_nonpositive", errors)

    def test_repair_receives_previous_code_and_diagnostics(self):
        class RepairBackend(DemoBackend):
            def __init__(self):
                self.repair_payload = None

            def call(self, role, payload, schema):
                if role == "single_plan":
                    data = super().call(role, payload, schema).data
                    data["code"] = "this is not python"
                    return ModelReply(data, Usage(), 0.0)
                if role == "single_repair":
                    self.repair_payload = payload
                return super().call(role, payload, schema)

        backend = RepairBackend()
        record = run_single(self.tasks[0], backend)
        self.assertTrue(record.final_success, record.failures)
        self.assertEqual(record.attempts, 2)
        self.assertEqual(len(record.attempt_history), 2)
        self.assertEqual(backend.repair_payload["code"], "this is not python")
        self.assertIn("validation_error", backend.repair_payload["error"])

    def test_model_json_error_preserves_usage(self):
        class BrokenBackend:
            name = "broken"
            model = "fake"

            def call(self, role, payload, schema):
                raise ModelCallError("truncated", Usage(11, 22, 33), 0.5, "{", role)

        with self.assertRaises(ModelCallError) as captured:
            run_single(self.tasks[0], BrokenBackend())
        self.assertEqual(captured.exception.usage.total_tokens, 33)
        self.assertEqual(captured.exception.role, "single_plan")

    def test_summary_counts_every_failed_attempt(self):
        record = run_single(self.tasks[0], DemoBackend()).to_dict()
        record["variant"] = "single"
        record["final_success"] = False
        record["attempt_history"] = [{"ok": False}, {"ok": False}]
        record["attempts"] = 2
        row = summarize([record])[0]
        self.assertEqual(row["failed_attempts"], 2)

    def test_benchmark_covers_multiple_study_designs(self):
        designs = {task["study_design"] for task in self.tasks}
        self.assertEqual(designs, {"independent_continuous", "paired_continuous", "independent_binary"})

    def test_outlier_does_not_automatically_veto_a_real_effect(self):
        task = next(item for item in self.tasks if item["id"] == "outlier_with_real_effect")
        record = run_baseline(task)
        self.assertTrue(record.analysis["anomaly_detected"])
        self.assertEqual(record.analysis["conclusion"], "reject_h0")
        self.assertTrue(record.final_success, record.failures)

    def test_wilson_interval_contains_observed_rate(self):
        low, high = wilson_interval(4, 5)
        self.assertLessEqual(low, 0.8)
        self.assertGreaterEqual(high, 0.8)

    def test_paired_sign_test_aligns_task_and_repeat(self):
        records = [
            {"task_id": "a", "repeat_index": 1, "variant": "single", "final_success": True},
            {"task_id": "a", "repeat_index": 1, "variant": "mas", "final_success": False},
            {"task_id": "a", "repeat_index": 2, "variant": "single", "final_success": False},
            {"task_id": "a", "repeat_index": 2, "variant": "mas", "final_success": True},
            {"task_id": "b", "repeat_index": 1, "variant": "single", "final_success": True},
            {"task_id": "b", "repeat_index": 1, "variant": "mas", "final_success": True},
        ]
        result = paired_sign_test(records)
        self.assertEqual(result["pairs"], 3)
        self.assertEqual(result["single_wins"], 1)
        self.assertEqual(result["mas_wins"], 1)
        self.assertEqual(result["ties"], 1)
        self.assertEqual(result["p_value"], 1.0)

    def test_audit_normalizes_semantic_test_aliases(self):
        self.assertEqual(normalize_test_type("sign-flip permutation_paired"), "permutation_paired")
        self.assertEqual(normalize_test_type("independent_binary"), "permutation_binary")
        self.assertEqual(normalize_test_type("permutation_independent"), "permutation_independent")

    def test_audit_accepts_human_readable_primary_metric(self):
        binary = next(task for task in self.tasks if task["measurement_scale"] == "binary")
        continuous = next(task for task in self.tasks if task["measurement_scale"] == "continuous")
        self.assertTrue(metric_semantically_valid(binary, "Conversion Rate (CR)"))
        self.assertTrue(metric_semantically_valid(continuous, "Средняя разница времени"))

    def test_all_demo_variants_succeed(self):
        backend = DemoBackend()
        for task in self.tasks:
            for runner in (run_baseline, lambda value: run_single(value, backend), lambda value: run_mas(value, backend)):
                with self.subTest(task=task["id"], runner=str(runner)):
                    record = runner(task)
                    self.assertTrue(record.final_success, record.failures)
                    self.assertTrue(record.attempt_history)
                    self.assertEqual(record.methodology_quality_score, 1.0)


if __name__ == "__main__":
    unittest.main()
