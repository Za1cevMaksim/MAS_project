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
