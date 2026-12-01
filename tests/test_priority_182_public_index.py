"""Coverage checks for the public priority 182 index."""
import importlib.util
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import unittest

ROOT = Path(__file__).resolve().parents[1]
INDEX_DIR = ROOT / "evidence" / "priority-182-readback-20261120"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Priority182PublicIndexTests(unittest.TestCase):
    def test_index_is_reproducible_and_maps_historical_projection(self):
        verifier = load_module("priority_182_verify", INDEX_DIR / "verify.py")
        result = verifier.verify()
        historical = result["historical_projection"]
        self.assertEqual(historical["priority_cases"], 182)
        self.assertEqual(historical["case_map_links"], 182)
        self.assertEqual(historical["case_recovery_486_links"], 182)
        self.assertEqual(historical["map_reviewed_sides_both"], 182)
        self.assertEqual(historical["original_source_evidence_included"], 0)
        index = json.loads((INDEX_DIR / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(len(index["cases"]), 182)
        self.assertTrue(all(case["case_map"]["scenario_verdict"] for case in index["cases"]))

    def test_current_exact_output_matches_keep_side_links_and_hashes(self):
        index = json.loads((INDEX_DIR / "index.json").read_text(encoding="utf-8"))
        catalog = {item["file_id"]: item for item in index["exact_byte_public_files"]}
        self.assertEqual(len(catalog), 714)
        current = index["current_public_availability"]
        self.assertEqual(current["exact_byte_output_associations"], 5755)
        self.assertEqual(current["exact_byte_output_cases_by_side_count"], {"0": 31, "1": 6, "2": 145})
        for case in index["cases"]:
            outputs = {engine: set() for engine in ("Emuera", "PyEmuera")}
            for match in case["original_output_matches"]:
                outputs[match["engine"]].update(match["public_file_ids"])
                for file_id in match["public_file_ids"]:
                    self.assertEqual(catalog[file_id]["sha256"], match["sha256"])
            self.assertEqual(case["shared_public_file_ids"], sorted(outputs["Emuera"] & outputs["PyEmuera"]))
        self.assertEqual(len(index["shared_public_files_across_sides"]), 2)

    def test_current_availability_combines_output_excerpt_and_map_files(self):
        index = json.loads((INDEX_DIR / "index.json").read_text(encoding="utf-8"))
        current = index["current_public_availability"]
        self.assertEqual(current["cases_with_saved_observation_pointer"], 115)
        self.assertEqual(current["cases_with_nonempty_saved_observation_excerpts"], 75)
        self.assertEqual(current["cases_with_case_map_reviewed_files"], 25)
        self.assertEqual(current["case_map_reviewed_file_references"], 86)
        self.assertEqual(current["cases_with_any_current_public_evidence"], 182)
        self.assertEqual(current["projection_only_cases"], 0)
        self.assertEqual(current["evidence_state_counts"], {
            "original_output_bytes": 70,
            "original_output_bytes+case_map_reviewed_files": 5,
            "original_output_bytes+saved_observation_excerpts": 59,
            "original_output_bytes+saved_observation_excerpts+case_map_reviewed_files": 4,
            "original_output_bytes+supporting_readback_files": 1,
            "original_output_bytes+supporting_readback_files+saved_observation_excerpts": 12,
            "path_redacted_output": 1,
            "path_redacted_output+supporting_readback_files": 4,
            "supporting_readback_files": 10,
            "supporting_readback_files+case_map_reviewed_files": 16,
        })

    def test_function_declaration_stops_link_both_original_py_streams(self):
        index = json.loads((INDEX_DIR / "index.json").read_text(encoding="utf-8"))
        page = (INDEX_DIR / "index.html").read_text(encoding="utf-8")
        with_originals = {case["case_id"]: case["function_declaration_streams"] for case in index["cases"]
                          if "function_declaration_streams" in case}
        self.assertEqual(set(with_originals), {
            "FUNCTION_METHOD_UNSAFE_OUTPUTLOG", "FUNCTIONS_METHOD_UNSAFE_OUTPUTLOG",
            "FUNCTION_OPPOSITE_RETURN_STRING", "FUNCTIONS_OPPOSITE_RETURN_NUMBER",
            "FUNCTION_TO_FUNCTIONS_CONFLICT",
        })
        for case_id, streams in with_originals.items():
            self.assertEqual({stream["stream"] for stream in streams}, {"stdout", "stderr"})
            for stream in streams:
                with self.subTest(case_id=case_id, stream=stream["stream"]):
                    expected = f"evidence/priority-output-sides-20261125/{case_id}/py.{stream['stream']}.bin"
                    self.assertEqual(stream["engine"], "PyEmuera")
                    self.assertEqual(stream["path"], expected)
                    self.assertEqual(hashlib.sha256((ROOT / expected).read_bytes()).hexdigest(), stream["sha256"])
                    self.assertIn(f'href="../../{expected}"', page)

    def test_frozen_array_readback_is_separate_from_historical_output_counts(self):
        index = json.loads((INDEX_DIR / "index.json").read_text(encoding="utf-8"))
        grouped = json.loads((INDEX_DIR / "grouped_html_data.json").read_text(encoding="utf-8"))
        provenance = json.loads((INDEX_DIR / "array_recovery_provenance.json").read_text(encoding="utf-8"))
        grouped_ids = {
            case["case_id"]
            for case in grouped["cases"]
            if case["family"] == "array_expression_or_method"
        }
        cases = {case["case_id"]: case for case in index["cases"]}
        readbacks = {
            case_id: case["recovered_array_readback"]
            for case_id, case in cases.items()
            if "recovered_array_readback" in case
        }
        self.assertEqual(len(grouped_ids), 20)
        self.assertEqual(set(readbacks), grouped_ids)
        self.assertEqual(
            index["current_public_availability"]["exact_byte_output_cases_by_side_count"],
            {"0": 31, "1": 6, "2": 145},
        )
        self.assertEqual(index["current_public_availability"]["exact_byte_output_unique_public_files"], 714)
        self.assertEqual(index["current_public_availability"]["exact_byte_output_associations"], 5755)
        current = index["current_public_availability"]["recovered_array_readback"]
        self.assertEqual(current["cases"], 20)
        self.assertEqual(current["cases_with_verified_shared_engine_input"], 20)
        self.assertEqual(current["bundled_case_files"], 80)
        self.assertEqual(current["pyemuera_diagnostic_counts"], {"E_ARGUMENT": 8, "E_INDEX": 12})
        self.assertEqual(current["native_value_marker_counts"], {"VALUE=0": 4, "VALUE=2": 8, "VALUE=8": 8})

        provenance_by_id = {case["case_id"]: case for case in provenance["cases"]}
        for case_id, readback in readbacks.items():
            with self.subTest(case_id=case_id):
                self.assertTrue(readback["input"]["same_input_for_both_engines"])
                self.assertEqual(readback["pyemuera"]["input_sha256"], readback["input"]["sha256"])
                self.assertEqual(readback["pyemuera"]["returncode"], 1)
                for artifact in (
                    readback["input"],
                    readback["native"]["log"],
                    readback["pyemuera"]["stdout"],
                    readback["pyemuera"]["stderr"],
                ):
                    path = ROOT / artifact["path"]
                    self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), artifact["sha256"])
                source = provenance_by_id[case_id]
                self.assertEqual(readback["input"]["archive_member"], source["pilot_fixture_member"])
                self.assertEqual(readback["input"]["native_run_input_member"], source["native_input_member"])
                self.assertEqual(readback["input"]["pyemuera_run_input_member"], source["py_input_member"])
                self.assertEqual(readback["native"]["archive_member"], source["native_log_member"])
                self.assertEqual(readback["pyemuera"]["stdout"]["archive_member"], source["stdout_member"])
                self.assertEqual(readback["pyemuera"]["stderr"]["archive_member"], source["stderr_member"])
                self.assertEqual(len(source["package_files"]), 4)
                self.assertEqual(
                    {item["engine"] for item in cases[case_id]["original_output_matches"]},
                    {"Emuera", "PyEmuera"},
                )

        html_page = (INDEX_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn("追加配列readback / Frozen array readback", html_page)
        self.assertIn("E_ARGUMENT", html_page)
        self.assertIn("E_INDEX", html_page)

    def test_redacted_diagnostics_preserve_case_links_and_stay_out_of_exact_counts(self):
        index = json.loads((INDEX_DIR / "index.json").read_bytes())
        exact_ids = {row["file_id"] for row in index["exact_byte_public_files"]}
        cases = [case for case in index["cases"] if case.get("path_redacted_outputs")]
        self.assertEqual(len(cases), 5)
        self.assertEqual(sum(len(case["path_redacted_outputs"]) for case in cases), 11)
        html = (INDEX_DIR / "index.html").read_text(encoding="utf-8")
        for case in cases:
            for row in case["path_redacted_outputs"]:
                raw = (ROOT / row["path"]).read_bytes()
                self.assertNotIn(row["file_id"], exact_ids)
                self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
                self.assertNotEqual(row["path_redaction"]["original_sha256"], row["sha256"])
                text = raw.decode("utf-16")
                self.assertNotRegex(text, r"(?i)[a-z]:[/\\]")
                self.assertEqual(text.count("<fixture>/"), row["path_redaction"]["replacements"])
                self.assertIn(row["path"].split("/", 2)[2], html)
        supporting = {
            row["file_id"]: row
            for case in index["cases"] for row in case["supporting_readback_files"]
            if "path_redaction" in row
        }
        self.assertEqual(set(supporting), {"REC0559", "REC0565"})
        for row in supporting.values():
            raw = (ROOT / row["path"]).read_bytes()
            json.loads(raw)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
            self.assertNotEqual(row["path_redaction"]["original_sha256"], row["sha256"])
            s = raw.decode("utf-8")
            self.assertNotRegex(s, r"(?i)[a-z]:[/\\]")
            self.assertEqual(s.count("<fixture>/"), row["path_redaction"]["replacements"])
            self.assertIn(row["path"].split("/", 2)[2], html)

    def test_recovered_original_outputs_are_linked_and_hash_verified(self):
        index = json.loads((INDEX_DIR / "index.json").read_text(encoding="utf-8"))
        recovered = [item for item in index["exact_byte_public_files"] if "/original-outputs/" in item["path"]]
        self.assertEqual(len(recovered), 156)
        for item in recovered:
            path = ROOT / item["path"]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])
        cases = {case["case_id"]: case for case in index["cases"]}
        for prefix, expected in (("EVENTDECL_BOUNDARY_", 10), ("METHODSTYLECHECK_PINNED_", 4), ("SAVEVAR_", 11)):
            self.assertEqual(sum(case_id.startswith(prefix) for case_id in cases), expected)
        self.assertTrue(cases["TRYJUMPLIST01"]["original_output_matches"])
        for case_id in [case_id for case_id in cases if case_id.startswith(("EVENTDECL_BOUNDARY_", "METHODSTYLECHECK_PINNED_", "SAVEVAR_"))] + ["TRYJUMPLIST01"]:
            case = cases[case_id]
            self.assertTrue(case["original_output_matches"] or case["supporting_readback_files"]
                            or case.get("path_redacted_outputs"))
        supporting_ids = {
            item["file_id"]
            for case in cases.values()
            for item in case["supporting_readback_files"]
        }
        self.assertEqual(len(supporting_ids), 22)
        event_cases = [case for case in cases.values() if case["event_declaration_records"]]
        self.assertEqual(len(event_cases), 10)
        event_records = [record for case in event_cases for record in case["event_declaration_records"]]
        self.assertEqual(len(event_records), 100)
        for record in event_records:
            path = ROOT / record["path"]
            self.assertEqual(__import__("hashlib").sha256(path.read_bytes()).hexdigest(), record["sha256"])
        for case in event_cases:
            self.assertEqual(sum(item["engine"] == "Emuera" for item in case["event_declaration_records"]), 6)
            self.assertEqual(sum(item["engine"] == "PyEmuera" for item in case["event_declaration_records"]), 4)
        for case in cases.values():
            for item in case["supporting_readback_files"]:
                path = ROOT / item["path"]
                self.assertEqual(__import__("hashlib").sha256(path.read_bytes()).hexdigest(), item["sha256"])
        html_page = (INDEX_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn("補助readback記録", html_page)
        self.assertIn("イベント宣言の側別記録", html_page)
        self.assertIn("元の判定", html_page)
        self.assertIn("index.json", html_page)
        self.assertIn("priority-182-readback-20261120/index.html", (ROOT / "index.html").read_text(encoding="utf-8"))

        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.hrefs = []

            def handle_starttag(self, tag, attrs):
                if tag == "a":
                    href = dict(attrs).get("href")
                    if href:
                        self.hrefs.append(href)

        links = Links()
        links.feed(html_page)
        for href in links.hrefs:
            parsed = urlsplit(href)
            target = INDEX_DIR / (parsed.path or "index.html")
            self.assertTrue(target.is_file(), href)
            if parsed.query:
                query = parse_qs(parsed.query, strict_parsing=True)
                self.assertEqual(set(query), {"case"}, href)
                self.assertEqual(len(query["case"]), 1, href)
                target_cases = json.loads((target.parent / "cases.json").read_text(encoding="utf-8"))
                case_ids = {case["case_id"] for case in target_cases["cases"]}
                self.assertIn(query["case"][0], case_ids, href)

    def test_semantic_scope_covers_all_fixed_cases(self):
        scope = json.loads((INDEX_DIR / "priority-182-scope.json").read_text(encoding="utf-8"))
        self.assertEqual(len(scope["cases"]), 182)
        self.assertEqual(sum(scope["semantic_scope_counts"].values()), 182)
        self.assertTrue(all(case["semantic_recheck_status"] == "audited" for case in scope["cases"]))


if __name__ == "__main__":
    unittest.main()
