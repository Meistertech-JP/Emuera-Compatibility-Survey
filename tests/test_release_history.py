"""Portable regression, restoration and split Tk history integration."""
from io import BytesIO
import json
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in
               ("tools", "harness/fixtures/regression", "harness/playlists")]

import add_candidate
import build_assets
import build_case_history
import case_database
from export_regression import digest, encode
import regression
import release_history
from release_scope import HELD, LINUX, NATIVE, WIN_KEY, WIN_VIEW, input_witness, native_bytes, select_batches, validate_batch
from release_zipapp import ALLOWED, bind_source_members, compare_zipapps, validate_evidence


def zip_bytes(files):
    stream = BytesIO()
    with ZipFile(stream, "w") as zipped:
        for name, raw in files.items():
            zipped.writestr(ZipInfo(name), raw)
    return stream.getvalue()


def put(root, name, raw):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


class ReleaseRestorationTests(unittest.TestCase):
    def test_two_350_source_revisions_restore_without_legacy_layout(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            assets = root / "harness/fixtures/regression"
            inventories = root / "cases/regression-inventories"
            engine_raw = zip_bytes({"pyemuera/__init__.py": b"zipapp"})
            engine = put(root, "PyEmuera.pyz", engine_raw)
            engine_sha = digest(engine_raw)
            layout = encode({"common": {}, "versions": {"3.2.0": {}}, "sources": {}})
            objects = zip_bytes({digest(b"runner"): b"runner"})
            baseline = zip_bytes({})
            put(assets, "layout.json", layout)
            put(assets, "objects.zip", objects)
            put(root, "cases/regression-baseline.zip", baseline)
            index = {"engines": {}, "layout_sha256": digest(layout), "objects_sha256": digest(objects),
                     "survey_baseline_sha256": digest(baseline)}
            common = {"PyEmuera.pyz": engine_raw, "pyemuera/__init__.py": b"zipapp",
                      "tools/run.py": b"runner", "tests/fixtures/data.txt": b"test data"}
            entries = {}
            with patch.multiple(build_assets, HERE=assets), patch.multiple(regression, ROOT=root, ASSETS=assets):
                for role in ("measurement", "distribution"):
                    source_files = {**common, "README.md": role.encode(),
                                    "SHA256SUMS.txt": b"receipt included in restore"}
                    raw = zip_bytes(source_files)
                    source = put(root, role + ".zip", raw)
                    source_sha = digest(raw)
                    hashes, delta = add_candidate.source_delta(raw, index, engine_sha)
                    inv = encode({"version": "3.5.0", "source_zip_sha256": source_sha, "engine_sha256": engine_sha,
                                  "runner": "tools/run.py", "runner_sha256": hashes["tools/run.py"],
                                  "test_ids": ["test_addition.Case.test_data"]})
                    put(assets, role + ".zip", delta)
                    put(inventories, role + ".json", inv)
                    entries[role] = (source, source_sha, source_files, {
                        "version": "3.5.0", "count": 1, "fixture": role + ".zip", "fixture_sha256": digest(delta),
                        "inventory": role + ".json", "inventory_sha256": digest(inv)})
                index["engines"][engine_sha] = {**entries["distribution"][3],
                                               "previous_sources": {entries["measurement"][1]: entries["measurement"][3]}}
                self.assertEqual(regression.select(engine, index, inventories=inventories)["source_zip_sha256"],
                                 entries["distribution"][1])
                for role, (source, sha, files, _) in entries.items():
                    inv = regression.select(engine, index, sha, inventories=inventories)
                    stage = root / role
                    self.assertEqual(regression.prepare(engine, inv, index, stage), len(files))
                    self.assertEqual(regression.compare_source_tree(stage, source, sha), len(files))
                    (stage / "tests/fixtures/data.txt").write_bytes(b"tampered")
                    with self.assertRaisesRegex(ValueError, "Wrong SHA-256"):
                        regression.compare_source_tree(stage, source, sha)

    def test_distinct_review06_zipapps_restore_their_own_sources(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            assets = root / "harness/fixtures/regression"
            inventories = root / "cases/regression-inventories"
            layout = encode({"common": {}, "versions": {}, "sources": {}})
            empty = zip_bytes({})
            put(assets, "layout.json", layout)
            put(assets, "objects.zip", empty)
            put(root, "cases/regression-baseline.zip", empty)
            index = {"engines": {}, "layout_sha256": digest(layout), "objects_sha256": digest(empty),
                     "survey_baseline_sha256": digest(empty)}
            engines, restores, checked_sources = {}, {}, {}
            with patch.multiple(build_assets, HERE=assets), patch.multiple(regression, ROOT=root, ASSETS=assets):
                for role in ("measurement", "distribution"):
                    files = {"pyemuera/__init__.py": b"runtime", **{name: role.encode() for name in sorted(ALLOWED)}}
                    pyz = engines[role] = zip_bytes(files)
                    pin = digest(pyz)
                    source_raw = zip_bytes({**files, "PyEmuera.pyz": pyz, "tools/run.py": b"runner"})
                    source = put(root, role + ".source.zip", source_raw)
                    engine = put(root, role + ".pyz", pyz)
                    sha = digest(source_raw)
                    hashes, delta = add_candidate.source_delta(source_raw, index, pin)
                    checked_sources[role] = hashes
                    inventory = encode({"version": "3.5.0", "source_zip_sha256": sha, "engine_sha256": pin,
                                        "runner": "tools/run.py", "runner_sha256": hashes["tools/run.py"],
                                        "test_ids": ["test_mod.Case.test_result"]})
                    put(assets, role + ".delta.zip", delta)
                    put(inventories, role + ".json", inventory)
                    index["engines"][pin] = {"version": "3.5.0", "count": 1, "inventory": role + ".json",
                                             "inventory_sha256": digest(inventory), "fixture": role + ".delta.zip",
                                             "fixture_sha256": digest(delta)}
                    restores[role] = (source, engine, sha)
                proof = compare_zipapps(engines["measurement"], engines["distribution"], require_difference=True)
                bind_source_members(proof, checked_sources)
                for role, (source, engine, sha) in restores.items():
                    inv = regression.select(engine, index, sha, inventories=inventories)
                    self.assertEqual(inv, regression.select(engine, index, inventories=inventories))
                    other = "distribution" if role == "measurement" else "measurement"
                    with self.assertRaisesRegex(ValueError, "Unknown source ZIP"):
                        regression.select(engine, index, restores[other][2], inventories=inventories)
                    stage = root / ("restore-" + role)
                    self.assertEqual(regression.prepare(engine, inv, index, stage), len(checked_sources[role]))
                    self.assertEqual(regression.compare_source_tree(stage, source, sha), len(checked_sources[role]))


class ZipappEvidenceTests(unittest.TestCase):
    def test_byte_identical_mode_and_doc_only_negatives(self):
        files = {"README_ja.md": b"readme", "COMPATIBILITY_ja.md": b"compat", "pyemuera/core.py": b"same"}
        original = zip_bytes(files)
        self.assertEqual(compare_zipapps(original, original)["changed_members"], [])
        with self.assertRaisesRegex(ValueError, "limited to"):
            compare_zipapps(original, original, require_difference=True)
        new = {**files, "README_ja.md": b"readme2", "COMPATIBILITY_ja.md": b"compat2"}
        proof = compare_zipapps(original, zip_bytes(new), require_difference=True)
        self.assertEqual(set(proof["changed_members"]), ALLOWED)
        with self.assertRaisesRegex(ValueError, "different distribution SHA"):
            validate_evidence(proof, {"measurement": proof["measurement"], "distribution": proof["measurement"]})
        with self.assertRaisesRegex(ValueError, "limited to"):
            compare_zipapps(original, zip_bytes({**new, "pyemuera/core.py": b"modified"}))
        with self.assertRaisesRegex(ValueError, "limited to"):
            compare_zipapps(original, zip_bytes({**files, "README_ja.md": b"changed only one doc"}))
        with self.assertRaisesRegex(ValueError, "metadata or member order"):
            compare_zipapps(original, zip_bytes({**new, "extra.md": b"added"}))

    def test_evidence_members_must_match_source_bytes(self):
        left = {"README_ja.md": b"x", "COMPATIBILITY_ja.md": b"x", "__main__.py": b"entry"}
        right = {**left, **{name: b"y" for name in ALLOWED}}
        proof = compare_zipapps(zip_bytes(left), zip_bytes(right))
        layouts = {}
        for role, members in (("measurement", left), ("distribution", right)):
            layouts[role] = {name: digest(raw) for name, raw in members.items()}
            layouts[role]["tools/zipapp_inputs/__main__.py"] = layouts[role].pop("__main__.py")
            layouts[role]["PyEmuera.pyz"] = proof[role]["pyz_sha256"]
        bind_source_members(proof, layouts)
        layouts["distribution"]["tools/zipapp_inputs/__main__.py"] = digest(b"other")
        with self.assertRaisesRegex(ValueError, "differs from distribution source: __main__"):
            bind_source_members(proof, layouts)


class ScopedObservationTests(unittest.TestCase):
    def test_windows_keeps_unobserved_attempts_and_limits_override_to_held(self):
        roster = dict.fromkeys([*HELD, "normal"])
        key = dict.fromkeys(HELD, {"outcome": "matched_scoped"})
        missed = {"outcome": "unobserved", "checks": [{"reason": "held_key_requires_windows_input"}]}
        view = {**dict.fromkeys(HELD, missed), "normal": {"outcome": "matched_scoped"}}
        joined = select_batches({WIN_VIEW: view, WIN_KEY: key}, roster, "windows")
        self.assertEqual(joined, {**dict.fromkeys(HELD, WIN_KEY), "normal": WIN_VIEW})
        self.assertEqual(view[next(iter(HELD))], missed)
        with self.assertRaisesRegex(ValueError, "over|incomplete"):
            select_batches({WIN_VIEW: view, WIN_KEY: {**key, "normal": {}}}, roster, "windows")
        with self.assertRaisesRegex(ValueError, "cannot be replaced"):
            select_batches({WIN_VIEW: {**view, **key}, WIN_KEY: key}, roster, "windows")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            select_batches({LINUX: key}, roster, "linux")

    def test_archive_native_witness_and_host_specific_held_input(self):
        archived = zip_bytes({"logs/held.bin": b"Native"})
        self.assertEqual(native_bytes(lambda name: archived, "evidence.zip#logs/held.bin"), b"Native")
        cid = next(k for k in HELD if k.startswith("KEY_"))
        result = {"outcome": "matched_scoped", "checks": [{"scope": "held", "run": "f" * 16}]}
        facts = {"f" * 16: {"key_source": "replayed_shift_a_state_not_physical"}}
        self.assertEqual(input_witness(WIN_KEY, cid, result, facts, False), "replayed_shift_a_state_not_physical")
        self.assertEqual(input_witness(LINUX, cid, result, {}, True), "owned_xvfb_xtest")
        with self.assertRaisesRegex(ValueError, "Windows"):
            input_witness(WIN_KEY, cid, result, {}, True)
        with self.assertRaisesRegex(ValueError, "Linux"):
            input_witness(LINUX, cid, result, facts, True)

    def test_scoped_summary_binds_condition_route_and_unobserved_result(self):
        check = {"condition_key": "fixture", "run": "a" * 16, "outcome": "unobserved",
                 "native_log_sha256": "0" * 64, "log_sha256": None, "reason": "worker_timeout"}
        row = {"id": "case", "route": "tk_debug", "outcome": "unobserved", "checks": [check]}
        plan = {"case": {"route": "tk_debug", "terminal_keys": ["fixture"]}}
        raw = encode(row) + b"\n"
        summary = {"engine_sha256": "test engine", "native_sha256": NATIVE, "implementation": "CPython",
                   "os": "linux", "followups_sha256": "plan", "cases_sha256": digest(raw), "cases": 1, "ids": 1,
                   "runs": 1, "conditions": 1, "alerts": ["case"], "outcomes": {"unobserved": 1},
                   "routes": {"tk_debug": {"unobserved": 1}, "tk_display_input": {}, "tk_pointer": {}}}
        self.assertEqual(validate_batch(raw, summary, plan, "plan", "test engine", "linux", "CPython", "Lcp"),
                         {"case": row})
        with self.assertRaisesRegex(ValueError, "conditions"):
            validate_batch(raw, summary, {"case": {**plan["case"], "terminal_keys": ["different"]}},
                           "plan", "test engine", "linux", "CPython", "Lcp")


class HistoryIntegrationTests(unittest.TestCase):
    def test_wait_control_preserves_initial_stop_and_excludes_syntax(self):
        cid = "TWAITZERO01"
        report = "paired-320-350/review-02.json"
        labels = ("windows-cpython", "windows-pypy", "linux-cpython", "linux-pypy")
        past = {"comparison": "host_stopped_partial"}
        entry = {"id": cid, "suite": "main", **past}
        raw = encode(entry) + b"\n" + encode({"id": "other", "suite": "syntax"}) + b"\n"
        evidence = {"historical-350/" + label + ".jsonl": raw for label in labels}
        marker = dict(case_id=cid, verdict="matched_scoped", regression=False,
                      matched_markers=32, comparisons=32, continued=8, host_stopped=24)
        record = {"markers": marker, "effective_comparisons": {
            label: {"main": {"matched_scoped": 1}} for label in labels}}
        evidence[report] = encode(record)
        main = {cid: {"paired_320_350_evidence": [report], "current_alternate": {},
                      "historical_350": {label: past.copy() for label in labels}}}
        totals, cases = release_history.effective_350(main, evidence.__getitem__)
        self.assertEqual(totals["Wpp"], {"matched_scoped": 1})
        self.assertEqual(cases[cid]["Lcp"]["basis"], "paired_wait_control")
        self.assertEqual(main[cid]["historical_350"]["linux-cpython"], past)
        marker["matched_markers"] = 31
        evidence[report] = encode(record)
        with self.assertRaisesRegex(ValueError, "TWAIT"):
            release_history.effective_350(main, evidence.__getitem__)

    def test_real_database_schema_keeps_legacy_and_adds_release_lookup(self):
        class OpenMemoryDB(sqlite3.Connection):
            def close(self):
                pass

        connection = sqlite3.connect(":memory:", factory=OpenMemoryDB)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.executescript(case_database.SCHEMA)
            connection.execute("INSERT INTO playlist_replay_results VALUES(?,?,?,?)",
                               ("old-engine", "regression", "test.case", '{"outcome":"PASS"}'))
            summary = {"version": "3.5.0", "product_commit": "commit",
                       "measurement": {"pyz_sha256": "m"}, "distribution": {"pyz_sha256": "d"}}
            formal = {"windows": {"test.case": {"outcome": "PASS"}},
                      "linux": {"test.case": {"outcome": "SKIP", "reason": "Windows only"}}}
            main = {"main": {"id": "main", "current_terminal": {}, "current_alternate": {}}}
            release_history.insert_history(connection, [("source", summary, formal, main)])
            with patch.object(case_database, "_connect_readonly", return_value=connection):
                row = case_database.query_case("unused", "test.case", suite="regression")
            self.assertIn("old-engine", row["playlist_replay_results"])
            self.assertEqual(row["release_history"]["source"]["linux"]["reason"], "Windows only")
            self.assertEqual(release_history.query_history(connection, "main"), {"source": main["main"]})
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            sqlite3.Connection.close(connection)

    def test_html_catalog_and_release_content_use_distinct_views(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            template = (ROOT / build_case_history.TEMPLATE_PATH).read_bytes()
            put(root, build_case_history.TEMPLATE_PATH, template)
            index = {"release_histories": {"sha": {"path": "receipt"}}}
            put(root, release_history.INVENTORY_INDEX, encode(index))
            with patch.object(build_case_history, "build_payload", return_value={"runs": {}}):
                canonical = build_case_history.build(root, 150, False)
            self.assertIn(b'href="release-history.html"', canonical)
            self.assertIn(b'{"runs":{}}', canonical)
            inner = {"x": {"id": "x", "current_alternate": {"Lcp": {"selected_batch": LINUX}}}}
            rendered = release_history.render_history([("sha", {"product_commit": "</script>"}, {}, inner)], "..", "..")
            match = re.search(rb'<script id="release-data" type="application/json">(.*?)</script>', rendered, re.S)
            self.assertEqual(json.loads(match.group(1))[0]["main"], inner)
            self.assertEqual(json.loads(match.group(1))[0]["summary"]["product_commit"], "</script>")


if __name__ == "__main__":
    unittest.main()
