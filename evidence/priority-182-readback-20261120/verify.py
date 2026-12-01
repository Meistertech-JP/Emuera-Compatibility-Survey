"""Verify the public priority 182 index against the included survey data."""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD_PATH = HERE / "build_index.py"


def load_builder():
    spec = importlib.util.spec_from_file_location("priority_182_build_index", BUILD_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load the index builder")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify() -> dict:
    builder = load_builder()
    expected = builder.encode_index(builder.build_index())
    index_path = HERE / "index.json"
    if not index_path.is_file() or index_path.read_bytes() != expected:
        raise ValueError("priority 182 index is missing or stale")
    index = builder.read_json(index_path)
    if not (HERE / "index.html").is_file() or (HERE / "index.html").read_bytes() != builder.encode_html(index):
        raise ValueError("priority 182 HTML index is missing or stale")

    scope_path = HERE / "priority-182-scope.json"
    scope_bytes = scope_path.read_bytes()
    if index["basis"]["public_scope_file_sha256"] != builder.hashlib.sha256(scope_bytes).hexdigest():
        raise ValueError("Public scope input hash mismatch")

    absolute_path = re.compile(r"(?i)(?:\b[a-z]:[\\/]|\\\\[^\\/\s]+[\\/])")

    def scan(value):
        if isinstance(value, str):
            if absolute_path.search(value):
                raise ValueError("Absolute path found in the public index")
        elif isinstance(value, list):
            for item in value:
                scan(item)
        elif isinstance(value, dict):
            for key, item in value.items():
                scan(key)
                scan(item)

    scan(index)
    scan(builder.read_json(scope_path))

    historical = index["historical_projection"]
    current = index["current_public_availability"]
    if historical["priority_cases"] != 182 or historical["case_map_links"] != 182:
        raise ValueError("Historical case-map coverage differs")
    if historical["case_recovery_486_links"] != 182 or historical["map_reviewed_sides_both"] != 182:
        raise ValueError("Historical 486 projection coverage differs")
    if current["exact_byte_output_cases_by_side_count"] != {"0": 31, "1": 6, "2": 145}:
        raise ValueError("Current exact-byte side coverage differs")
    if current["exact_byte_output_unique_public_files"] != 714 or current["exact_byte_output_associations"] != 5755:
        raise ValueError("Current exact-byte public-file coverage differs")
    if current["path_redacted_output_files"] != 11 or current["path_redacted_output_cases"] != 5:
        raise ValueError("Path-redacted diagnostic coverage differs")
    if current["path_redacted_supporting_files"] != 2:
        raise ValueError("Path-redacted supporting file coverage differs")
    if current["cases_with_any_current_public_evidence"] != 182 or current["projection_only_cases"] != 0:
        raise ValueError("Combined current evidence coverage differs")
    if current["shared_public_files_linked_to_both_engine_sides"] != 2:
        raise ValueError("Shared comparison-file coverage differs")
    if len(index["shared_public_files_across_sides"]) != 2:
        raise ValueError("Shared public file mappings are missing")
    array_readback = current.get("recovered_array_readback", {})
    if array_readback.get("cases") != 20 or array_readback.get("bundled_case_files") != 80:
        raise ValueError("Frozen array readback coverage differs")
    if array_readback.get("pyemuera_diagnostic_counts") != {"E_ARGUMENT": 8, "E_INDEX": 12}:
        raise ValueError("Frozen array diagnostic coverage differs")
    if array_readback.get("native_value_marker_counts") != {"VALUE=0": 4, "VALUE=2": 8, "VALUE=8": 8}:
        raise ValueError("Frozen array Native value-marker coverage differs")
    array_cases = [case for case in index["cases"] if case.get("recovered_array_readback")]
    if len(array_cases) != 20:
        raise ValueError("Per-case frozen array readback links differ")
    for case in array_cases:
        readback = case["recovered_array_readback"]
        if not readback["input"]["same_input_for_both_engines"]:
            raise ValueError(f"Array inputs differ across engines: {case['case_id']}")
        if readback["pyemuera"]["returncode"] != 1:
            raise ValueError(f"PyEmuera diagnostic stop status differs: {case['case_id']}")
    return {"historical_projection": historical, "current_public_availability": current}


def main() -> int:
    result = verify()
    historical = result["historical_projection"]
    current = result["current_public_availability"]
    print("priority 182 traceability: OK")
    print(f"historical_map={historical['case_map_links']} historical_486={historical['case_recovery_486_links']} reviewed_both_sides={historical['map_reviewed_sides_both']}")
    print(f"current_exact_output_sides={current['exact_byte_output_cases_by_side_count']} unique_public_files={current['exact_byte_output_unique_public_files']} associations={current['exact_byte_output_associations']}")
    print(f"frozen_array_readback={current['recovered_array_readback']['cases']} bundled_case_files={current['recovered_array_readback']['bundled_case_files']} diagnostics={current['recovered_array_readback']['pyemuera_diagnostic_counts']}")
    print(f"current_cases_with_public_evidence={current['cases_with_any_current_public_evidence']} projection_only={current['projection_only_cases']} shared_both_sides={current['shared_public_files_linked_to_both_engine_sides']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
