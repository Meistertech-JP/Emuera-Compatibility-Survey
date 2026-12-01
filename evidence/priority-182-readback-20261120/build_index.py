"""Build the public traceability index for the fixed priority 182 cases."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from html import escape
import json
import runpy
from pathlib import Path, PurePosixPath
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCOPE_PATH = HERE / "priority-182-scope.json"
INDEX_PATH = HERE / "index.json"
HTML_PATH = HERE / "index.html"
CASE_MAP_PATH = Path("results/SURVEY_CASE_EVIDENCE_MAP.json")
STATUS_PATH = Path("results/SURVEY_EVIDENCE_STATUS.json")
SURVEY_PATH = Path("results/survey.json")
RUN_OUTPUT_PATH = Path("results/run-output-availability-2412.json")
RECOVERY_PATH = Path("evidence/case-observation-recovery-20261117/observations.jsonl")
RECOVERY_MANIFEST_PATH = Path("evidence/case-observation-recovery-20261117/manifest.json")
ORIGINAL_OUTPUT_RECOVERY_PATH = HERE / "original-output-recovery.json"
OBSERVATION_PATH = Path("evidence/saved-case-observations/observations.json")
EVIDENCE_INDEX_PATH = Path("results/evidence-index.json")
EXTRA_EVIDENCE_INDEX_PATH = Path("results/extra-evidence-index.json")
GROUPED_HTML_DATA_PATH = Path("evidence/priority-182-readback-20261120/grouped_html_data.json")
ARRAY_RECOVERY_PROVENANCE_PATH = Path("evidence/priority-182-readback-20261120/array_recovery_provenance.json")
ARRAY_RECOVERY_DIRECTORY = "array-readback-recovery-20261124"


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_pointer(value: object, pointer: str) -> object:
    current = value
    if pointer == "":
        return current
    if not pointer.startswith("/"):
        raise ValueError(f"Invalid JSON pointer: {pointer}")
    for component in pointer[1:].split("/"):
        component = component.replace("~1", "/").replace("~0", "~")
        current = current[int(component)] if isinstance(current, list) else current[component]
    return current


def verify_public_file(relative_path: str, expected_sha256: str) -> dict:
    path = PurePosixPath(relative_path)
    if path.is_absolute() or ".." in path.parts or "\\" in relative_path:
        raise ValueError(f"Unsafe public file path: {relative_path}")
    file_path = ROOT.joinpath(*path.parts)
    if not file_path.is_file() or sha256_file(file_path) != expected_sha256:
        raise ValueError(f"Public file reference does not match: {relative_path}")
    return {"path": relative_path, "sha256": expected_sha256}


def function_declaration_streams(case_id: str, map_row: dict, raw_assets: list) -> list[dict]:
    """Link already published case-specific streams outside the historical scope snapshot."""
    refs = map_row.get("recovered_evidence", {}).get("outputs", {}).get("PyEmuera", [])
    streams = []
    for ref in refs:
        item = raw_assets[ref]
        if item.get("source") != "function-declaration-boundaries-20261115":
            continue
        stream = item.get("role", "").removeprefix("historical_runtime_")
        if stream not in {"stdout", "stderr"}:
            continue
        expected_path = f"evidence/priority-output-sides-20261125/{case_id}/py.{stream}.bin"
        if item["path"] != expected_path or item.get("assignment") != "case_linked_output":
            raise ValueError(f"Ambiguous function-declaration stream: {case_id}")
        verified = verify_public_file(expected_path, item["sha256"])
        streams.append({**verified, "stream": stream, "engine": "PyEmuera"})
    if streams and sorted(item["stream"] for item in streams) != ["stderr", "stdout"]:
        raise ValueError(f"Incomplete function-declaration streams: {case_id}")
    return streams


def read_array_recovery(selected_cases: list[dict]) -> tuple[dict[str, dict], dict]:
    """Build a supplemental per-case view without changing historical output counts."""
    data = read_json(ROOT / GROUPED_HTML_DATA_PATH)
    provenance = read_json(ROOT / ARRAY_RECOVERY_PROVENANCE_PATH)
    array_rows = [
        row for row in data["cases"]
        if row.get("family") == "array_expression_or_method"
    ]
    provenance_rows = provenance.get("cases")
    if len(array_rows) != 20 or not isinstance(provenance_rows, list) or len(provenance_rows) != 20:
        raise ValueError("Frozen array readback must contain exactly 20 cases")

    case_ids = [row["case_id"] for row in array_rows]
    if len(set(case_ids)) != 20 or {row["case_id"] for row in provenance_rows} != set(case_ids):
        raise ValueError("Array readback provenance case IDs differ from the grouped data")
    selected_ids = {row["case_id"] for row in selected_cases}
    if not set(case_ids).issubset(selected_ids):
        raise ValueError("Array readback includes cases outside the fixed 182-case scope")

    archive = provenance["archive"]
    archive_sha256 = archive.get("sha256")
    if not isinstance(archive_sha256, str) or len(archive_sha256) != 64:
        raise ValueError("Frozen archive SHA-256 is missing")

    provenance_by_id = {row["case_id"]: row for row in provenance_rows}
    scope_by_id = {row["case_id"]: row for row in selected_cases}
    readback_by_case = {}
    diagnostic_counts = Counter()
    native_value_counts = Counter()
    for row in array_rows:
        case_id = row["case_id"]
        source = provenance_by_id[case_id]
        if scope_by_id[case_id].get("semantic_scope") != "grouped_regression":
            raise ValueError(f"Array readback case is outside the grouped-regression scope: {case_id}")
        if len(source.get("package_files", [])) != 4:
            raise ValueError(f"Array evidence file set is incomplete: {case_id}")
        package = {}
        for item in source["package_files"]:
            full_path = f"{HERE.relative_to(ROOT).as_posix()}/{item['file']}"
            public_file = verify_public_file(full_path, item["sha256"])
            if (ROOT / public_file["path"]).stat().st_size != item["size_bytes"]:
                raise ValueError(f"Array evidence file size differs: {case_id}")
            package[Path(item["file"]).name] = public_file

        fixture = package.get("input.ERB")
        native_log = package.get("emuera.log")
        py_stdout = package.get("pyemuera.stdout.bin")
        py_stderr = package.get("pyemuera.stderr.bin")
        if not all((fixture, native_log, py_stdout, py_stderr)):
            raise ValueError(f"Array evidence files are not named as expected: {case_id}")
        input_sha256 = row["input"]["sha256"]
        if fixture["sha256"] != input_sha256:
            raise ValueError(f"Recovered array fixture hash differs: {case_id}")
        historic_matches = scope_by_id[case_id]["identical_public_output_matches"]
        historic_by_engine = {
            engine: {group["sha256"] for group in historic_matches.get(engine, [])}
            for engine in ("Emuera", "PyEmuera")
        }
        if any(not historic_by_engine[engine] for engine in ("Emuera", "PyEmuera")):
            raise ValueError(f"Recovered array case was not historically linked on both sides: {case_id}")
        row_hashes = {item["label"]: item["sha256"] for item in row["hashes"]}
        if row_hashes.get("Emuera output") not in historic_by_engine["Emuera"]:
            raise ValueError(f"Recovered Native log differs from the historic output link: {case_id}")
        if row_hashes.get("PyEmuera output") not in historic_by_engine["PyEmuera"]:
            raise ValueError(f"Recovered PyEmuera stdout differs from the historic output link: {case_id}")

        archive_members = {item["label"]: item for item in row.get("archive_provenance", [])}
        required_members = {
            "Preserved source fixture",
            "Native run input",
            "PyEmuera run input",
            "Native emuera.log",
            "PyEmuera stdout",
            "PyEmuera stderr",
            "Execution receipt metadata, contents not copied",
        }
        if set(archive_members) != required_members:
            raise ValueError(f"Array archive-member provenance is incomplete: {case_id}")
        manifest_members = {
            item["label"]: (item["member"], item["sha256"])
            for item in source.get("archive_members", [])
        }
        grouped_members = {
            label: (item["member"], item["sha256"])
            for label, item in archive_members.items()
        }
        if manifest_members != grouped_members:
            raise ValueError(f"Array provenance records disagree: {case_id}")
        if any(item["sha256"] != input_sha256 for name, item in archive_members.items() if "input" in name.lower() or name == "Preserved source fixture"):
            raise ValueError(f"Native/PyEmuera array inputs do not share one SHA: {case_id}")

        evidence = {item["label_en"]: item for item in row["evidence"]}
        native_lines = evidence["Native retained log (case-specific lines)"]["lines_en"]
        stdout_lines = evidence["PyEmuera public run stdout (before diagnostic)"]["lines_en"]
        stderr_lines = evidence["PyEmuera public run stderr (decisive diagnostic)"]["lines_en"]
        native_value = next((line for line in native_lines if line.startswith("VALUE=")), None)
        diagnostic = row["execution_markers"]["diagnostic_line"]
        if native_value is None or not stderr_lines or stderr_lines[0] != diagnostic:
            raise ValueError(f"Case-specific array markers are missing: {case_id}")
        if stdout_lines != ["BEFORE"] or row["execution_markers"]["py_returncode"] != 1:
            raise ValueError(f"Array diagnostic does not follow the expected stop marker: {case_id}")
        diagnostic_code = diagnostic.split(": ", 2)[1].split(":", 1)[0]
        diagnostic_counts[diagnostic_code] += 1
        native_value_counts[native_value] += 1

        diagnostic_line_number = int(diagnostic.split(":", 2)[1])
        readback_by_case[case_id] = {
            "archive_sha256": archive_sha256,
            "input": {
                **fixture,
                "archive_member": archive_members["Preserved source fixture"]["member"],
                "native_run_input_member": archive_members["Native run input"]["member"],
                "pyemuera_run_input_member": archive_members["PyEmuera run input"]["member"],
                "same_input_for_both_engines": True,
            },
            "native": {
                "log": native_log,
                "archive_member": archive_members["Native emuera.log"]["member"],
                "sha256": native_log["sha256"],
                "value_marker": native_value,
                "lines": native_lines,
                "executable_sha256": row["input"]["native_executable_sha256"],
                "configuration_sha256": row["input"]["configuration_sha256"],
            },
            "pyemuera": {
                "package_sha256": row["input"]["pyz_sha256"],
                "returncode": row["execution_markers"]["py_returncode"],
                "stdout": {
                    **py_stdout,
                    "archive_member": archive_members["PyEmuera stdout"]["member"],
                    "lines": stdout_lines,
                },
                "stderr": {
                    **py_stderr,
                    "archive_member": archive_members["PyEmuera stderr"]["member"],
                    "lines": stderr_lines,
                    "diagnostic_code": diagnostic_code,
                    "diagnostic_line": diagnostic,
                    "diagnostic_line_number": diagnostic_line_number,
                    "cause": row["execution_markers"]["diagnostic_cause"],
                },
                "input_sha256": input_sha256,
            },
            "receipt_reference": archive_members["Execution receipt metadata, contents not copied"],
        }

    if dict(sorted(diagnostic_counts.items())) != {"E_ARGUMENT": 8, "E_INDEX": 12}:
        raise ValueError(f"Recovered array diagnostic counts differ: {diagnostic_counts}")
    if dict(sorted(native_value_counts.items())) != {"VALUE=0": 4, "VALUE=2": 8, "VALUE=8": 8}:
        raise ValueError(f"Recovered Native value markers differ: {native_value_counts}")

    availability = {
        "cases": len(readback_by_case),
        "cases_with_verified_shared_engine_input": len(readback_by_case),
        "cases_with_native_log_and_value_marker": len(readback_by_case),
        "cases_with_pyemuera_stdout_and_diagnostic": len(readback_by_case),
        "bundled_case_files": sum(len(row["package_files"]) for row in provenance_rows),
        "pyemuera_diagnostic_counts": dict(sorted(diagnostic_counts.items())),
        "native_value_marker_counts": dict(sorted(native_value_counts.items())),
        "archive_sha256": archive_sha256,
        "case_ids_sha256": hashlib.sha256(("\n".join(sorted(case_ids)) + "\n").encode("utf-8")).hexdigest(),
    }
    if availability["bundled_case_files"] != 80:
        raise ValueError("Recovered array evidence file count differs from 80")
    return readback_by_case, availability


def build_index() -> dict:
    scope = read_json(SCOPE_PATH)
    if scope.get("schema") != "priority-182-public-scope.v1":
        raise ValueError("Unknown priority scope schema")
    selected = scope.get("cases")
    if not isinstance(selected, list) or len(selected) != 182:
        raise ValueError("The priority scope must contain 182 cases")
    case_ids = [item.get("case_id") for item in selected]
    if any(not isinstance(case_id, str) for case_id in case_ids) or len(set(case_ids)) != 182:
        raise ValueError("Priority case IDs must be unique strings")
    if any(item.get("semantic_recheck_status") != "audited" for item in selected):
        raise ValueError("Every selected case must have an audited semantic readback")
    array_readbacks, array_readback_availability = read_array_recovery(selected)

    scope_counts: dict[str, int] = {}
    for item in selected:
        scope_name = item.get("semantic_scope")
        if not isinstance(scope_name, str) or not scope_name:
            raise ValueError("Every case needs a semantic scope")
        scope_counts[scope_name] = scope_counts.get(scope_name, 0) + 1

    public_output_files = scope.get("public_output_files")
    if not isinstance(public_output_files, list):
        raise ValueError("Public output-file catalog is missing")
    file_by_id = {}
    file_id_by_path = {}
    for item in public_output_files:
        file_id = item.get("file_id")
        path = item.get("path")
        digest = item.get("sha256")
        if not isinstance(file_id, str) or file_id in file_by_id:
            raise ValueError("Public output-file IDs must be unique strings")
        if not isinstance(path, str) or not isinstance(digest, str):
            raise ValueError("Public output-file records need a path and SHA-256")
        verified = verify_public_file(path, digest)
        if path in file_id_by_path:
            raise ValueError("Public output-file paths must be unique")
        file_by_id[file_id] = {"file_id": file_id, **verified}
        file_id_by_path[path] = file_id

    supporting_files = scope.get("supporting_readback_files", [])
    supporting_by_id = {}
    for item in supporting_files:
        file_id = item.get("file_id")
        if not isinstance(file_id, str) or file_id in supporting_by_id or file_id in file_by_id:
            raise ValueError("Supporting readback file IDs must be unique")
        verified = verify_public_file(item["path"], item["sha256"])
        supporting_by_id[file_id] = {"file_id": file_id, **verified}
    recovered_readback = read_json(ORIGINAL_OUTPUT_RECOVERY_PATH)
    redacted_files = {}
    redacted_links_by_case = {}
    supporting_links_by_case = {}
    output_receipts = set()
    for item in recovered_readback["original_output_recovery"]["files"]:
        file_id = item["file_id"]
        redaction = item.get("path_redaction")
        if redaction is None and file_id in file_by_id:
            catalog = file_by_id[file_id]
            if (item["path"], item["sha256"]) != (catalog["path"], catalog["sha256"]):
                raise ValueError("Recovered output receipt differs from its catalog file")
            output_receipts.update(
                (link["case_id"], link["engine"], link["readback_group_index"], file_id)
                for link in item["case_side_links"]
            )
        if redaction is not None:
            if file_id in file_by_id or file_id in redacted_files:
                raise ValueError("Redacted output must have a distinct catalog entry")
            verified = verify_public_file(item["path"], item["sha256"])
            encoding = "utf-8" if file_id in supporting_by_id else "utf-16"
            raw = (ROOT / verified["path"]).read_bytes().decode(encoding)
            if re.search(r"(?i)[a-z]:[/\\]", raw) or raw.count("<fixture>/") != redaction["replacements"]:
                raise ValueError("Redacted evidence contains an absolute path or differs from its redaction record")
            original = redaction["original_sha256"]
            if not re.fullmatch(r"[0-9a-f]{64}", original) or original == item["sha256"]:
                raise ValueError("Redacted evidence needs a distinct original SHA-256")
            redacted = {"file_id": file_id, **verified, "path_redaction": redaction}
            if file_id in supporting_by_id:
                supporting_by_id[file_id] = redacted
            else:
                redacted_files[file_id] = redacted
                for link in item["case_side_links"]:
                    if link["case_id"] not in case_ids or link["engine"] not in ("Emuera", "PyEmuera"):
                        raise ValueError("Redacted output refers to an unknown case or engine")
                    redacted_links_by_case.setdefault(link["case_id"], []).append({
                        **redacted, "engine": link["engine"],
                    })
                continue
        if file_id not in supporting_by_id:
            continue
        for link in item["case_side_links"]:
            case_links = supporting_links_by_case.setdefault(link["case_id"], {})
            case_links.setdefault(file_id, set()).add(link["engine"])
    event_records_by_case = {}
    for item in recovered_readback["event_declaration_records"]:
        verified = verify_public_file(item["path"], item["sha256"])
        event_records_by_case.setdefault(item["case_id"], []).append({
            "artifact_id": item["artifact_id"],
            **verified,
            "engine": item["engine"],
            "run": item["run"],
            "role": item["role"],
        })

    status = read_json(ROOT / STATUS_PATH)
    case_map_bytes = (ROOT / CASE_MAP_PATH).read_bytes()
    case_map_sha256 = hashlib.sha256(case_map_bytes).hexdigest()
    if status.get("map_sha256") != case_map_sha256:
        raise ValueError("The case map does not match its recorded hash")

    case_map = json.loads(case_map_bytes)
    survey = read_json(ROOT / SURVEY_PATH)
    run_rows = read_json(ROOT / RUN_OUTPUT_PATH)["cases"]
    recovery_rows = read_jsonl(ROOT / RECOVERY_PATH)
    observation_records = read_json(ROOT / OBSERVATION_PATH)["records"]
    evidence_entries = read_json(ROOT / EVIDENCE_INDEX_PATH)["entries"]
    extra_evidence_entries = read_json(ROOT / EXTRA_EVIDENCE_INDEX_PATH)["entries"]

    map_by_id = {row["case_id"]: (index, row) for index, row in enumerate(case_map["cases"])}
    run_by_id = {row["case_id"]: row for row in run_rows}
    recovery_by_id = {row["case_id"]: (line, row) for line, row in enumerate(recovery_rows, 1)}
    curated_case_ids = {
        entry["case_id"]
        for entry in evidence_entries + extra_evidence_entries
        if entry.get("case_id")
    }

    cases = []
    saved_observation_pointer_count = 0
    excerpt_case_count = 0
    map_file_case_count = 0
    map_file_reference_count = 0
    output_file_association_count = 0
    output_side_coverage = {"0": 0, "1": 0, "2": 0}
    evidence_state_counts: dict[str, int] = {}
    shared_files = []

    for scope_case in selected:
        case_id = scope_case["case_id"]
        if case_id not in map_by_id:
            raise ValueError(f"Priority case is absent from the public case map: {case_id}")
        if case_id not in recovery_by_id:
            raise ValueError(f"Priority case is absent from the 486-case recovery collection: {case_id}")
        if case_id in run_by_id:
            raise ValueError(f"Priority case unexpectedly belongs to the 2,412-case run-output set: {case_id}")

        map_index, map_row = map_by_id[case_id]
        recovery_line, recovery_row = recovery_by_id[case_id]
        if map_row.get("run_output_index_pointer") is not None:
            raise ValueError(f"Priority case has a conflicting run-output pointer: {case_id}")
        if set(map_row.get("reviewed_sides", [])) != {"Emuera", "PyEmuera"}:
            raise ValueError(f"Case-map reviewed_sides does not include both engines: {case_id}")
        if recovery_row.get("source_evidence_included") is not False:
            raise ValueError(f"486-case recovery row changed its evidence-availability state: {case_id}")
        if recovery_row.get("recovered"):
            raise ValueError(f"486-case recovery row has an unexpected recovered description: {case_id}")

        survey_pointer = map_row["survey_pointer"]
        survey_row = resolve_pointer(survey, survey_pointer)
        if survey_row.get("case_id") != case_id:
            raise ValueError(f"Survey pointer mismatch: {case_id}")
        if survey_row.get("scenario_verdict") != map_row.get("verdict"):
            raise ValueError(f"Survey verdict mismatch: {case_id}")

        observation = None
        observation_pointer = map_row.get("public_observation_pointer")
        excerpt_sides = map_row.get("public_excerpt_sides", [])
        if observation_pointer:
            observation_record = resolve_pointer({"records": observation_records}, observation_pointer)
            if observation_record.get("id") != case_id:
                raise ValueError(f"Saved-observation pointer mismatch: {case_id}")
            actual_sides = sorted({entry["engine"] for entry in observation_record.get("excerpts", []) if entry.get("text")})
            if actual_sides != excerpt_sides:
                raise ValueError(f"Saved-observation sides mismatch: {case_id}")
            saved_observation_pointer_count += 1
            observation = {
                "path": OBSERVATION_PATH.as_posix(),
                "pointer": observation_pointer,
                "nonempty_excerpt_sides": excerpt_sides,
            }
        elif excerpt_sides:
            raise ValueError(f"Excerpt sides lack a saved-observation pointer: {case_id}")
        if excerpt_sides:
            excerpt_case_count += 1

        map_files = []
        for engine, files in sorted(map_row.get("reviewed_public_files", {}).items()):
            for item in files:
                public_file = verify_public_file(item["path"], item["sha256"])
                map_files.append({"engine": engine, **public_file})
        if map_files:
            map_file_case_count += 1
            map_file_reference_count += len(map_files)

        readback_matches = scope_case.get("identical_public_output_matches", {})
        matched_sides = []
        output_matches = []
        side_file_ids = {}
        for engine in ("Emuera", "PyEmuera"):
            groups = readback_matches.get(engine, [])
            side_ids = set()
            seen_groups = set()
            for group in groups:
                group_index = group.get("readback_group_index")
                digest = group.get("sha256")
                file_ids = group.get("public_file_ids", [])
                if type(group_index) is not int or group_index < 0 or group_index in seen_groups:
                    raise ValueError(f"Invalid or duplicate readback group: {case_id}")
                seen_groups.add(group_index)
                if not isinstance(digest, str) or not file_ids:
                    raise ValueError(f"Original-output group has no public match: {case_id}")
                if len(file_ids) != len(set(file_ids)):
                    raise ValueError(f"Duplicate public file ID in one output group: {case_id}")
                output_file_ids = []
                for file_id in file_ids:
                    if file_id not in file_by_id or file_by_id[file_id]["sha256"] != digest:
                        raise ValueError(f"Original-output group does not match its public files: {case_id}")
                    output_file_ids.append(file_id)
                if not output_file_ids:
                    continue
                side_ids.update(output_file_ids)
                output_file_association_count += len(output_file_ids)
                output_matches.append({
                    "engine": engine,
                    "readback_group_index": group_index,
                    "sha256": digest,
                    "public_file_ids": output_file_ids,
                    "archive_attributed_file_ids": [
                        file_id for file_id in output_file_ids
                        if (case_id, engine, group_index, file_id) in output_receipts
                    ],
                })
            side_file_ids[engine] = side_ids
            if side_ids:
                matched_sides.append(engine)
        output_side_coverage[str(len(matched_sides))] += 1
        shared_ids = sorted(side_file_ids["Emuera"] & side_file_ids["PyEmuera"])
        if shared_ids != scope_case.get("shared_public_file_ids", []):
            raise ValueError(f"Shared both-side file list differs: {case_id}")
        for file_id in shared_ids:
            shared_files.append({"case_id": case_id, **file_by_id[file_id]})

        supporting_matches = []
        for file_id, registered_sides in sorted(supporting_links_by_case.get(case_id, {}).items()):
            supporting_matches.append({
                **supporting_by_id[file_id],
                "registered_sides": sorted(registered_sides),
            })

        channels = []
        if output_matches:
            channels.append("original_output_bytes")
        redacted_matches = redacted_links_by_case.get(case_id, [])
        if redacted_matches:
            channels.append("path_redacted_output")
        if supporting_matches:
            channels.append("supporting_readback_files")
        if excerpt_sides:
            channels.append("saved_observation_excerpts")
        if map_files:
            channels.append("case_map_reviewed_files")
        evidence_state = "+".join(channels) if channels else "projection_only"
        evidence_state_counts[evidence_state] = evidence_state_counts.get(evidence_state, 0) + 1
        function_streams = function_declaration_streams(case_id, map_row, case_map["raw_assets"])
        cases.append({
            "case_id": case_id,
            "semantic_recheck": {
                "status": scope_case["semantic_recheck_status"],
                "scope": scope_case["semantic_scope"],
            },
            "case_map": {
                "pointer": f"/cases/{map_index}",
                "survey_pointer": survey_pointer,
                "register_line": map_row["register_line"],
                "scenario_verdict": map_row["verdict"],
                "targets": map_row["targets"],
                "reviewed_sides": map_row["reviewed_sides"],
            },
            "case_recovery_486": {
                "path": RECOVERY_PATH.as_posix(),
                "line": recovery_line,
                "record_type": recovery_row.get("record_type"),
                "source_evidence_included": False,
                "recovered_description_present": False,
            },
            "saved_observation": observation,
            "case_map_reviewed_files": map_files,
            "original_output_matches": output_matches,
            **({"path_redacted_outputs": redacted_matches} if redacted_matches else {}),
            "supporting_readback_files": supporting_matches,
            "event_declaration_records": event_records_by_case.get(case_id, []),
            **({"function_declaration_streams": function_streams} if function_streams else {}),
            "shared_public_file_ids": shared_ids,
            "current_public_evidence_channels": channels,
            "current_public_evidence_state": evidence_state,
            **({"recovered_array_readback": array_readbacks[case_id]} if case_id in array_readbacks else {}),
        })

    scope_counts = scope["semantic_scope_counts"]
    if len(cases) != 182 or sum(scope_counts.values()) != 182:
        raise ValueError("Priority semantic scope count differs")
    expected_output_sides = scope.get("public_output_side_coverage")
    if not isinstance(expected_output_sides, dict):
        raise ValueError("Public output-side coverage is missing")
    if output_side_coverage != expected_output_sides or scope.get("public_output_side_coverage") != expected_output_sides:
        raise ValueError(f"Original-output side coverage changed: {output_side_coverage}")
    if output_file_association_count != scope.get("public_output_association_count"):
        raise ValueError("Original-output public file association count differs")
    if len(file_by_id) != scope.get("unique_public_output_files"):
        raise ValueError("Original-output public file catalog count differs")
    if (saved_observation_pointer_count, excerpt_case_count, map_file_case_count, map_file_reference_count) != (115, 75, 25, 86):
        raise ValueError("Existing case-map evidence channel counts changed")
    current_public_cases = sum(count for state, count in evidence_state_counts.items() if state != "projection_only")
    if current_public_cases != 182 or evidence_state_counts.get("projection_only", 0) != 0:
        raise ValueError("Combined current public evidence counts changed")
    if len(shared_files) != 2:
        raise ValueError("Shared both-side public file associations changed")
    scope_shared = {
        (item["case_id"], item["file_id"], item["path"], item["sha256"])
        for item in scope.get("shared_public_files_across_sides", [])
    }
    index_shared = {
        (item["case_id"], item["file_id"], item["path"], item["sha256"])
        for item in shared_files
    }
    if scope_shared != index_shared:
        raise ValueError("Shared comparison-file links differ from the public scope input")

    public_source_paths = [
        CASE_MAP_PATH, STATUS_PATH, SURVEY_PATH, RUN_OUTPUT_PATH, RECOVERY_PATH,
        RECOVERY_MANIFEST_PATH, OBSERVATION_PATH, EVIDENCE_INDEX_PATH,
        EXTRA_EVIDENCE_INDEX_PATH, GROUPED_HTML_DATA_PATH, ARRAY_RECOVERY_PROVENANCE_PATH,
        ORIGINAL_OUTPUT_RECOVERY_PATH.relative_to(ROOT),
    ]
    public_sources = {path.as_posix(): sha256_file(ROOT / path) for path in public_source_paths}
    return {
        "schema": "priority-182-public-evidence-index.v2",
        "scope": "Fixed 182-case semantic readback subset with historical and current public evidence separated.",
        "basis": {
            "source_revision": scope["source_revision"],
            "fixed_case_set_sha256": scope["fixed_case_set_sha256"],
            "case_id_order_sha256": scope["case_id_order_sha256"],
            "semantic_readback_summary_sha256": scope["semantic_readback_summary_sha256"],
            "original_output_readback_sha256": scope["original_output_readback_sha256"],
            "public_scope_file_sha256": sha256_file(SCOPE_PATH),
            "case_map_sha256": case_map_sha256,
        },
        "public_sources": public_sources,
        "historical_projection": {
            "priority_cases": len(cases),
            "case_map_links": len(cases),
            "case_recovery_486_links": len(cases),
            "map_reviewed_sides_both": sum(
                1 for case in cases
                if set(case["case_map"]["reviewed_sides"]) == {"Emuera", "PyEmuera"}
            ),
            "original_source_evidence_included": 0,
            "recovered_descriptions": 0,
        },
        "current_public_availability": {
            "exact_byte_output_cases_by_side_count": output_side_coverage,
            "exact_byte_output_associations": output_file_association_count,
            "exact_byte_output_unique_public_files": len(file_by_id),
            "path_redacted_output_files": len(redacted_files),
            "path_redacted_output_cases": len(redacted_links_by_case),
            "path_redacted_supporting_files": sum("path_redaction" in item for item in supporting_by_id.values()),
            "cases_with_saved_observation_pointer": saved_observation_pointer_count,
            "cases_with_nonempty_saved_observation_excerpts": excerpt_case_count,
            "cases_with_case_map_reviewed_files": map_file_case_count,
            "case_map_reviewed_file_references": map_file_reference_count,
            "cases_with_any_current_public_evidence": current_public_cases,
            "projection_only_cases": evidence_state_counts.get("projection_only", 0),
            "shared_public_files_linked_to_both_engine_sides": len(shared_files),
            "evidence_state_counts": dict(sorted(evidence_state_counts.items())),
            "recovered_array_readback": array_readback_availability,
        },
        "semantic_scope_counts": dict(sorted(scope_counts.items())),
        "exact_byte_public_files": [file_by_id[file_id] for file_id in sorted(file_by_id)],
        "shared_public_files_across_sides": shared_files,
        "limitations": [
            "The historical case map records both reader sides for all 182 cases. Its 486-case recovery rows are source-register projections and do not include the original source evidence.",
            "Current public availability is reported separately using exact-byte public files, saved observation excerpts, and case-map reviewed files.",
            "Path-redacted diagnostics retain the filename and message. Their published hashes and original hashes are recorded separately.",
            "Only relative public paths and file hashes are included. Internal source-path registrations are omitted.",
            "The semantic readback status and scope are summarized from a separately held readback summary. Its report files are not included here.",
            "An exact-byte public match or excerpt does not establish a fresh execution of the historical case or full engine compatibility.",
        ],
        "cases": cases,
    }


def encode_index(index: dict) -> bytes:
    return (json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def find_element_views(index: dict) -> dict[str, str]:
    """Read the condition-specific markers from the packaged historical runs."""
    adapter = ROOT / "evidence/observation-adapter-183-20261117/data"
    public = {item["sha256"]: ROOT / item["path"] for item in index["exact_byte_public_files"]}
    def artifact(digest):
        path = public.get(digest, adapter / "objects" / digest)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Historical artifact differs: {digest}")
        link = "../../" + path.relative_to(ROOT).as_posix()
        return raw, f'<a href="{escape(link, quote=True)}">{digest}</a>'

    priority = {case["case_id"] for case in index["cases"]}
    views = {}
    for line in (adapter / "cases.jsonl").read_text("utf-8").splitlines():
        case = json.loads(line)["record"]
        cid = case["case_id"]
        if cid not in priority or not cid.startswith("FIND_ELEMENT_STRING_PARENT_"):
            continue
        comparison = case["observation_points_and_comparison"]
        marker = comparison["condition"]["id"]
        initial = case["fixtures_and_initial_state"]
        raw, link = artifact(initial["inputs"]["ERB/MAIN.ERB"])
        source = raw.decode("utf-8-sig").splitlines()
        before = source.index("PRINTL BEFORE " + marker)
        init_lines = [f"ZZFSARR:{i} = {v}".rstrip() for i, v in enumerate(initial["array"])]
        init_lines += ["A=0", "B=0", "RESULT:0=777", "RESULTS:0 = FS_STRING_SENTINEL", "ZZFSOUT=888"]
        if source[before-len(init_lines):before] != init_lines:
            raise ValueError(f"Initial values differ: {cid}")
        snippet = "\n".join(source[before-len(init_lines):before+3])
        parts = ["<details><summary>条件別の入力・出力と引数の評価順 / Input, outputs and evaluation order</summary>",
                 f"<h3>ERB</h3>{link}<pre>{escape(snippet)}</pre>"]
        orders = {}
        for run in comparison["runs"]:
            raw, link = artifact(run["raw"]["sha256"])
            lines = raw.decode("utf-16" if raw.startswith(bytes.fromhex("fffe")) else "cp932").splitlines()
            if lines.count("BEFORE " + marker) != 1 or source[before+2] != run["target_statement"]:
                raise ValueError(f"Case marker or statement differs: {cid}")
            observed = [s for s in lines if s.startswith(tuple(
                f"{prefix} {marker} " for prefix in ("ARG", "AFTER", "EVAL", "ARRAY")))]
            expected = [f"ARG {marker} SLOT={e['slot']} COUNT={e['count_at_print']} ORDER={e['order_at_print']}"
                        for e in run["ARG_events"]]
            if [s for s in observed if s.startswith("ARG ")] != expected:
                raise ValueError(f"Historical evaluation order differs: {cid}")
            orders[run["mode"]] = " → ".join(s.split(" SLOT=", 1)[1].split()[0] for s in expected)
            after = [s for s in observed if s.startswith("AFTER ")]
            if bool(after) != run["AFTER"]:
                raise ValueError(f"Continuation differs: {cid}")
            post = run["poststate"]
            if isinstance(post, dict):
                sentinel = int(post["RESULTS"]["equals_initial_FS_STRING_SENTINEL"])
                expected_after = f"AFTER {marker} R={post['RESULT']} SK={sentinel} OUT={post['expression_local_ZZFSOUT']}"
                expected_eval = f"EVAL {marker} COUNT={post['helper_count']} ORDER={post['helper_order']}"
                expected_array = f"ARRAY {marker} [" + "|".join(post["array"]) + "]"
                if after != [expected_after] or expected_eval not in observed or expected_array not in observed:
                    raise ValueError(f"Poststate differs: {cid}")
            elif after or post != "UNOBSERVED":
                raise ValueError(f"Unrecognized state after error: {cid}")
            heading = {"native-01": "Emuera (1)", "native-02": "Emuera (2)", "public-01": "PyEmuera 3.0.0"}[run["mode"]]
            text = "\n".join(observed)
            parts.append(f"<h3>{heading}</h3>{link}<pre>{escape(text)}</pre>")
            if run["diagnostic"]:
                parts.append(f"<p>比較票の診断 / Recorded diagnostic</p><pre>{escape(run['diagnostic'])}</pre>")
        if orders["native-01"] != orders["native-02"] or orders["native-01"] == orders["public-01"]:
            raise ValueError(f"Recorded order difference is unsupported: {cid}")
        parts.insert(1, f"<p>引数の評価順 / Argument evaluation order: Emuera {orders['native-01']}, "
                        f"PyEmuera 3.0.0 {orders['public-01']}.</p>")
        views[cid] = "".join(parts) + "</details>"
    return views


def saved_diagnostic_views(index: dict) -> dict[str, str]:
    """Use the reviewed case tickets and their byte-verified, packaged artifacts."""
    packages = {
        "character-add-diagnostics-20261124": {"character_creation_diagnostics"},
        "arithmetic-diagnostics-20261124": {"sqrt_diagnostics"},
        "parser-input-diagnostics-20261124": {"getbit_diagnostics", "blank_input"},
    }
    scopes = {row["case_id"]: row["semantic_recheck"]["scope"] for row in index["cases"]}
    views = {}
    for package, wanted in packages.items():
        folder = ROOT / "evidence" / package
        for case in read_json(folder / "cases.json")["cases"]:
            cid = case["case_id"]
            if scopes.get(cid) not in wanted:
                continue
            parts = ["<details><summary>元の入力・両側の保存観測 / Original input and observations</summary>",
                     f"<p>{escape(case['summary_ja'])}</p><p lang=en>{escape(case['summary_en'])}</p>"]
            files = [("ERB", case["fixture"]), *case.get("additional_inputs", {}).items()]
            files.extend((f"{item['mode']} {item['role']}", item) for item in case["outputs"])
            for label, item in files:
                path = (folder / item["path"]).resolve()
                path.relative_to(folder)
                raw = path.read_bytes()
                if hashlib.sha256(raw).hexdigest() != item["sha256"]:
                    raise ValueError(f"Diagnostic record differs: {cid} {label}")
                text = raw.decode(item["encoding"])
                if label == "ERB" and text.splitlines() != case["input_lines"]:
                    raise ValueError(f"Diagnostic input lines differ: {cid}")
                href = "../../" + path.relative_to(ROOT).as_posix()
                parts.append(f'<h3>{escape(label)}</h3><a href="{escape(href, quote=True)}">{item["sha256"]}</a>'
                             f'<pre>{escape(text)}</pre>')
            views[cid] = "".join(parts) + "</details>"
    if views.keys() != {cid for cid, scope in scopes.items() if any(scope in wanted for wanted in packages.values())}:
        raise ValueError("Missing diagnostic case ticket")
    return views


def encode_html(index: dict) -> bytes:
    def file_links(items: list[dict]) -> str:
        links = []
        for item in items:
            path = item["path"]
            bundle_prefix = "evidence/priority-182-readback-20261120/"
            href = path[len(bundle_prefix):] if path.startswith(bundle_prefix) else f"../../{path}"
            label = escape(item.get("label") or item["file_id"])
            digest = escape(item["sha256"][:12])
            links.append(f'<a href="{escape(href, quote=True)}">{label}</a> <code>{digest}</code>')
        return "<br>".join(links) if links else "—"

    def array_readback_html(item: dict | None) -> str:
        if item is None:
            return "—"
        files = [
            {"file_id": "array-input", "label": "入力 ERB", **item["input"]},
            {"file_id": "array-native", "label": "Emuera log", **item["native"]["log"]},
            {"file_id": "array-py-stdout", "label": "PyEmuera stdout", **item["pyemuera"]["stdout"]},
            {"file_id": "array-py-stderr", "label": "PyEmuera stderr", **item["pyemuera"]["stderr"]},
        ]
        diagnostic = item["pyemuera"]["stderr"]
        member_rows = [
            (item["input"]["archive_member"], item["input"]["sha256"]),
            (item["native"]["archive_member"], item["native"]["sha256"]),
            (item["pyemuera"]["stdout"]["archive_member"], item["pyemuera"]["stdout"]["sha256"]),
            (item["pyemuera"]["stderr"]["archive_member"], item["pyemuera"]["stderr"]["sha256"]),
        ]
        member_html = "<br>".join(
            f'<code>{escape(member)}</code> <code>{escape(digest[:12])}</code>'
            for member, digest in member_rows
        )
        return (
            "<details><summary>追加配列readback / Frozen array readback</summary>"
            f"{file_links(files)}"
            f'<p>Native {escape(item["native"]["value_marker"])} · '
            f'PyEmuera {escape(diagnostic["diagnostic_code"])} line '
            f'{diagnostic["diagnostic_line_number"]}</p>'
            f"<details><summary>Frozen archive members</summary>{member_html}</details>"
            "</details>"
        )

    search_conditions = find_element_views(index)
    grouped = runpy.run_path(str(HERE / "grouped_html.py"))["grouped_html_views"](index, inline=True)
    save_bundle = "priority-savevar-corrupt-readback-20261124"
    save_cases = {row["case_id"] for row in json.loads(
        (HERE.parent / save_bundle / "cases.json").read_bytes())["cases"]}
    diagnostics = saved_diagnostic_views(index)
    comparisons = {}
    for filename in (
        "convert-readback.json",
        "argument-order-readback.json",
        "divmod-readback.json",
        "printpalam-readback.json",
        "money-readback.json",
        "search-and-compare-readback.json",
        "control-style-readback.json",
        "methodstyle-readback.json",
        "alignment-readback.json",
        "arraysort-readback.json",
        "color-conditions-readback.json",
        "varsize-readback.json",
    ):
        batch = read_json(HERE / filename)
        if comparisons.keys() & batch.keys():
            raise ValueError(f"Duplicate decoded comparison in {filename}")
        comparisons.update(batch)
    if not comparisons.keys() <= {case["case_id"] for case in index["cases"]}:
        raise ValueError("Unknown case in decoded comparisons")

    def comparison_html(comparison):
        parts = ["<details><summary>入力・両側の出力・比較理由 / Input, outputs and finding</summary>",
                 f"<p>{escape(comparison['reason_ja'])}</p><p lang=en>{escape(comparison['reason_en'])}</p>"]
        for excerpt in comparison.get("native_warning_excerpts", []):
            parts.append(f"<h3>{escape(excerpt['label'])}</h3><p>警告行抜粋（実行フォルダーを &lt;RUN&gt; と表記）"
                         " / Warning excerpt with run directory replaced by &lt;RUN&gt;</p>"
                         f"<pre>{escape(excerpt['text'])}</pre><p>原ログ / Original log SHA-256 "
                         f"<code>{escape(excerpt['original_sha256'])}</code></p>")
        if screen := comparison.get("screen"):
            path = (ROOT / screen["path"]).resolve()
            relative = path.relative_to(ROOT).as_posix()
            if path.suffix.lower() != ".bmp" or hashlib.sha256(path.read_bytes()).hexdigest() != screen["sha256"]:
                raise ValueError("Native display capture differs")
            image_url = escape("../../" + relative, quote=True)
            lines = escape("\n".join(screen["lines"]))
            parts.append(f'<h3>Emuera</h3><pre>{lines}</pre><details><summary>保存画面 / Saved screen</summary>'
                         f'<img loading="lazy" style="max-width:100%" src="{image_url}" alt="Emuera">'
                         f'<br><a href="{image_url}">{screen["sha256"]}</a></details>')
        for record in comparison["records"]:
            text = record["text"]
            encoding = record["encoding"]
            if encoding == "utf-16-le-bom":
                raw = bytes.fromhex("fffe") + text.encode("utf-16-le")
            elif encoding in ("utf-8", "utf-8-sig", "cp932"):
                raw = text.encode(encoding)
            else:
                raise ValueError("Unknown readback encoding")
            if hashlib.sha256(raw).hexdigest() != record["source_sha256"]:
                raise ValueError("Decoded comparison does not reproduce its recorded bytes")
            parts.append(f"<h3>{escape(record['label'])}</h3><code>{record['source_sha256']}</code>"
                         f"<pre>{escape(text)}</pre>")
        return "".join(parts) + "</details>"

    rows = []
    output_catalog = {item["file_id"]: item for item in index["exact_byte_public_files"]}
    for case in index["cases"]:
        outputs = {"Emuera": [], "PyEmuera": []}
        byte_matches = {"Emuera": {}, "PyEmuera": {}}
        for match in case["original_output_matches"]:
            engine = match["engine"]
            attributed = set(match["archive_attributed_file_ids"])
            for file_id in match["public_file_ids"]:
                if file_id in attributed:
                    outputs[engine].append(output_catalog[file_id])
                else:
                    byte_matches[engine][file_id] = output_catalog[file_id]
        for output in case.get("path_redacted_outputs", []):
            outputs[output["engine"]].append({
                **output,
                "label": f"{output['file_id']} パス伏字 / path redacted",
            })
        for stream in case.get("function_declaration_streams", []):
            outputs["PyEmuera"].append({**stream, "label": f"PyEmuera {stream['stream']} — 原バイト / original bytes"})
        verdict = escape(case["case_map"]["scenario_verdict"])
        scope = escape(case["semantic_recheck"]["scope"])
        scope += search_conditions.get(case["case_id"], "") + diagnostics.get(case["case_id"], "")
        scope += grouped.get(case["case_id"], "")
        if case["case_id"] in save_cases:
            case_id = escape(case["case_id"], quote=True)
            scope += (f'<p><a href="../{save_bundle}/index.html?case={case_id}">'
                      '入力・両エンジンの観測・比較 / Inputs, observations and comparison</a></p>')
        if case["case_id"] in comparisons:
            scope += comparison_html(comparisons[case["case_id"]])
        scope += array_readback_html(case.get("recovered_array_readback"))
        support = file_links([
            {**item, "label": f"{item['file_id']} パス伏字 / path redacted"}
            if "path_redaction" in item else item
            for item in case["supporting_readback_files"]
        ])
        event_records = file_links([
            {
                **item,
                "file_id": item["artifact_id"],
                "label": f"{item['artifact_id']} {item['engine']} {item['run']} {item['role']}",
            }
            for item in case["event_declaration_records"]
        ])
        cells = {}
        for engine in outputs:
            cells[engine] = file_links(outputs[engine])
            copies = list(byte_matches[engine].values())
            if copies:
                cells[engine] += ('<details><summary>SHA一致の別パス / SHA-matched references'
                                  f' · {len(copies)}</summary>{file_links(copies)}</details>')
        rows.append(
            f'<tr id="{escape(case["case_id"], quote=True)}"><th>' f"{escape(case['case_id'])}</th><td>{verdict}</td><td>{scope}</td>"
            f"<td>{cells['Emuera']}</td><td>{cells['PyEmuera']}</td>"
            f"<td>{support}</td><td>{event_records}</td></tr>"
        )

    availability = index["current_public_availability"]
    coverage = availability["exact_byte_output_cases_by_side_count"]
    document = f'''<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>優先182件の証拠索引 / Priority 182 evidence</title>
<style>body{{font:16px/1.6 system-ui,sans-serif;max-width:100rem;margin:2rem auto;padding:0 1rem;color:#182a3a}}table{{border-collapse:collapse;width:100%;font-size:.9rem}}th,td{{border:1px solid #bccddb;padding:.45rem;text-align:left;vertical-align:top}}th{{background:#eef4f8}}code{{font-size:.78rem;overflow-wrap:anywhere}}a{{color:#07568f}}</style>
<h1>優先182件の公開証拠 / Priority 182 public evidence</h1>
<p>元の有限範囲判定、意味的再照合の範囲、両エンジンの保存出力と補助記録をケース別に示します。原バイトで照合できる出力は両側{coverage['2']}件、片側{coverage['1']}件、該当なし{coverage['0']}件です。診断ログ{availability['path_redacted_output_files']}ファイルは絶対パス部分を伏せて掲載しています。</p>
<p>「SHA一致の別パス」は内容を照合できる参照です。実行との対応は、元の比較票やアーカイブのケース別記録で確認できます。 / SHA-matched references verify file content. Run attribution is documented by the original comparisons or case-specific archive records.</p>
<p>別枠の凍結配列readbackは{availability['recovered_array_readback']['cases']}件です。これらは既存182件のうち20件で、歴史的な両側出力146件にすでに含まれます。追加80ファイルはケース固有の入力・診断確認用で、側別の歴史集計には加算していません。保存ファイルは再実行結果や完全互換性の証明ではありません。</p>
<p><a href="index.json">機械可読索引</a> · <a href="priority-182-scope.json">対象範囲とSHA-256</a> · <a href="README.ja.md">説明と制限</a></p>
<table><thead><tr><th>Case</th><th>元の判定</th><th>再照合範囲</th><th>Emuera出力</th><th>PyEmuera出力</th><th>補助readback記録</th><th>イベント宣言の側別記録</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
</html>'''
    # Embedded historical logs may carry CRLF and significant trailing spaces.
    # Normalize the HTML container while preserving displayed whitespace.
    document = document.replace("\r\n", "\n").replace("\r", "\n")
    document = re.sub(r" +(?=\n|</pre>)", lambda match: "&#32;" * len(match.group()), document)
    return (document + "\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the committed index without writing it")
    args = parser.parse_args()
    expected = encode_index(build_index())
    expected_html = encode_html(json.loads(expected))
    if args.check:
        if not INDEX_PATH.is_file() or INDEX_PATH.read_bytes() != expected:
            raise SystemExit("priority 182 index is missing or stale")
        if not HTML_PATH.is_file() or HTML_PATH.read_bytes() != expected_html:
            raise SystemExit("priority 182 HTML index is missing or stale")
        print("priority 182 JSON and HTML indexes: OK")
        return 0
    INDEX_PATH.write_bytes(expected)
    HTML_PATH.write_bytes(expected_html)
    print("priority 182 JSON and HTML indexes: written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
