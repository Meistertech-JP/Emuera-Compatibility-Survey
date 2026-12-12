"""Read-only tests for the P6 join. No zipapp, GUI or product regression runs."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import replay_350_evidence as evidence
from replay_350_routes import LOGS


class Replay350(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        host = {"win32": "windows", "linux": "linux"}.get(sys.platform)
        if not host:
            raise unittest.SkipTest("P6 has Windows and Linux receipts")
        cls.host = host
        cls.suites = evidence.baseline(host)

    def test_join_and_boundaries(self):
        main = self.suites["main"].records
        all_rows = evidence.followups(self.host, main, set(main))
        self.assertEqual(len(all_rows), 803)
        self.assertEqual(sum("fixed_222" in r for r in all_rows), 222)
        self.assertEqual(sum("review_684" in r for r in all_rows), 684)
        self.assertEqual(sum("gui_condition_key" in r for r in all_rows), 42)
        self.assertEqual(sum(r["terminal_unverified"] for r in all_rows), 354)
        self.assertEqual(sum(r.get("review_684", {}).get("result") == "environment_difference"
                             for r in all_rows), 10)
        self.assertEqual(Counter(r["route"] for r in all_rows if r["route"] in LOGS),
                         {"observer_log": 44, "before_input": 18, "quit_log": 14})
        selected = {"OPISOLATED263_type-unary-uncalled"}
        row, = evidence.followups(self.host, main, selected)
        self.assertIn("OPRETRY267_type-unary-uncalled", selected)
        self.assertEqual(row["route"], "called_operator")
        self.assertTrue(row["terminal_unverified"])

    def test_missing_or_changed_side_effect(self):
        before = {"termination": "exit", "exit_code": 1, "streams": {"selected_state": {"sha256": "a"}}}
        self.assertEqual(evidence.stream_delta(before, dict(before, streams={})), ["selected_state"])
        self.assertEqual(evidence.stream_delta(before, dict(before, exit_code=0)), ["exit_code"])

    def test_raw_drift_is_not_a_native_failure(self):
        suite = self.suites["supplemental"]
        cid = "SUP_PP_CONDITIONAL_ELSEIF_OFF_ANALYSIS_20261115"
        saved = suite.records[cid]
        current = deepcopy(saved)
        condition, = current["conditions"]
        condition["candidate_run"]["streams"]["analysis_log"]["sha256"] = "0" * 64
        summary = dict(engine_sha256="candidate", native_sha256=evidence.NATIVE_SHA256,
                       mode="compatibility", outcomes={"matched_scoped": 1}, replay_inputs=dict(
                           suite="supplemental", candidate_capture="executed", comparison_host={"os": sys.platform},
                           candidate_adapter="builtin-pyemuera", expectations_sha256=suite.source["expectations_sha256"],
                           conditions_sha256=evidence.identity({cid: evidence.keys(saved)})))
        with patch.object(evidence, "read_rows", return_value={cid: current}), patch.object(evidence, "write_rows"):
            result = suite.compare(Path("."), {cid}, "candidate", summary, 0)
            self.assertEqual(result["native_alerts"], [])
            self.assertEqual(result["version_changes"], [cid])
            self.assertEqual(result["raw_changes_with_same_analysis_checks"], [cid])
            condition["condition_key"] = "wrong"
            with self.assertRaises(ValueError):
                suite.compare(Path("."), {cid}, "candidate", summary, 0)
            with self.assertRaises(ValueError):
                suite.compare(Path("."), set(), "candidate", summary, 0)


if __name__ == "__main__":
    unittest.main()
