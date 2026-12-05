"""Bind only the preserved Native observations for the review-05 syntax suite."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "harness" / "playlists"))
from native_expectations import identity, load


class SyntaxReview05ExpectationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = [json.loads(line) for line in (ROOT / "cases/syntax.jsonl").read_text(
            encoding="utf-8").splitlines()]
        cls.rows = {row["id"]: row for row in (json.loads(line) for line in (
            ROOT / "cases/native-expectations/syntax.jsonl").read_text(
                encoding="utf-8").splitlines())}
        cls.conditions = {(case["id"], identity(case["fixture"])) for case in cls.cases}
        cls.contracts = load(ROOT, "syntax", cls.conditions)

    def test_all_114_syntax_conditions_load_against_their_saved_evidence(self):
        self.assertEqual(len(self.cases), 114)
        self.assertEqual(set(self.rows), {case["id"] for case in self.cases})
        self.assertEqual(len(self.contracts), 114)
        self.assertTrue(all(key[0] in self.rows for key in self.contracts))

    def test_saved_standard_stop_messages_are_bound_without_clearing_other_gaps(self):
        reasons = [(case, check) for case, row in self.rows.items()
                   for check in row["checks"] if check["kind"] == "stop_reason"]
        self.assertEqual(len(reasons), 71)
        self.assertFalse(any("diagnostic_semantics_not_bound" in row["missing"]
                             for row in self.rows.values() if any(
                                 check["kind"] == "stop_reason" for check in row["checks"])))
        self.assertTrue(all(self.contracts[(case, identity(next(
            entry["fixture"] for entry in self.cases if entry["id"] == case)))]["checks"]
                            for case, _ in reasons))

    def test_finite_output_and_reobserved_conditions_remain_explicit(self):
        alias = self.rows["GNB_ALIASES_SIGNS_NORMAL"]
        self.assertEqual(len(alias["checks"]), 37)
        self.assertTrue(any(check["kind"] == "wrapped_output_line" for check in alias["checks"]))
        for case in ("GNB_BIN_MINUS", "GNB_HEX_MINUS"):
            key = (case, self.rows[case]["condition_key"])
            checks = self.contracts[key]["checks"]
            self.assertEqual(checks[1]["value"], ["main.erb", 9])
            self.assertIn("マイナス記号", checks[2]["value"])
        debug = self.rows["GRAMMAR_SW_20261116_SW_COMMENT_DEBUG_ON"]
        self.assertEqual(len(debug["checks"]), 9)
        equals = self.rows["GMF_LEX_LONE_EQUALS"]
        self.assertEqual(len(equals["checks"]), 3)
        self.assertEqual(equals["missing"], [])
        for case in ("COLON_NORMAL_NO_NO", "COLON_NORMAL_COMPAT_RAND_YES",
                     "COLON_RAND_ZERO_COMPAT_YES"):
            self.assertIn("自然終了", self.rows[case]["scope_ja"])

    def test_native_erh_rejections_remain_bound_to_warning_and_abort_evidence(self):
        cases = {case for case, row in self.rows.items()
                 if any(check["kind"] == "erh_load_rejection" for check in row["checks"])}
        self.assertEqual(cases, {"GRAMMAR_SW_20261116_SW_ERH_FUNCTION",
                                 "GRAMMAR_RESIDUAL_20261116_ERH_FUNCTIONS"})
        for case in cases:
            self.assertEqual(self.contracts[(case, identity(next(
                entry["fixture"] for entry in self.cases if entry["id"] == case)))]["checks"][0]["kind"],
                             "erh_load_rejection")


if __name__ == "__main__":
    unittest.main()
