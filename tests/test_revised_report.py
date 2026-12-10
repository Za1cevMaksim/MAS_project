import json
import tempfile
import unittest
from pathlib import Path

from agent_experimenter.revised_report import report


class RevisedReportTests(unittest.TestCase):
    def test_incomplete_or_different_protocol_cannot_be_compared(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = (Path(tmp)/name for name in ("first","second"))
            meta = dict(protocol=6,model="Q",cases=["inspection"],variants=["mas_review"],seed_start=17,
                        repeats=1,review_tool=True)
            row = dict(case="inspection",variant="mas_review",seed=17,checks={},success=False,calls=[],
                       seconds=1,tokens=15)
            for path in (first, second):
                path.mkdir()
                (path/"runs.jsonl").write_text(json.dumps(row)+"\n")
                (path/"manifest.json").write_text(json.dumps(meta))
            self.assertIn("0/1",report([first]))
            (second/"manifest.json").write_text(json.dumps(meta | {"review_tool":False,"model":"G"}))
            with self.assertRaisesRegex(ValueError,"identical"):
                report([first,second])
            (first/"runs.jsonl").write_text("")
            with self.assertRaisesRegex(ValueError,"incomplete"):
                report([first])
