"""Review-02 history keeps old observation targets and indexes new formal rows separately."""
from contextlib import closing
from io import BytesIO
import hashlib
import json
from pathlib import Path
import sys
import sqlite3
import unittest
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import release_followup
import release_history
from export_regression import encode
from release_zipapp import compare_zipapps


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def archive_bytes(members):
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, raw in sorted(members.items()):
            archive.writestr(ZipInfo(name), raw)
    return stream.getvalue()


class Review02IntegrationTests(unittest.TestCase):
    def inheritance_fixture(self):
        old_engine = "1" * 64
        new_engine = "2" * 64
        old_main = {
            "cases": 2,
            "current": {env: {"engine_sha256": old_engine}
                        for env in ("Wcp", "Wpp", "Lcp", "Lpp")},
            "effective": {"Wcp": {"matched_scoped": 2}},
            "references": {},
        }
        main_raw = b"".join(encode({"id": key, "engine_sha256": old_engine}) + b"\n"
                            for key in ("CASE_A", "CASE_B"))
        old_archive = archive_bytes({"main.jsonl": main_raw,
                                     "windows.json": b"{}", "linux.json": b"{}"})
        old_summary = {
            "version": "3.6.0", "review": "review-01", "main": old_main,
            "measurement": {"pyz_sha256": old_engine, "source_zip_sha256": "a" * 64},
            "distribution": {"pyz_sha256": "3" * 64, "source_zip_sha256": "b" * 64},
            "archive": {"sha256": digest(old_archive), "members": {"main.jsonl": digest(main_raw)}},
        }
        old_summary_raw = encode(old_summary)
        proof = {
            "schema": "pyemuera.observation-inheritance.v1", "review": "review-02",
            "inherits_review": "review-01", "review01_source_zip_sha256": "b" * 64,
            "review01_summary_sha256": digest(old_summary_raw),
            "review01_receipts_sha256": digest(old_archive),
            "review01_main_jsonl_sha256": digest(main_raw),
            "review01_summary_path": "inherited/review-01/summary.json",
            "review01_receipts_path": "inherited/review-01/receipts.zip",
            "observed_engine_sha256": old_engine,
            "observed_source_zip_sha256": "a" * 64,
            "policy": "retain original observation target", "performance_oracle": False,
        }
        summary = {"review": "review-02", "main": old_main,
                   "observation_inheritance": proof}
        current_receipt = {
            "main.jsonl": main_raw,
            "inheritance.json": encode(proof),
        }
        read_values = {"inherited/review-01/summary.json": old_summary_raw,
                       "inherited/review-01/receipts.zip": old_archive}
        return (summary, proof, current_receipt, read_values, old_engine, new_engine,
                old_summary, old_archive, main_raw)

    def test_replay_preserves_review01_target_sha_and_rows(self):
        (summary, proof, receipt, read_values, old_engine, new_engine,
         _, _, _) = self.inheritance_fixture()
        result = release_followup.replay_scope(
            read_values.__getitem__, {}, summary, receipt.__getitem__, ROOT)
        self.assertEqual(len(result), 2)
        self.assertEqual({row["engine_sha256"] for row in result.values()}, {old_engine})
        self.assertNotEqual(old_engine, new_engine)

    def test_replay_rejects_mutated_inherited_main_or_target(self):
        summary, proof, receipt, read_values, *_ = self.inheritance_fixture()
        with self.assertRaises(ValueError):
            release_followup.replay_scope(
                read_values.__getitem__, {}, summary,
                {**receipt, "main.jsonl": receipt["main.jsonl"] + b" "}.__getitem__, ROOT)
        bad = {**summary, "observation_inheritance": {**proof, "observed_engine_sha256": "f" * 64}}
        with self.assertRaises(ValueError):
            release_followup.replay_scope(read_values.__getitem__, {}, bad,
                                          receipt.__getitem__, ROOT)

    def test_supplementary_replay_checks_actual_engine_and_native_logs(self):
        folder = next((ROOT / "evidence/version-comparison-3.6.0").glob("a836aec2b087*"))
        summary = json.loads((folder / "summary.json").read_bytes())
        with ZipFile(folder / "receipts.zip") as archive:
            def validate(data):
                release_followup.supplementary_replay(
                    lambda name: (ROOT / name).read_bytes(), summary, lambda _: encode(data))

            result = json.loads(archive.read("recheck.json"))
            validate(result)
            with self.assertRaises(ValueError):
                validate({**result, "engine_sha256": "0" * 64})
            result["checks"]["TWAITCASE01"]["observed_ms"] = 499
            with self.assertRaises(ValueError):
                validate(result)

    def test_review02_identity_accepts_same_pyz_and_4457_ids(self):
        engine = "4" * 64
        identity = {"commit": "a" * 40, "pyz_sha256": engine,
                    "source_zip_sha256": "b" * 64}
        summary = {"review": "review-02", "same_pyz_bytes": True,
                   "distribution_documents_only": False,
                   "product_commit": "a" * 40,
                   "observation_inheritance": {"review": "review-02",
                                               "inherits_review": "review-01",
                                               "performance_oracle": False}}
        release_history._validate_candidate_shape(summary, identity, identity, 4457)
        with self.assertRaises(ValueError):
            release_history._validate_candidate_shape(summary, identity, identity, 4449)

    def test_review03_uses_its_own_roster_and_observation_identity(self):
        folder = next((ROOT / "evidence/version-comparison-3.6.0").glob("c8dbcfa69133*"))
        summary = json.loads((folder / "summary.json").read_bytes())
        validate = release_history._validate_candidate_shape
        builds = summary["measurement"], summary["distribution"]
        validate(summary, *builds, 4461)
        with self.assertRaises(ValueError):
            validate(summary, *builds, 4457)
        with ZipFile(folder / "receipts.zip") as bundle:
            for case in ("TWAITCASE01", "GRAPHICS233_gfillrectangle-expr-zero-width"):
                report = json.loads(bundle.read("recheck.json"))
                report["checks"][case]["actual"] = "0" * 64
                with self.subTest(case=case), self.assertRaises(ValueError):
                    release_followup.supplementary_replay(
                        lambda name: (ROOT / name).read_bytes(), summary, lambda _: encode(report))
            proof = summary["observation_inheritance"]
            summary["observation_inheritance"] = dict(proof, review="review-02")
            with self.assertRaises(ValueError):
                validate(summary, *builds, 4461)

    def test_identical_zipapp_evidence_is_valid_for_review02(self):
        payload = archive_bytes({"pyemuera/__init__.py": b"review02"})
        proof = compare_zipapps(payload, payload)
        raw = encode(proof)
        summary = {"review": "review-02", "same_pyz_bytes": True,
                   "distribution_documents_only": False,
                   "measurement": {"pyz_sha256": digest(payload)},
                   "distribution": {"pyz_sha256": digest(payload)},
                   "zipapp_comparison": {"member": "zipapp-comparison.json",
                                         "sha256": digest(raw)}}
        checked = release_history._zipapp_evidence(summary, lambda _: raw)
        self.assertEqual(checked["changed_members"], [])

    def test_formal_report_requires_4457_ids_and_redacted_origin(self):
        ids = [f"test_{number:04d}" for number in range(4457)]
        inventory = {"test_ids": ids, "scope_manifest_sha256": "1" * 64,
                     "release_320_additions_sha256": "2" * 64,
                     "release_350_additions_sha256": "3" * 64,
                     "release_additions_sha256": "4" * 64}
        summary = {"import_member_sha256": "5" * 64}
        report = {"test_ids": ids, "successful": True,
                  "scope_manifest_sha256": inventory["scope_manifest_sha256"],
                  "release_320_additions_sha256": inventory["release_320_additions_sha256"],
                  "release_350_additions_sha256": inventory["release_350_additions_sha256"],
                  "release_additions_sha256": inventory["release_additions_sha256"],
                  "origin_binding": {"redacted": True,
                                      "suffix": "PyEmuera.pyz/pyemuera/__init__.py",
                                      "import_member_sha256": summary["import_member_sha256"]}}
        release_history._validate_candidate_formal_report(report, inventory, summary)
        report["origin"] = "C:/private/path"
        with self.assertRaises(ValueError):
            release_history._validate_candidate_formal_report(report, inventory, summary)

    def test_html_and_database_keep_history_by_source_sha(self):
        old = ("1" * 64,
               {"version": "3.6.0", "status": "candidate", "review": "review-01",
                "product_commit": "a" * 40,
                "measurement": {"pyz_sha256": "2" * 64},
                "distribution": {"pyz_sha256": "3" * 64},
                "main": {"cases": 1, "effective": {"Wcp": {"matched_scoped": 1}}}},
               {"windows": {"ID": {"outcome": "PASS"}},
                "linux": {"ID": {"outcome": "PASS"}}},
               {"CASE": {"id": "CASE"}})
        new = ("4" * 64,
               {"version": "3.6.0", "status": "candidate", "review": "review-02",
                "product_commit": "b" * 40,
                "measurement": {"pyz_sha256": "5" * 64},
                "distribution": {"pyz_sha256": "5" * 64},
                "observation_inheritance": {"review": "review-02",
                                            "observed_engine_sha256": "2" * 64},
                "main": {"cases": 1, "effective": {"Wcp": {"matched_scoped": 1}}}},
               {"windows": {"ID": {"outcome": "SKIP", "reason": "bounded"}},
                "linux": {"ID": {"outcome": "PASS"}}},
               {"CASE": {"id": "CASE"}})
        rendered = release_history.render_history([old, new], ".", "../../../v360")
        self.assertIn(b"review-01", rendered)
        self.assertIn(b"review-02", rendered)
        with closing(sqlite3.connect(":memory:")) as connection:
            release_history.insert_history(connection, [old, new])
            builds = connection.execute(
                "SELECT source_sha256,product_commit,measured_pyz_sha256,distribution_pyz_sha256 "
                "FROM release_builds ORDER BY source_sha256").fetchall()
            self.assertEqual(len(builds), 2)
            self.assertEqual({row[0] for row in builds}, {old[0], new[0]})
            regressions = connection.execute(
                "SELECT source_sha256,platform,outcome FROM release_regression ORDER BY source_sha256,platform").fetchall()
            self.assertEqual(len(regressions), 4)
            self.assertEqual({row[0] for row in regressions}, {old[0], new[0]})


if __name__ == "__main__":
    unittest.main()
