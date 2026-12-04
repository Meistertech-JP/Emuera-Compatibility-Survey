"""Exercise the public registration model with isolated synthetic evidence."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/survey_browser"))
from compatibility_records import load, RECORDS, selected_value


def records(root):
    rows = []

    def row(kind, identity, **data):
        rows.append({"kind": kind, "id": identity, **data})

    def asset(identity, role, content):
        path = f"evidence/structure-test/{identity}.txt"
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)
        row("artifact", identity, path=path, sha256=sha256(content).hexdigest(), bytes=len(content),
            condition_id="test-print-condition", role=role, provenance="Synthetic structural test")

    b = {"ja": "登録経路の試験", "en": "Registration route test"}
    row("case", "STRUCTURE-TEST", targets=[["command_or_syntax", "PRINT"]], requirement_ids=["REQ0006"],
        condition_id="test-print-condition", purpose=b, expected_channels=["stdout"])
    asset("test-fixture", "erb", b"synthetic test fixture")
    asset("test-native", "stdout", b" \n")
    asset("test-new-engine", "stdout", b"\n")
    for engine, evidence, value, side in (("a" * 64, "test-native", " \n", "baseline"),
                                          ("b" * 64, "test-new-engine", "\n", "future")):
        row("run", f"run-{side}", case_id="STRUCTURE-TEST", engine_sha256=engine,
            condition_id="test-print-condition", fixture=["test-fixture"], evidence=[evidence],
            execution={"environment": "synthetic", "outcome": "completed", "record_id": side})
        row("observation", f"observed-{side}", run_id=f"run-{side}", channel="stdout", status="observed",
            value=value, evidence=[evidence], scope=b)
    row("comparison", "compare-exact", observations=["observed-baseline", "observed-future"],
        requirement_ids=["REQ0006"], rule="exact", verdict="different", scope=b)
    return rows


def write_rows(path, rows):
    path.write_text("".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in rows),
                    encoding="utf-8", newline="\n")


class RecordsTests(unittest.TestCase):
    def test_json_pointer_rejects_python_index_aliases(self):
        capture = b"[3,9]"
        self.assertEqual(selected_value(capture, {"pointer": "/1"}), 9)
        self.assertEqual(selected_value(capture, {"pointer": ""}), [3, 9])
        self.assertEqual(selected_value(b'{"a/b":3}', {"pointer": "/a~1b"}), 3)
        for pointer in ("/-1", "/+1", "/01", "/\u0661", "/~2", "/2"):
            with self.subTest(pointer=pointer), self.assertRaisesRegex(ValueError, "JSON"):
                selected_value(capture, {"pointer": pointer})

    def test_valid_and_invalid_registrations(self):
        # The temporary root contains only the required canonical records.
        with TemporaryDirectory(dir=Path.cwd()) as folder:
            root = Path(folder)
            (root / "cases").mkdir()
            (root / "compatibility").mkdir()
            write_rows(root / "cases/targets.jsonl", [{"k": "command_or_syntax", "n": "PRINT"}])
            write_rows(root / "cases/requirements.jsonl", [
                {"target": ["command_or_syntax", "PRINT"], "requirement": {"i": "REQ0006"}},
                {"target": ["command_or_syntax", "PRINT"], "requirement": {"i": "REQ0007"}}])
            write_rows(root / "cases/cases.jsonl", [{"case_id": "existing"}, {"case_id": "another"}])
            (root / "compatibility/engines.json").write_text(json.dumps({"engines": [
                {"engine": "Baseline", "builds": [{"sha256": "a" * 64}]},
                {"engine": "Future", "builds": [{"sha256": "b" * 64}]},
            ]}), encoding="utf-8")
            original = records(root)

            def validate(rows):
                write_rows(root / RECORDS, rows)
                return load(root)

            positive = validate(original)
            self.assertEqual(len(positive.by_case["STRUCTURE-TEST"]["runs"]), 2)
            self.assertEqual(positive.observations["observed-baseline"]["value"], " \n")
            self.assertEqual(positive.observations["observed-future"]["value"], "\n")

            shared = deepcopy(original)
            shared[0]["related_case_ids"] = ["existing", "another"]
            self.assertEqual(validate(shared).presentation()["STRUCTURE-TEST"]["related_case_ids"], ["existing", "another"])
            for links in ([], ["existing", "existing"], ["unknown"]):
                shared[0]["related_case_ids"] = links
                with self.assertRaisesRegex(ValueError, "invalid historical case links"):
                    validate(shared)
            shared[0].update(related_case_ids=["existing"], related_case_id="existing")
            with self.assertRaisesRegex(ValueError, "use one form"):
                validate(shared)
            del shared[0]["related_case_ids"]
            self.assertEqual(validate(shared).presentation()["STRUCTURE-TEST"]["related_case_ids"], ["existing"])

            changes = (
                (0, "id", "existing", "duplicate case"),
                (4, "case_id", "undefined", "unknown case"),
                (8, "requirement_ids", ["undefined"], "unknown or unrelated requirement"),
                (4, "engine_sha256", "c" * 64, "unknown engine"),
                (1, "path", "evidence/missing.txt", "missing artifact"),
                (1, "sha256", "c" * 64, "artifact identity mismatch"),
                (1, "condition_id", "another-condition", "different-condition artifact"),
                (8, "observations", ["observed-baseline", "undefined"], "invalid comparison targets"),
                (8, "requirement_ids", ["REQ0007"], "requirement is not bound"),
                (5, "value", "unrecorded", "value differs from the selected capture"),
                (5, "channel", "stderr", "channel outside case intent"),
                (6, "evidence", ["test-native"], "capture already assigned"),
            )
            for index, field, value, error in changes:
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, error):
                    mutated = deepcopy(original)
                    mutated[index][field] = value
                    validate(mutated)
            duplicate = {**original[4], "id": "second-id-same-execution"}
            with self.assertRaisesRegex(ValueError, "capture already assigned"):
                validate(original + [duplicate])
            missing = deepcopy(original)
            missing[7].update(status="unobserved", value=None, evidence=[])
            missing[8]["verdict"] = "matched"
            with self.assertRaisesRegex(ValueError, "verdict does not follow"):
                validate(missing)


if __name__ == "__main__":
    unittest.main()
