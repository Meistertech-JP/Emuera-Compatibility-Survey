"""Verify the supplemental 3.6 observations independently of the UI."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import release_followup as followup
import release_history as history
from export_regression import encode


def read(path):
    return (ROOT / path).read_bytes()


class Followup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = json.loads(read(history.INVENTORY_INDEX))
        candidates = [json.loads(read(entry["path"]))
                        for entry in cls.index["release_histories"].values()
                        if "version-comparison-3.6.0/" in entry["path"]]
        cls.summary, = [item for item in candidates if item["review"] == "review-01"]
        with ZipFile(BytesIO(read(cls.summary["archive"]["path"]))) as bundle:
            cls.payload = {key: bundle.read(key) for key in bundle.namelist()}

    def replay(self, override=None):
        members = {**self.payload, **(override or {})}
        return followup.replay_scope(read, self.index, self.summary, members.__getitem__, ROOT)

    def test_retention_is_explicit(self):
        main = self.replay()
        self.assertEqual(followup.totals(main), self.summary["main"]["effective"])
        self.assertEqual(len(main), 2898)
        self.assertEqual(main["TWAITZERO01"]["effective"]["Lpp"]["basis"], "retained-v350")
        for env in followup.PLATFORMS:
            self.assertEqual(sum(env in item["followups"] for item in main.values()), 10)
        self.assertEqual(sum(row["effective"]["Wcp"]["basis"] == "terminal-v24"
                             for row in main.values()), 8)

    def test_version_agreement_does_not_create_native_evidence(self):
        data = [json.loads(line) for line in self.payload["terminal.jsonl"].splitlines()]
        row = next(r for r in data if r["p3_vs_native"] == "unverified")
        row["p3_vs_native"] = "matched_scoped"
        for item in row["conditions"]:
            item["native_outcome"] = "matched_scoped"
        with self.assertRaises(ValueError):
            self.replay({"terminal.jsonl": b"\n".join(map(encode, data))})

    def test_rejects_wrong_engine_and_missing_or_duplicated_inputs(self):
        rows = [json.loads(line) for line in self.payload["tk/Lcp.jsonl"].splitlines()]
        bad = deepcopy(rows)
        bad[0]["facts"]["engine_sha256"] = "0" * 64
        for sample in (rows[1:], rows + rows[:1], bad):
            with self.assertRaises(ValueError):
                self.replay({"tk/Lcp.jsonl": b"\n".join(map(encode, sample))})

    def test_terminal_log_mutation(self):
        name = next(k for k in self.payload if k.startswith("streams/"))
        with self.assertRaises(ValueError):
            self.replay({name: b"changed"})
