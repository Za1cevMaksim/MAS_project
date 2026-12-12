import unittest

from agent_experimenter.analysis_contract import errors, evidence


class AnalysisContractTests(unittest.TestCase):
    def test_p_value_and_bootstrap_interval_checked_separately(self):
        log = dict(p=.0655,alpha=.05,effect=.0844,ci95=[.0011,.1647],measurement_unit="fraction")
        answer = dict(decision="reject",direction="unclear",ci_position="includes_zero",
                      interpretation="Effect +0.0844 fraction.",measurement_unit="fraction")
        self.assertFalse(evidence(log)["test_rejects_h0"])
        self.assertFalse(evidence(log)["interval_contains_zero"])
        self.assertEqual(len(errors(answer,log)),2)
        self.assertEqual(errors(answer|dict(decision="insufficient",ci_position="excludes_zero"),log),[])

    def test_false_positive_rate_increase_is_worse_and_named_scores_are_bound(self):
        from agent_experimenter.study_analysis import interpret

        log = dict(effect=.20, p=.01, alpha=.05, ci95=[.10, .30], metric_preference="lower",
                   measurement_unit="fraction", unit_scores={"site A": [.1, .3], "site B": [.4, .45]},
                   profile={"excluded_incomplete": 0, "groups": {"site A": {"n": 20}, "site B": {"n": 25}}})

        def choose(role, prompt, payload, schema):
            self.assertNotIn("incomplete_pairs", schema["properties"]["limitation_id"]["enum"])
            return dict(recommendation_id="investigate_regression", limitation_id="few_groups")

        report = interpret(log, choose)
        self.assertEqual(report["direction"], "higher")
        self.assertEqual(report["decision"], "reject")
        self.assertIn("ухудшение", report["interpretation"])
        self.assertEqual(report["evidence_group"], "site A")
        self.assertEqual(report["group_evidence"]["baseline"], .1)
        self.assertEqual(report["group_evidence"]["candidate"], .3)
