"""Keep the measured regression separate from the documentation rebuild."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import release_history as history


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.index = json.loads((ROOT / history.INVENTORY_INDEX).read_bytes())
        self.data = json.loads((ROOT / "cases/regression-inventories/3.6.0-publication.json").read_bytes())
        self.source = self.data["inherited_from"]
        self.summary = json.loads((ROOT / self.index["release_histories"][self.source]["path"]).read_bytes())
        self.measured = history._bound_inventory(self.read, self.index, self.summary["measurement"], "3.6.0")

    @staticmethod
    def read(path):
        return (ROOT / path).read_bytes()

    def resolve(self):
        return history._publication(self.read, self.index, self.source, self.summary, self.measured)

    def test_public_and_measured_builds(self):
        release = self.resolve()
        self.assertEqual(release["survey_version"], "1.4.0")
        self.assertEqual(len(self.measured["test_ids"]), 4461)
        self.assertEqual(self.summary["review"], "review-03")
        self.assertEqual(release["formal_engine"], release["display_input_engine"])
        self.assertNotEqual(release["formal_engine"], release["pyz_sha256"])
        self.assertNotEqual(self.source, release["source_zip_sha256"])

    def test_different_review_rejected(self):
        self.summary["review"] = "review-02"
        with self.assertRaises(ValueError):
            self.resolve()

    def test_changed_ids_rejected(self):
        self.measured["test_ids"].pop()
        with self.assertRaises(ValueError):
            self.resolve()

    def test_executable_changes_are_not_documents(self):
        for name in ["pyemuera/runtime.py", "tests/test_display_patch_encoding.py", "docs/other.md"]:
            self.assertFalse(history._publication_document(name, "3.6.0"))
        self.assertFalse(history._publication_document("docs/validation.md", "3.5.0"))
        self.assertTrue(history._publication_document("docs/validation.md", "3.6.0"))
