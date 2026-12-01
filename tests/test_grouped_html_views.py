import importlib.util
import hashlib
import json
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
EVIDENCE = REPO / "evidence" / "priority-182-readback-20261120"
MODULE_PATH = EVIDENCE / "grouped_html.py"
INDEX_PATH = EVIDENCE / "index.json"

spec = importlib.util.spec_from_file_location("grouped_html", MODULE_PATH)
grouped_html = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grouped_html)


class GroupedHtmlViewsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        cls.data = json.loads((EVIDENCE / "grouped_html_data.json").read_text(encoding="utf-8"))
        cls.views = grouped_html.grouped_html_views(cls.index)

    def test_all_42_grouped_cases_have_bilingual_views(self):
        self.assertEqual(len(self.views), 42)
        self.assertEqual(set(self.views), {case["case_id"] for case in self.data["cases"]})
        for case_id, page in self.views.items():
            with self.subTest(case_id=case_id):
                self.assertIn(case_id, page)
                self.assertIn("日本語", page)
                self.assertIn("English", page)
                self.assertIn("<!doctype html>", page.lower())
                self.assertNotIn("partial_readback_shared_py_output", page)
                self.assertNotIn("direct_fixture_and_execution_readback", page)

    def test_event_cases_include_ten_verified_public_artifact_hashes_each(self):
        event_cases = [case for case in self.data["cases"] if case["family"] == "event_declaration"]
        self.assertEqual(len(event_cases), 10)
        for case in event_cases:
            with self.subTest(case_id=case["case_id"]):
                self.assertEqual(len(case["hashes"]), 10)
                self.assertEqual(len(case["input"]["by_engine_run"]), 3)
                self.assertTrue(case["input"]["fixture_text"])

    def test_hashes_are_full_sha256_values(self):
        for case in self.data["cases"]:
            for item in case["hashes"]:
                with self.subTest(case_id=case["case_id"], label=item["label"]):
                    self.assertRegex(item["sha256"], r"^[0-9a-f]{64}$")

    def test_bundled_hashes_reconcile_to_public_artifacts(self):
        self.assertRegex(self.data["baseline_index_sha256"], r"^[0-9a-f]{64}$")
        public_files = {item["file_id"]: item for item in self.index["exact_byte_public_files"]}
        public_cases = {
            item["case_id"]: item
            for item in self.index["cases"]
            if item.get("semantic_recheck", {}).get("scope") == "grouped_regression"
        }
        for case in self.data["cases"]:
            source = public_cases[case["case_id"]]
            digest_by_label = {item["label"]: item["sha256"] for item in case["hashes"]}
            if case["family"] == "array_expression_or_method":
                for match in source["original_output_matches"]:
                    public = public_files[match["public_file_ids"][0]]
                    raw = (REPO / public["path"]).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), match["sha256"])
                    self.assertIn(match["sha256"], digest_by_label.values())
            elif case["family"] == "event_declaration":
                self.assertEqual(len(source["event_declaration_records"]), 10)
                for artifact in source["event_declaration_records"]:
                    raw = (REPO / artifact["path"]).read_bytes()
                    label = f"{artifact['engine']} {artifact['run']} {artifact['role']}"
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), artifact["sha256"])
                    self.assertEqual(digest_by_label[label], artifact["sha256"])
            else:
                support = source["supporting_readback_files"][0]
                raw = (REPO / support["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), support["sha256"])
                comparison = json.loads(raw.decode("utf-8"))
                native = comparison["native"]
                public_pyz = comparison["public_pyz"]
                expected = {
                    comparison["fixture"]["sha256"],
                    comparison["configuration"]["config_sha256"],
                    native["executable_sha256"],
                    public_pyz["sha256"],
                    *[run["log_sha256"] for run in native["runs"] if run.get("log_sha256")],
                    *[
                        public_pyz[key]
                        for key in ("stdout_sha256", "stderr_sha256", "log_sha256")
                        if public_pyz.get(key)
                    ],
                }
                self.assertTrue(expected.issubset(set(digest_by_label.values())))

    def test_pages_contain_no_absolute_work_paths_or_external_resources(self):
        for case_id, page in self.views.items():
            with self.subTest(case_id=case_id):
                self.assertNotRegex(page, r"(?i)\b[A-Z]:\\")
                self.assertNotRegex(page, r"\\\\[^\\]+\\")
                self.assertNotRegex(page, r"(?i)base64|work[_ -]?root|private[_ -]?report")
                self.assertNotRegex(page, r"(?i)<(?:script|iframe|img|link)\b")
                self.assertNotRegex(page, r"(?i)https?://")

    def test_array_cases_have_recovered_fixture_and_diagnostic_readback(self):
        array_cases = [case for case in self.data["cases"] if case["family"] == "array_expression_or_method"]
        self.assertEqual(len(array_cases), 20)
        provenance = json.loads(
            (EVIDENCE / "array_recovery_provenance.json").read_text(encoding="utf-8")
        )
        self.assertRegex(provenance["archive"]["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(provenance["archive"]["filename"], "frozen.7z")
        provenance_cases = {case["case_id"]: case for case in provenance["cases"]}
        self.assertEqual(set(provenance_cases), {case["case_id"] for case in array_cases})

        for case in array_cases:
            with self.subTest(case_id=case["case_id"]):
                source = provenance_cases[case["case_id"]]
                input_record = case["input"]
                source_text = input_record["fixture_text"]
                self.assertTrue(source_text)
                source_bytes = (
                    b"\xef\xbb\xbf" if input_record["has_utf8_bom"] else b""
                ) + source_text.encode("utf-8")
                self.assertEqual(hashlib.sha256(source_bytes).hexdigest(), input_record["sha256"])
                self.assertEqual(input_record["sha256"], source["fixture_sha256"])
                self.assertTrue(source["fixture_member"].endswith(f"{case['case_id']}.ERB"))
                self.assertTrue(source["receipt_member"].endswith(f"{case['case_id']}.json"))

                evidence = {item["label_en"]: item["lines_en"] for item in case["evidence"]}
                native_lines = evidence["Native retained log (case-specific lines)"]
                stdout_lines = evidence["PyEmuera public run stdout (before diagnostic)"]
                diagnostic_lines = evidence["PyEmuera public run stderr (decisive diagnostic)"]
                diagnostic = diagnostic_lines[0]
                self.assertRegex(diagnostic, rf"^ERB/{case['case_id']}\.ERB:\d+: E_(ARGUMENT|INDEX):")
                self.assertEqual(case["execution_markers"]["diagnostic_line"], diagnostic)
                self.assertTrue(any(line.startswith("VALUE=") for line in native_lines))
                self.assertEqual(stdout_lines, ["BEFORE"])
                self.assertNotIn("Now Loading...", native_lines + stdout_lines + diagnostic_lines)

                hashes = {item["label"]: item["sha256"] for item in case["hashes"]}
                self.assertEqual(hashes["ERB fixture"], source["fixture_sha256"])
                self.assertEqual(hashes["Emuera output"], source["native_log_sha256"])
                self.assertEqual(hashes["PyEmuera output"], source["stdout_sha256"])
                self.assertEqual(hashes["PyEmuera diagnostic"], source["stderr_sha256"])
                self.assertTrue(case["limitation_en"].startswith("Retained execution evidence from the frozen archive."))

                archive_sources = {item["label"]: item for item in case["archive_provenance"]}
                self.assertEqual(len(archive_sources), 7)
                self.assertEqual(archive_sources["Preserved source fixture"]["sha256"], input_record["sha256"])
                self.assertEqual(archive_sources["Native run input"]["sha256"], input_record["sha256"])
                self.assertEqual(archive_sources["PyEmuera run input"]["sha256"], input_record["sha256"])
                for item in archive_sources.values():
                    self.assertRegex(item["sha256"], r"^[0-9a-f]{64}$")
                    self.assertNotRegex(item["member"], r"(?i)\b[A-Z]:\\|^[/\\]{2}")

                self.assertEqual(len(source["package_files"]), 4)
                for artifact in source["package_files"]:
                    with self.subTest(case_id=case["case_id"], artifact=artifact["file"]):
                        packaged = (EVIDENCE / artifact["file"]).read_bytes()
                        self.assertEqual(len(packaged), artifact["size_bytes"])
                        self.assertEqual(hashlib.sha256(packaged).hexdigest(), artifact["sha256"])

                self.assertNotIn(".json", " ".join(item["file"] for item in source["package_files"]))

                page = self.views[case["case_id"]]
                self.assertIn("Input fixture", page)
                self.assertIn("Frozen archive member provenance", page)
                self.assertIn(diagnostic, page)
                for item in archive_sources.values():
                    self.assertIn(item["member"], page)
                    self.assertIn(item["sha256"], page)

        self.assertEqual(self.data["coverage"]["recovered_array_cases"], 20)
        self.assertEqual(self.data["coverage"]["partial_array_cases"], 0)
        self.assertEqual(self.data["coverage"]["array_py_diagnostic_counts"], {"E_ARGUMENT": 8, "E_INDEX": 12})
        self.assertEqual(
            self.data["coverage"]["array_native_value_counts"],
            {"VALUE=0": 4, "VALUE=2": 8, "VALUE=8": 8},
        )

    def test_site_generation_is_standalone_and_links_all_case_pages(self):
        with tempfile.TemporaryDirectory() as temporary:
            index_file = grouped_html.write_grouped_html_site(self.index, temporary)
            self.assertTrue(index_file.is_file())
            self.assertEqual(len(list(Path(temporary).glob("*.html"))), 43)
            page = index_file.read_text(encoding="utf-8")
            for case_id in self.views:
                self.assertIn(f'href="{case_id}.html"', page)
                self.assertTrue((Path(temporary) / f"{case_id}.html").is_file())


if __name__ == "__main__":
    unittest.main()
