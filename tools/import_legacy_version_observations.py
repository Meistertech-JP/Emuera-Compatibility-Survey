"""Historical import adapters for the preserved version-observation index."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from version_observations import (
    ARCHIVED_OBSERVATION, FRESH_RUN, INDEX_REL, IndexError_, NATIVE, NATIVE_SHA,
    PY300, PY300_SHA, PY310, RECORDED_VALUE, ROW_SCHEMA, SAVED_PROJECTION, SAVED_RUN,
    VM_REPLAY, _digest_file, _loads, _safe_path, demand, load_engines,
)


def _pointer(path, role, sha256=None, size=None, json_pointer=None):
    entry = {"path": path, "role": role}
    if sha256:
        entry["sha256"] = sha256
    if size is not None:
        entry["bytes"] = size
    if json_pointer:
        entry["json_pointer"] = json_pointer
    return entry


def _file_pointer(entry, role=None):
    """Normalize a source file record {path, sha256, bytes|size, label|role}."""
    return _pointer(
        entry["path"],
        role or entry.get("label") or entry.get("role") or "input",
        sha256=entry.get("sha256"),
        size=entry.get("bytes", entry.get("size")),
    )


def _row(case_id, collection, side, recorded_as, engine, engine_kind,
         engine_sha256, engine_label, evidence_path, source_pointer, pointers,
         scope, historical_verdict, details):
    original = []
    for entry in pointers:
        if entry["path"] not in original:
            original.append(entry["path"])
    return {
        "row_schema": ROW_SCHEMA,
        "row_id": "%s:%s:%s" % (collection, case_id, side),
        "case_id": case_id,
        "collection": collection,
        "side": side,
        "recorded_as": recorded_as,
        "engine": engine,
        "engine_kind": engine_kind,
        "engine_sha256": engine_sha256,
        "engine_label": engine_label,
        "evidence_path": evidence_path,
        "source_pointer": source_pointer,
        "original_paths": original,
        "pointers": pointers,
        "scope": scope,
        "historical_verdict": historical_verdict,
        "details": details,
    }


def _collection_rows(root, name):
    relative = "evidence/%s/index.json" % name
    path = _safe_path(root, relative)
    demand(path is not None, "missing collection index: %s" % relative)
    return _loads(path.read_bytes()), relative


def _shared_input_pointers(files):
    return [_file_pointer(entry) for key, entry in files.items()
            if key.startswith("input:")]


def _join_by_sha(files, sha):
    for entry in files:
        if entry.get("sha256") == sha:
            return _file_pointer(entry)
    return None


def _label_pointers(files, prefixes):
    picked = []
    for entry in files:
        label = entry.get("label") or entry.get("role") or ""
        if any(label.startswith(p) for p in prefixes):
            picked.append(_file_pointer(entry))
    return picked


def _dedupe(pointers):
    seen = set()
    result = []
    for entry in pointers:
        key = (entry["path"], entry.get("sha256"))
        if key in seen:
            continue
        seen.add(key)
        result.append(entry)
    return result


def _rows_current_three_engine(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    rows = []
    for case_id, case in data["cases"].items():
        family = case["family"]
        launch = data["launches"][case["launch"]]
        inputs = _shared_input_pointers(launch["files"])
        markers = case["markers"]
        shared_markers = not isinstance(markers, dict)
        if family == "wait":
            sides = ("native", "release", "candidate")
            native_as = ARCHIVED_OBSERVATION
        else:
            sides = ("native", "saved_native", "release", "candidate") \
                if family == "invocation" else ("native", "release", "candidate")
            native_as = FRESH_RUN
        for side in sides:
            if side == "native":
                engine, sha, kind = NATIVE, engines["native"], "native"
                prefix = ("native.",)
            elif side == "saved_native":
                engine, sha, kind = NATIVE, engines["native"], "native"
                prefix = ()
            elif side == "release":
                engine, sha, kind = PY300, engines["release"], "pyemuera"
                prefix = ("public.",)
            else:
                engine, sha, kind = PY310, engines["candidate"], "pyemuera"
                prefix = ("candidate.",)
            side_files = launch["files"]
            pointers = list(inputs) + [
                _file_pointer(entry, role=key) for key, entry in side_files.items()
                if any(key.startswith(p) for p in prefix)
            ]
            recorded_as = native_as if side == "native" else (
                SAVED_PROJECTION if side == "saved_native" else FRESH_RUN)
            details = {
                "family": family,
                "launch": case["launch"],
                "markers": markers if shared_markers else markers[side],
            }
            if family == "wait" and side == "native":
                details["wait_original_input_provenance"] = data.get(
                    "wait_original_input_provenance", {})
            if family == "wait":
                details["stage"] = case.get("stage")
            if case.get("public_diagnostic_code") is not None and side == "release":
                details["public_diagnostic_code"] = case["public_diagnostic_code"]
            if side == "saved_native":
                details["basis_archive_sha256"] = data["basis_archive_sha256"]
            rows.append(_row(
                case_id, "evidence/%s" % name, side, recorded_as, engine, kind,
                sha, side, index_path, "/cases/%s" % case_id, _dedupe(pointers),
                case.get("scope"), case.get("historical_verdict"), details))
    return rows


def _rows_input239(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    rows = []
    for case_id, case in data["cases"].items():
        inputs = [_file_pointer(entry) for entry in case["inputs"].values()]
        for index, run in enumerate(case["native"], start=1):
            rows.append(_row(
                case_id, "evidence/%s" % name, "native-%d" % index, FRESH_RUN,
                NATIVE, "native", engines["native"], "native", index_path,
                "/cases/%s/native/%d" % (case_id, index - 1),
                _dedupe(inputs + [_file_pointer(entry) for entry in run["files"]]),
                None, case.get("historical_verdict"), {
                    "run_id": run["run_id"],
                    "started_utc": run["started_utc"],
                    "wait_ms": run["wait_ms"],
                    "values": run["values"],
                    "native_natural_exit_observed": run["native_natural_exit_observed"],
                }))
        for side in ("public", "candidate"):
            run = case["cli"][side]
            engine = PY300 if side == "public" else PY310
            sha = engines["public"] if side == "public" else engines["candidate"]
            pointers = inputs + [_file_pointer(entry, role=key)
                                 for key, entry in run["streams"].items()]
            rows.append(_row(
                case_id, "evidence/%s" % name, side, FRESH_RUN, engine,
                "pyemuera", sha, side, index_path, "/cases/%s/cli/%s" % (case_id, side),
                _dedupe(pointers), None, case.get("historical_verdict"), {
                    "started_utc": run["started_utc"],
                    "returncode": run["returncode"],
                }))
    return rows


def _rows_array_range(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    scope = data.get("scope")
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        native_ptrs = _label_pointers(files, ("Emuera1824+v24 OUTPUTLOG", "ERB", "emuera.config"))
        rows.append(_row(
            case_id, "evidence/%s" % name, "native", ARCHIVED_OBSERVATION,
            NATIVE, "native", NATIVE_SHA, "native", index_path,
            "/cases/%s/native_values" % case_id, _dedupe(native_ptrs), scope,
            case.get("historical_verdict"),
            {"native_values": case.get("native_values")}))
        for side, engine, sha in (("public", PY300, engines["public"]),
                                  ("current", PY310, engines["current"])):
            run = case["runs"][side]
            pointers = list(_label_pointers(files, ("ERB", "emuera.config")))
            for key in ("stdout_sha256", "stderr_sha256", "outputlog_sha256"):
                if run.get(key):
                    joined = _join_by_sha(files, run[key])
                    if joined:
                        pointers.append(joined)
            details = {key: run[key] for key in (
                "start_utc", "end_utc", "argv_options", "stdin_hex",
                "exit", "values", "completion_marker", "native_outputlog_equal",
                "outputlog_sha256", "stdout_sha256", "stderr_sha256",
                "archived_public_stdout_equal", "archived_public_stderr_equal")}
            rows.append(_row(
                case_id, "evidence/%s" % name, side, FRESH_RUN, engine,
                "pyemuera", sha, side, index_path, "/cases/%s/runs/%s" % (case_id, side),
                _dedupe(pointers), scope, case.get("historical_verdict"), details))
    return rows


def _rows_active_key_foreground(root, name):
    data, index_path = _collection_rows(root, name)
    rows = []
    for case_id, case in data["cases"].items():
        engines = case["engine_sha256"]
        pointers = [_file_pointer(entry) for entry in case["files"]]
        for side in ("native", "public", "candidate"):
            run = case["runs"][side]
            engine = NATIVE if side == "native" else (
                PY300 if side == "public" else PY310)
            kind = "native" if side == "native" else "pyemuera"
            rows.append(_row(
                case_id, "evidence/%s" % name, side, FRESH_RUN, engine, kind,
                engines[side], side, index_path, "/cases/%s/runs/%s" % (case_id, side),
                _dedupe(pointers), None, case.get("historical_verdict"), run))
    return rows


def _rows_active_key_current(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        native_files = _label_pointers(files, ("ERB/", "emuera.config", "Native log"))
        for index, sample in enumerate(case["native_sample_summary"], start=1):
            rows.append(_row(
                case_id, "evidence/%s" % name, "native-%d" % index, FRESH_RUN,
                NATIVE, "native", NATIVE_SHA, "native", index_path,
                "/cases/%s/native_sample_summary/%d" % (case_id, index - 1),
                _dedupe(native_files), None, case.get("historical_verdict"),
                dict(sample, function=case.get("function"), kind=case.get("kind"))))
        for side in ("3.0.0", "3.1.0.dev1"):
            run = case["redirected_runs"][side]
            engine = PY300 if side == "3.0.0" else PY310
            pointers = list(_label_pointers(files, ("ERB/", "emuera.config")))
            for stream in ("stdout", "stderr"):
                joined = _join_by_sha(files, run["streams"][stream])
                if joined:
                    pointers.append(joined)
            rows.append(_row(
                case_id, "evidence/%s" % name, side.replace(".", "-"), FRESH_RUN,
                engine, "pyemuera", engines[side], side, index_path,
                "/cases/%s/redirected_runs/%s" % (case_id, side),
                _dedupe(pointers), None, case.get("historical_verdict"), {
                    "returncode": run["returncode"],
                    "utc": run["utc"],
                    "command": run["command"],
                    "same_active_host_comparison": case.get("same_active_host_comparison"),
                }))
    return rows


def _rows_printwait(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        for index in (1, 2):
            native_ptrs = _label_pointers(
                files, ("%s/new/native-%d-" % (case_id, index),))
            if not native_ptrs:
                continue
            rows.append(_row(
                case_id, "evidence/%s" % name, "native-%d" % index,
                ARCHIVED_OBSERVATION, NATIVE, "native", NATIVE_SHA, "native",
                index_path, "/cases/%s/files" % case_id, _dedupe(native_ptrs),
                None, case.get("historical_verdict"), {
                    "native_followup_markers": case.get("native_followup_markers"),
                    "native_natural_exit_observed": case.get("native_natural_exit_observed"),
                }))
        for side in ("public-eof", "public-enter", "candidate-eof", "candidate-enter"):
            run = case["runs"][side]
            engine = PY300 if side.startswith("public") else PY310
            sha = engines["public"] if side.startswith("public") else engines["candidate"]
            pointers = _label_pointers(files, (side + " ",))
            rows.append(_row(
                case_id, "evidence/%s" % name, side, FRESH_RUN, engine,
                "pyemuera", sha, side, index_path,
                "/cases/%s/runs/%s" % (case_id, side), _dedupe(pointers),
                None, case.get("historical_verdict"), run))
    return rows


def _rows_case289_current_pyz(root, name):
    data, index_path = _collection_rows(root, name)
    candidate_sha = data["candidate_pyz_sha256"]
    scope = data.get("scope")
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        native_ptrs = _label_pointers(files, ("ERB/", "emuera.config", "debug/",
                                              "Native debugger reading"))
        rows.append(_row(
            case_id, "evidence/%s" % name, "native", ARCHIVED_OBSERVATION,
            NATIVE, "native", NATIVE_SHA, "native", index_path,
            "/cases/%s/native_query_refs" % case_id, _dedupe(native_ptrs), scope,
            case.get("historical_verdict"), {
                "stmt": case.get("stmt"),
                "input_sha256": case.get("input_sha256"),
                "native_query_refs": case.get("native_query_refs"),
            }))
        for side, engine, sha in (("3.0.0", PY300, None),
                                  ("c038bb81", PY310, candidate_sha)):
            run = case["runs"][side]
            record = run["record"]
            joined = _join_by_sha(files, run["stdout_sha256"])
            rows.append(_row(
                case_id, "evidence/%s" % name, side, VM_REPLAY, engine,
                "pyemuera", sha, side, index_path,
                "/cases/%s/runs/%s" % (case_id, side),
                [joined] if joined else [], scope,
                case.get("historical_verdict"), {
                    "stdout_sha256": run["stdout_sha256"],
                    "diagnostic": record.get("diagnostic"),
                    "selected_post_error_values": record.get("selected_post_error_values"),
                    "matches_supported_native_values": record.get(
                        "matches_supported_native_values"),
                }))
    return rows


def _rows_case289_current_03(root, name):
    data, index_path = _collection_rows(root, name)
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        native_ptrs = _label_pointers(files, ("ERB/", "emuera.config", "debug/",
                                              "Native debugger reading"))
        rows.append(_row(
            case_id, "evidence/%s" % name, "native", ARCHIVED_OBSERVATION,
            NATIVE, "native", NATIVE_SHA, "native", index_path,
            "/cases/%s/native_queries" % case_id, _dedupe(native_ptrs), None,
            case.get("historical_verdict"), {
                "fault_line": case.get("fault_line"),
                "fault_statement": case.get("fault_statement"),
                "native_diagnostic_body": case.get("native_diagnostic_body"),
                "selected_values": case.get("selected_values"),
            }))
        for side in ("3.0.0", "3.1.0.dev1"):
            run = case["runs"][side]
            engine = PY300 if side == "3.0.0" else PY310
            rows.append(_row(
                case_id, "evidence/%s" % name, side.replace(".", "-"), VM_REPLAY,
                engine, "pyemuera", run["engine_sha256"], side, index_path,
                "/cases/%s/runs/%s" % (case_id, side),
                _dedupe(_label_pointers(files, ("PyEmuera " + side,))),
                None, case.get("historical_verdict"), {
                    "stdout_sha256": run["stdout_sha256"],
                    "diagnostic": run["diagnostic"],
                }))
    return rows


def _rows_cliconsole(root, name):
    data, index_path = _collection_rows(root, name)
    rows = []
    for case_id, case in data["cases"].items():
        for group, sides in (("native_and_redirected", None), ("explicit_conhost", None)):
            records = case[group]
            for side, run in records.items():
                if side.startswith("Native"):
                    engine, kind, sha = NATIVE, "native", run["engine_sha256"]
                    engine_name = NATIVE
                else:
                    kind = "pyemuera"
                    if "3.0.0" in side:
                        engine_name, sha = PY300, run["engine_sha256"]
                    else:
                        engine_name, sha = PY310, run["engine_sha256"]
                    engine = engine_name
                details = dict(run)
                details.pop("case_id", None)
                rows.append(_row(
                    case_id, "evidence/%s" % name,
                    (group + "-" + side).replace(".", "-"), FRESH_RUN, engine, kind,
                    sha, side, index_path, "/cases/%s/%s/%s" % (case_id, group, side),
                    [], None, case.get("historical_verdict"), details))
    return rows


def _rows_find_element(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    scope = data.get("scope")
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        inputs = _label_pointers(files, ("ERB/", "emuera.config"))
        native = inputs + _label_pointers(files, ("Emuera1824+v24 OUTPUTLOG",))
        public = inputs + _label_pointers(files, ("PyEmuera 3.0.0",))
        candidate = inputs + _label_pointers(files, ("PyEmuera 3.1.0.dev1",))
        details = {key: case.get(key) for key in (
            "fixture", "condition_pointer", "marker", "stop_line")}
        rows.append(_row(
            case_id, "evidence/%s" % name, "native", ARCHIVED_OBSERVATION,
            NATIVE, "native", NATIVE_SHA, "native", index_path,
            "/cases/%s" % case_id, _dedupe(native), scope,
            case.get("historical_verdict"), details))
        rows.append(_row(
            case_id, "evidence/%s" % name, "public", ARCHIVED_OBSERVATION,
            PY300, "pyemuera", engines["public"], "public", index_path,
            "/cases/%s" % case_id, _dedupe(public), scope,
            case.get("historical_verdict"), details))
        rows.append(_row(
            case_id, "evidence/%s" % name, "candidate", FRESH_RUN,
            PY310, "pyemuera", engines["candidate"], "candidate", index_path,
            "/cases/%s" % case_id, _dedupe(candidate), scope,
            case.get("historical_verdict"), details))
    return rows


def _rows_regex_strcmp(root, name):
    data, index_path = _collection_rows(root, name)
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        inputs = _label_pointers(files, ("ERB", "Native settings"))
        rows.append(_row(
            case_id, "evidence/%s" % name, "native", ARCHIVED_OBSERVATION,
            NATIVE, "native", NATIVE_SHA, "native", index_path,
            "/cases/%s/native_expected" % case_id,
            _dedupe(inputs + _label_pointers(files, ("Native screen", "Native OUTPUTLOG"))),
            None, case.get("historical_verdict"), {
                "family": case.get("family"),
                "native_expected": case.get("native_expected"),
                "stop_line": case.get("stop_line"),
            }))
        rows.append(_row(
            case_id, "evidence/%s" % name, "public", ARCHIVED_OBSERVATION,
            PY300, "pyemuera", None, "archived-3.0.0", index_path,
            "/cases/%s/files" % case_id,
            _dedupe(inputs + _label_pointers(files, ("Archived 3.0.0",))),
            None, case.get("historical_verdict"), {}))
        run = case["runs"]["current"]
        rows.append(_row(
            case_id, "evidence/%s" % name, "current", FRESH_RUN,
            PY310, "pyemuera", run["engine_sha256"], "current", index_path,
            "/cases/%s/runs/current" % case_id,
            _dedupe(inputs + _label_pointers(files, ("Current stdout", "Current stderr"))),
            None, case.get("historical_verdict"), run))
    return rows


def _rows_p37(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        inputs = [entry for key, entry in files.items()
                  if key in ("original", "instrumented", "config")]
        input_ptrs = [_file_pointer(entry) for entry in inputs]
        mapping = (("Native", NATIVE, "native", ("Native.",)),
                   ("PyEmuera-3.0.0", PY300, "pyemuera", ("PyEmuera-3.0.0.",)),
                   ("PyEmuera-3.1.0", PY310, "pyemuera", ("PyEmuera-3.1.0.",)))
        for side, engine, kind, prefixes in mapping:
            pointers = input_ptrs + [
                _file_pointer(entry, role=key) for key, entry in files.items()
                if any(key.startswith(p) for p in prefixes)
            ]
            rows.append(_row(
                case_id, "evidence/%s" % name, side.replace(".", "-"), FRESH_RUN,
                engine, kind, engines[side], side, index_path,
                "/cases/%s/runs/%s" % (case_id, side), _dedupe(pointers),
                None, case.get("historical_verdict"), {
                    "run": case["runs"][side],
                    "historical": case.get("historical"),
                }))
    return rows


def _rows_case289_exact(root, name):
    data, index_path = _collection_rows(root, name)
    collection = "evidence/%s" % name
    rows = []
    for case_id, case in data["cases"].items():
        input_ptrs = []
        for entry in case["inputs"]:
            input_ptrs.append(_pointer(
                "%s/%s" % (collection, entry["file"]), entry.get("role"),
                sha256=entry.get("sha256")))
        native = case["native_session"]
        rows.append(_row(
            case_id, collection, "native", ARCHIVED_OBSERVATION, NATIVE,
            "native", native["engine_sha256"], "native", index_path,
            "/cases/%s/native_session" % case_id, list(input_ptrs),
            case.get("scope_en"), case.get("historical_verdict"), {
                "scope_ja": case.get("scope_ja"),
                "receipt_member": native["receipt_member"],
                "receipt_sha256": native["receipt_sha256"],
                "observation_member": native["observation_member"],
                "observation_sha256": native["observation_sha256"],
                "input_hashes": native["input_hashes"],
                "supported_post_error_values": native.get("supported_post_error_values"),
            }))
        outputs = case["new_replay_outputs"]
        for side, label in (("3.0.0", "PyEmuera 3.0.0"),
                            ("3.1.0.dev1", "PyEmuera 3.1.0.dev1")):
            version = case["replay_versions"][side]
            pointers = list(input_ptrs) + [
                _pointer("%s/%s" % (collection, entry["file"]), entry.get("role"),
                         sha256=entry.get("sha256"))
                for entry in outputs[label]]
            rows.append(_row(
                case_id, collection, side.replace(".", "-"), VM_REPLAY,
                PY300 if side == "3.0.0" else PY310, "pyemuera",
                version["engine_sha256"], side, index_path,
                "/cases/%s/replay_versions/%s" % (case_id, side), pointers,
                case.get("scope_en"), case.get("historical_verdict"), {
                    "scope_ja": case.get("scope_ja"),
                    "diagnostic_line": version["diagnostic_line"],
                    "diagnostic_code": version["diagnostic_code"],
                    "supported_post_state_matches": version["supported_post_state_matches"],
                    "replay_method": case.get("replay_method"),
                }))
    return rows


ALT_NATIVE_LABELS = {
    "array_range": ("保存比較索引",),
    "find_element": ("Emuera1824+v24 OUTPUTLOG",),
}
ALT_PUBLIC_LABELS = {
    "array_range": ("Replayed 3.0.0", "PyEmuera 3.0.0"),
    "find_element": ("PyEmuera 3.0.0",),
}
ALT_CANDIDATE_LABELS = {
    "array_range": ("Current CLI",),
    "find_element": ("PyEmuera 3.1.0.dev1",),
}
ALT_INPUT_LABELS = ("ERB", "emuera.config", "Emuera1824+v24 config", "native-01 fixture",
                    "native-01 config", "debug/")


def _rows_alternate_replays(root, name):
    data, index_path = _collection_rows(root, name)
    collection = "evidence/%s" % name
    rows = []
    for case_id, case in data["cases"].items():
        details = case.get("details") or {}
        engine_sha = details.get("engine_sha256")
        if not engine_sha:
            continue
        route = case["route_readback"]
        demand(route in ALT_NATIVE_LABELS, "unmapped alt route %s" % route)
        files = case["files"]
        inputs = _label_pointers(files, ALT_INPUT_LABELS)
        native_ptrs = inputs + _label_pointers(files, ALT_NATIVE_LABELS[route])
        public_ptrs = inputs + _label_pointers(files, ALT_PUBLIC_LABELS[route])
        candidate_ptrs = inputs + _label_pointers(files, ALT_CANDIDATE_LABELS[route])
        base_details = {
            "route_readback": route,
            "historical_verdict": case.get("historical_verdict"),
        }
        rows.append(_row(
            case_id, collection, "native", ARCHIVED_OBSERVATION, NATIVE,
            "native", NATIVE_SHA, "native", index_path, "/cases/%s" % case_id,
            _dedupe(native_ptrs), None, case.get("historical_verdict"),
            dict(base_details, native_side="archived observation")))
        rows.append(_row(
            case_id, collection, "public", FRESH_RUN, PY300, "pyemuera",
            PY300_SHA, "replayed-3.0.0", index_path, "/cases/%s" % case_id,
            _dedupe(public_ptrs), None, case.get("historical_verdict"),
            dict(base_details, public_side="replay of PyEmuera 3.0.0")))
        rows.append(_row(
            case_id, collection, "candidate", FRESH_RUN, PY310, "pyemuera",
            engine_sha, "development-build-c038bb81", index_path,
            "/cases/%s/details" % case_id, _dedupe(candidate_ptrs), None,
            case.get("historical_verdict"),
            dict(base_details, **{key: details[key] for key in details
                                   if key != "engine_sha256"})))
    return rows


def _rows_original_run_conditions(root, name):
    data, index_path = _collection_rows(root, name)
    collection = "evidence/%s" % name
    rows = []
    for case_id, case in data["cases"].items():
        observation = case.get("observation") or {}
        runs = observation.get("runs") or {}
        if not runs:
            continue
        engines = observation.get("engine_sha256") or {}
        files = case["files"]
        native_ptrs = _label_pointers(files, ("historical Native output crop",))
        if native_ptrs:
            rows.append(_row(
                case_id, collection, "native", ARCHIVED_OBSERVATION, NATIVE,
                "native", NATIVE_SHA, "native", index_path,
                "/cases/%s/observation" % case_id, _dedupe(native_ptrs),
                observation.get("scope"), case.get("historical_verdict"), {
                    "origin_marker_before_enter": observation.get("origin_marker_before_enter"),
                    "origin_marker_after_enter": observation.get("origin_marker_after_enter"),
                    "original_verdict": observation.get("original_verdict"),
                }))
        for engine_side in ("release", "candidate"):
            engine = PY300 if engine_side == "release" else PY310
            for scenario in ("enter", "eof"):
                run = runs[engine_side][scenario]
                word = "Enter" if scenario == "enter" else "EOF"
                pointers = _label_pointers(
                    files, ("historical fixture", "historical config",
                            "Both CLI versions \u00b7 %s \u00b7" % word))
                rows.append(_row(
                    case_id, collection, "%s-%s" % (engine_side, scenario),
                    FRESH_RUN, engine, "pyemuera", engines.get(engine_side),
                    engine_side, index_path,
                    "/cases/%s/observation/runs/%s/%s" % (case_id, engine_side, scenario),
                    _dedupe(pointers), observation.get("scope"),
                    case.get("historical_verdict"), run))
    return rows


def _rows_strcmp_native_logs(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        rows.append(_row(
            case_id, "evidence/%s" % name, "native", FRESH_RUN, NATIVE,
            "native", engines["native"], "native", index_path,
            "/cases/%s/native_scope" % case_id,
            _dedupe([_file_pointer(entry, role=key) for key, entry in files.items()
                     if key in ("original_erb", "config", "derived_erb", "native_history")]),
            None, case.get("historical_verdict"), {
                "archived_native_observations": case.get("archived_native_observations"),
                "observations": case.get("observations", {}).get("native"),
                "native_scope": case.get("native_scope"),
            }))
        for side in ("public", "candidate"):
            engine = PY300 if side == "public" else PY310
            keys = ("public_stdout", "public_stderr") if side == "public" else (
                "candidate_stdout", "candidate_stderr")
            rows.append(_row(
                case_id, "evidence/%s" % name, side, FRESH_RUN, engine,
                "pyemuera", engines[side], side, index_path,
                "/cases/%s/cli_exit/%s" % (case_id, side),
                _dedupe([_file_pointer(files[key], role=key) for key in keys]),
                None, case.get("historical_verdict"), {
                    "observations": case.get("observations", {}).get(side),
                    "cli_exit": case.get("cli_exit", {}).get(side),
                }))
    return rows


def _rows_case289_postfatal(root, name):
    data, index_path = _collection_rows(root, name)
    collection = "evidence/%s" % name
    rows = []
    for case_id, case in data["cases"].items():
        outputs = case["new_replay_outputs"]
        for run in case["native"]:
            run_files = [entry for entry in outputs["Native Emuera1824+v24"]
                         if ("/%s/" % run["run_id"].split("/")[-1]) in entry["file"]]
            pointers = [_pointer("%s/%s" % (collection, entry["file"]),
                                 entry.get("role"), sha256=entry.get("sha256"))
                        for entry in run_files]
            details = {key: run[key] for key in (
                "outcome", "exit_code", "started_utc", "values")}
            details["observation"] = run.get("observation")
            rows.append(_row(
                case_id, collection, run["run_id"].split("/")[-1], FRESH_RUN,
                NATIVE, "native", run["engine_sha256"], "native", index_path,
                "/cases/%s/native" % case_id, pointers, None,
                case.get("historical_verdict"), details))
        for side, label in (("3.0.0", "PyEmuera 3.0.0"),
                            ("3.1.0.dev1", "PyEmuera 3.1.0.dev1")):
            version = case["pyemuera"][side]
            pointers = [_pointer("%s/%s" % (collection, entry["file"]),
                                 entry.get("role"), sha256=entry.get("sha256"))
                        for entry in outputs[label]]
            rows.append(_row(
                case_id, collection, side.replace(".", "-"), VM_REPLAY,
                PY300 if side == "3.0.0" else PY310, "pyemuera",
                version["engine_sha256"], side, index_path,
                "/cases/%s/pyemuera/%s" % (case_id, side), pointers, None,
                case.get("historical_verdict"), version))
    return rows


def _rows_scoped_cli(root, name):
    data, index_path = _collection_rows(root, name)
    engines = data["engine_sha256"]
    scope = data.get("scope")
    rows = []
    for case_id, case in data["cases"].items():
        record = case["record"]
        files = case["files"]
        archive = case["archive_comparison"]
        archive_ptr = _pointer(archive["path"], "archive comparison",
                               sha256=archive.get("sha256"),
                               json_pointer=archive.get("pointer"))
        input_ptrs = [entry for entry in (_file_pointer(f) for f in files)
                      if str(entry["role"]).startswith("ERB/")
                      or entry["role"] == "emuera.config"]
        native_ptrs = input_ptrs + [
            _file_pointer(entry) for entry in record["native_ref"]]
        native_ptrs.append(archive_ptr)
        rows.append(_row(
            case_id, "evidence/%s" % name, "native", ARCHIVED_OBSERVATION,
            NATIVE, "native", NATIVE_SHA, "native", index_path,
            "/cases/%s/record/native_ref" % case_id, _dedupe(native_ptrs), scope,
            case.get("historical_verdict"), {
                "native_observations": case.get("native_observations"),
                "observation_scope": record.get("observation_scope"),
                "input_provenance": record.get("input_provenance"),
                "launch_options": record.get("launch_options"),
                "stdin_sha256": record.get("stdin_sha256"),
                "historic_verdict": record.get("historic_verdict"),
            }))
        for side in ("public", "candidate"):
            run = record["runs"][side]
            engine = PY300 if side == "public" else PY310
            pointers = list(input_ptrs) + [archive_ptr]
            for stream in ("stdout", "stderr"):
                joined = _join_by_sha(files, run["outputs"][stream])
                if joined:
                    pointers.append(joined)
            rows.append(_row(
                case_id, "evidence/%s" % name, side, FRESH_RUN, engine,
                "pyemuera", run["engine_sha256"], side, index_path,
                "/cases/%s/record/runs/%s" % (case_id, side), _dedupe(pointers),
                scope, case.get("historical_verdict"), {
                    "saved_engine_sha256": run.get("saved_engine_sha256"),
                    "began_utc": run.get("began_utc"),
                    "ended_utc": run.get("ended_utc"),
                    "exit_code": run.get("exit_code"),
                    "outputs": run.get("outputs"),
                    "saved_outputs_match": run.get("saved_outputs_match"),
                    "current_qualification": case.get("current_qualification"),
                }))
    return rows


def _rows_shared_cli(root, name):
    data, index_path = _collection_rows(root, name)
    pins = data["replay_artifact_pins"]
    scope = data.get("scope")
    rows = []
    for case_id, case in data["cases"].items():
        files = case["files"]
        receipt = case["source_receipt"]
        source_pointer = case["source_pointer"]
        receipt_entries = [f for f in files if f["path"] == receipt]
        receipt_ptrs = [_file_pointer(entry, role="archived case comparison",
                                      ) | {"json_pointer": source_pointer}
                        for entry in receipt_entries]
        if not receipt_ptrs:
            receipt_ptrs = [_pointer(receipt, "archived case comparison",
                                     json_pointer=source_pointer)]
        native_ptrs = receipt_ptrs + [
            _file_pointer(entry) for entry in files
            if entry.get("role") in ("Native raw log",) or entry.get("role", "").startswith("ERB/")
            or entry.get("role") == "emuera.config"]
        rows.append(_row(
            case_id, "evidence/%s" % name, "native", ARCHIVED_OBSERVATION,
            NATIVE, "native", NATIVE_SHA, "native", index_path,
            "/cases/%s/observations/native" % case_id, _dedupe(native_ptrs),
            case.get("scope") or scope, case.get("historical_verdict"), {
                "observations": case.get("observations", {}).get("native"),
                "shared_runs": case.get("runs"),
                "source_pointer": source_pointer,
            }))
        for side in ("public", "candidate"):
            engine = PY300 if side == "public" else PY310
            sha = pins["public"] if side == "public" else pins["candidate"]
            role_prefix = side + " shared "
            pointers = receipt_ptrs + [
                _file_pointer(entry) for entry in files
                if str(entry.get("role", "")).startswith(role_prefix)]
            rows.append(_row(
                case_id, "evidence/%s" % name, side, FRESH_RUN, engine,
                "pyemuera", sha, side, index_path,
                "/cases/%s/observations/%s" % (case_id, side), _dedupe(pointers),
                case.get("scope") or scope, case.get("historical_verdict"), {
                    "observations": case.get("observations", {}).get(side),
                    "shared_runs": case.get("runs"),
                    "source_pointer": source_pointer,
                }))
    return rows


CCC_INPUT_KEYS = ("inputs", "archived_inputs", "engine_inputs", "replay_inputs",
                  "replay_inputs_by_engine", "original_inputs", "historical_inputs",
                  "archived_files", "fixture_refs")
CCC_NATIVE_KEYS = ("archived_outputs", "archived_runs", "archived_native",
                   "native_refs", "conditions", "historical_outputs")


def _walk_file_records(value, context=""):
    """Yield (context, record) for nested dicts that pin an in-repo file."""
    if isinstance(value, dict):
        path = value.get("path")
        if (isinstance(path, str) and isinstance(value.get("sha256"), str)
                and "member" not in value and "archive_member" not in value
                and "frozen_member" not in value):
            yield context, value
        for key, child in value.items():
            if key in ("member", "archive_member", "frozen_member"):
                continue
            if isinstance(child, (dict, list)):
                yield from _walk_file_records(child, key)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_file_records(child, context)


def _repo_pointer(root, record, context):
    path = record.get("path") or record.get("staged_path")
    if not isinstance(path, str) or _safe_path(root, path) is None:
        return None
    return _pointer(path, record.get("role") or record.get("label") or context,
                    sha256=record.get("sha256"),
                    size=record.get("size", record.get("bytes")))


def _ccc_input_pointers(root, obs):
    pointers = []
    for key in CCC_INPUT_KEYS:
        for context, record in _walk_file_records(obs.get(key)):
            pointer = _repo_pointer(root, record, context)
            if pointer:
                pointers.append(pointer)
    return _dedupe(pointers)


def _ccc_native_material(root, obs):
    details = {key: value for key, value in obs.items()
               if key.startswith("native") and value not in (None, [], {}, "")}
    pointers = []
    for key in CCC_NATIVE_KEYS:
        for context, record in _walk_file_records(obs.get(key), context=key):
            blob = " ".join((context, str(record.get("role", "")),
                             str(record.get("label", "")),
                             str(record.get("path", "")))).lower()
            if ("native" in blob or context == "emuera") and "pyemuera" not in blob:
                pointer = _repo_pointer(root, record, context)
                if pointer:
                    pointers.append(pointer)
    for path in obs.get("native_log_paths") or []:
        if isinstance(path, str) and _safe_path(root, path) is not None:
            pointers.append(_pointer(path, "native log"))
    return details, _dedupe(pointers)


def _ccc_engine_for_sha(table, sha, case_id):
    engine = table.get(sha)
    demand(engine is not None,
           "unknown engine sha256 %s in case %s" % (sha, case_id))
    return engine


def _ccc_review_side_engine(side, run, table, case_id):
    sha = run.get("engine_sha256") if isinstance(run, dict) else None
    if isinstance(sha, str):
        return _ccc_engine_for_sha(table, sha, case_id), sha
    if side in ("public", "released-3.0.0"):
        return PY300, None
    if side in ("candidate", "current", "candidate_5ab5", "current-5ab5", "c038"):
        return PY310, None
    raise IndexError_("unmapped review side %s in case %s" % (side, case_id))


def _ccc_repo_pointers(root, value):
    pointers = []
    for context, record in _walk_file_records(value):
        pointer = _repo_pointer(root, record, context)
        if pointer:
            pointers.append(pointer)
    if isinstance(value, dict):
        for key, entry in (value.get("files") or {}).items():
            if isinstance(entry, str) and entry.startswith("evidence/") \
                    and _safe_path(root, entry) is not None:
                pointers.append(_pointer(entry, key))
        for key in ("stdout", "stderr", "log"):
            entry = value.get(key)
            if isinstance(entry, str) and entry.startswith("evidence/") \
                    and _safe_path(root, entry) is not None:
                pointers.append(_pointer(entry, key))
    return _dedupe(pointers)


def _ccc_engine_rows(root, case_id, case, obs, evidence, verdict, table):
    collection = "evidence/case-condition-comparisons"
    engines = case.get("engines") or {}
    shared = case.get("shared_conditions") or {}
    scope = obs.get("scope")
    input_ptrs = _ccc_input_pointers(root, obs)
    rows = []
    native_details, native_ptrs = _ccc_native_material(root, obs)
    observed_keys = {"native", "native_lines", "native_rows", "native_stop", "native_stop_line",
                     "native_diagnostic", "native_diagnostics", "native_markers", "native_prefix",
                     "native_metrics", "native_selected_slots", "native_debug_rows", "native_trace",
                     "native_output", "native_after", "native_html_readback", "native_outcome",
                     "native_visible_lines", "native_warnings", "native_diagnostic_lines",
                     "native_visible_markers", "native_exported_bracketed_value_code_points"}
    if observed_keys.intersection(native_details) or native_ptrs:
        details = dict(native_details)
        for key in ("archived_runs", "comparison", "comparisons",
                    "comparison_rules", "matches_native",
                    "matches_native_observation", "limitations", "limits",
                    "original_limits", "historical_scope", "harvest_index"):
            if key in obs:
                details[key] = obs[key]
        native_sha = obs.get("native_engine_sha256") or obs.get("native_exe_sha256")
        recorded = FRESH_RUN if obs.get("native_reexecuted") else ARCHIVED_OBSERVATION
        rows.append(_row(case_id, collection, "native", recorded, NATIVE,
                         "native", native_sha, "native", evidence,
                         "/observations", native_ptrs + input_ptrs, scope,
                         verdict, details))
    runs = obs.get("runs") or {}
    for side in ("public", "candidate"):
        if side not in obs or side in runs:
            continue
        sha = engines.get(side)
        demand(sha is not None, "case %s lacks engine sha for %s" % (case_id, side))
        rows.append(_row(case_id, collection, "value-" + side, RECORDED_VALUE,
                         _ccc_engine_for_sha(table, sha, case_id), "pyemuera",
                         sha, side, evidence, "/observations/%s" % side,
                         input_ptrs, scope, verdict, {
                             "value": obs[side],
                             "condition": obs.get("condition"),
                             "limitations": obs.get("limitations"),
                             "matches_native_observation":
                                 obs.get("matches_native_observation"),
                         }))
    for container, recorded, prefix in (
            ("runs", SAVED_RUN, ""), ("format_runs", SAVED_RUN, "format-"),
            ("saved_cli_runs", SAVED_RUN, "saved-")):
        for side, run in (obs.get(container) or {}).items():
            if not isinstance(run, dict):
                continue
            entry_sha = run.get("engine_sha256")
            if isinstance(entry_sha, str):
                engine = _ccc_engine_for_sha(table, entry_sha, case_id)
                sha = entry_sha
            elif side.startswith("public") or side == "3.0.0":
                sha = engines["public"]
                engine = _ccc_engine_for_sha(table, sha, case_id)
            else:
                sha = engines["candidate"]
                engine = _ccc_engine_for_sha(table, sha, case_id)
            pointers = list(input_ptrs)
            streams = run.get("streams")
            if isinstance(streams, dict):
                for key, stream in streams.items():
                    pointer = _repo_pointer(root, stream, key) \
                        if isinstance(stream, dict) else None
                    if pointer:
                        pointers.append(pointer)
            for staged in run.get("staged_files") or []:
                pointer = _repo_pointer(root, staged, "staged input")
                if pointer:
                    pointers.append(pointer)
            details = {key: value for key, value in run.items()
                       if key not in ("streams", "staged_files")}
            details["options"] = obs.get("options") or shared.get("options")
            details["stdin_hex"] = obs.get("stdin_hex", shared.get("stdin_hex"))
            if side in obs:
                details["observed_value"] = obs[side]
            rows.append(_row(case_id, collection, prefix + side, recorded,
                             engine, "pyemuera", sha, side, evidence,
                             "/observations/%s/%s" % (container, side),
                             _dedupe(pointers), scope, verdict, details))
    return rows


def _ccc_review_rows(root, case_id, case, obs, evidence, verdict, table):
    collection = "evidence/case-condition-comparisons"
    rows = []
    nested = obs.get("observations")
    if not isinstance(nested, list):
        return rows
    for index, item in enumerate(nested):
        if not isinstance(item, dict):
            continue
        value = item.get("value")
        source_pointer = item.get("source_pointer")
        prefix = "obs%d" % index
        base_pointer = "/observations/observations/%d" % index
        if isinstance(value, dict) and isinstance(value.get("engine_sha256"), str):
            sha = value["engine_sha256"]
            engine = _ccc_engine_for_sha(table, sha, case_id)
            rows.append(_row(case_id, collection, prefix + "-run", SAVED_RUN,
                             engine, "pyemuera" if engine != NATIVE else "native",
                             sha, "saved-run", evidence, base_pointer,
                             _ccc_repo_pointers(root, value), None, verdict, {
                                 "source_pointer": source_pointer,
                                 "record": {key: entry for key, entry
                                            in value.items() if key != "files"},
                             }))
            continue
        if isinstance(value, dict) and isinstance(value.get("runs"), dict):
            for side, run in value["runs"].items():
                if not isinstance(run, dict):
                    continue
                engine, sha = _ccc_review_side_engine(side, run, table, case_id)
                rows.append(_row(case_id, collection, "%s-%s" % (prefix, side),
                                 SAVED_RUN, engine, "pyemuera", sha, side,
                                 evidence, base_pointer + "/value/runs/" + side,
                                 _ccc_repo_pointers(root, run), None, verdict, {
                                     "source_pointer": source_pointer,
                                     "run": run,
                                 }))
            continue
        if isinstance(value, dict) and "native" in value:
            rows.append(_row(case_id, collection, prefix + "-native",
                             SAVED_PROJECTION, NATIVE, "native", None, "native",
                             evidence, base_pointer, [], None, verdict, {
                                 "source_pointer": source_pointer,
                                 "record": value,
                             }))
            continue
        if isinstance(value, list):
            for position, record in enumerate(value):
                role = record.get("role") if isinstance(record, dict) else None
                if not isinstance(role, str):
                    continue
                if role.startswith("native"):
                    engine, kind, sha = NATIVE, "native", None
                elif role.startswith("public"):
                    engine, kind, sha = PY300, "pyemuera", None
                else:
                    continue
                rows.append(_row(case_id, collection, "%s-log%d" % (prefix, position),
                                 SAVED_PROJECTION, engine, kind, sha, role,
                                 evidence, base_pointer + "/value/%d" % position,
                                 [], None, verdict, {
                                     "source_pointer": source_pointer,
                                     "record": record,
                                 }))
    return rows


def _ccc_load_case(root, entry, case_id):
    for record in entry["files"]:
        if record["path"].endswith("/cases/%s.json" % case_id):
            path = _safe_path(root, record["path"])
            demand(path is not None, "missing case file for %s" % case_id)
            demand(_digest_file(path) == record["sha256"],
                   "case file sha mismatch for %s" % case_id)
            return record["path"], _loads(path.read_bytes())
    raise IndexError_("index entry lacks case file for %s" % case_id)


def _rows_case_condition_comparisons(root, name):
    data, _ = _collection_rows(root, name)
    _, table = load_engines(root)
    rows = []
    for case_id, entry in data["cases"].items():
        evidence, case = _ccc_load_case(root, entry, case_id)
        obs = case.get("observations") or {}
        verdict = obs.get("historical_verdict") or entry.get("historical_verdict")
        if "review_kind" in case:
            rows.extend(_ccc_review_rows(root, case_id, case, obs, evidence,
                                          verdict, table))
        else:
            rows.extend(_ccc_engine_rows(root, case_id, case, obs, evidence,
                                         verdict, table))
    return rows


def _rows_gui_followups(root, name):
    relative = "compatibility/gui-followups.json"
    observations = _loads((root / relative).read_bytes())["observations"]
    index, index_path = _collection_rows(root, "case-condition-comparisons")
    rows = []
    for position, observation in enumerate(observations):
        case_id = observation["case_id"]
        entry = index["cases"][case_id]
        verdict = observation["historical_verdict"]
        demand(observation["source_index"] == index_path and
               entry["historical_verdict"] == verdict,
               "GUI follow-up does not match the case index: %s" % case_id)
        case_pointer = "/cases/" + case_id
        pointers = [_pointer(index_path, "Comparison index", json_pointer=case_pointer)]
        for asset in observation["assets"]:
            record = next((item for item in entry["files"]
                           if item["sha256"] == asset["sha256"]), None)
            demand(record is not None, "GUI follow-up asset not indexed: %s" %
                   asset["archive_member"])
            pointers.append(_file_pointer(record, asset["role"]))
        details = dict(observation["observed"])
        details["source_archive_sha256"] = observation["source_archive_sha256"]
        details["source_receipt_sha256"] = observation["source_receipt_sha256"]
        rows.append(_row(case_id, name, "native", SAVED_RUN, NATIVE, "native",
                         observation["engine_sha256"], "native", relative,
                         "/observations/%d" % position, pointers, observation["scope"],
                         verdict, details))
    return rows


def _rows_loadglobal_truncation(root, name):
    bundle = "evidence/loadglobal-corrupt-20261117/"
    record_path = bundle + "records.json"
    record = _loads((root / record_path).read_bytes())
    case_id = record["case_id"]
    verdict = record["scenario_verdict"]
    files = {item["path"]: item["sha256"] for item in record["evidence_files"]}
    condition = "Each save was truncated from its own format; compare selected state and continuation."

    def bundle_pointer(relative, role):
        return _pointer(bundle + relative, role, files[relative])

    shared = [bundle_pointer("fixture/" + part, "fixture input") for part in
              ("ERB/SEARCHBOUND01.ERB", "ERB/GLOBAL205.ERH", "emuera.config")]
    save_paths = {"native": "fixture/native/global.sav", "pyemuera": "fixture/public/global.json"}
    native_expected = None
    rows = []
    for side, engine, kind, engine_key, folder in (
            ("native", NATIVE, "native", "native_exe", "native"),
            ("public", PY300, "pyemuera", "pyemuera_pyz", "public")):
        log = "observed/" + folder + "/emuera.log"
        observed = record["observed"][side if side == "native" else "pyemuera"]
        log_text = (root / (bundle + log)).read_bytes().decode("utf-16")
        markers = [line for line in log_text.splitlines() if line.startswith("CORRUPT_")]
        predicted = [key + "=" + value for key, value in observed["selected_output"].items()]
        if observed["continuation_marker"]:
            predicted.append("CORRUPT_LOAD_CONTINUED")
        demand(markers == predicted, "LOADGLOBAL historical observations differ from " + log)
        if side == "native":
            native_expected = markers
        pointers = shared + [bundle_pointer(save_paths[kind], "truncated save"),
                             bundle_pointer(log, "archived output log")]
        if side == "public":
            pointers.extend(bundle_pointer("observed/public/" + stream + ".bin", stream)
                            for stream in ("stdout", "stderr"))
        rows.append(_row(case_id, name, side, ARCHIVED_OBSERVATION, engine, kind,
                         record["engine_hashes"][engine_key], side, record_path,
                         "/observed/" + kind, pointers, condition, verdict,
                         {**observed, "input_condition": record["condition"][kind]}))

    index, index_path = _collection_rows(root, "direct-conditions-and-bounded-routes")
    entry = index["cases"][case_id]
    asset = next(item for item in entry["files"] if item["path"].endswith(".json")
                 and item["label"].endswith("Candidate readback"))
    replay = _loads((root / asset["path"]).read_bytes())
    demand(replay["native_expected"] == native_expected and entry["historical_verdict"] == verdict,
           "LOADGLOBAL candidate replay has a different historical reference")
    for mode, format_name, save_kind in (
            ("candidate_json", "json", "pyemuera"),
            ("candidate_native_text", "emuera-text", "native")):
        result = replay["results"][mode]
        save = bundle_pointer(save_paths[save_kind], "truncated save fixture")
        demand(result["input_save_sha256"] == save["sha256"], "LOADGLOBAL replay input changed")
        pointers = shared + [save, _file_pointer(asset),
                             _pointer(index_path, "Comparison index", json_pointer="/cases/" + case_id)]
        raw_by_sha = {item["sha256"]: item for item in entry["files"]}
        for stream, digest in result["stream_sha256"].items():
            pointers.append(_file_pointer(raw_by_sha[digest], stream))
        history = (root / raw_by_sha[result["stream_sha256"]["history"]]["path"]).read_bytes()
        markers = [line for line in history.decode("utf-16").splitlines() if line.startswith("CORRUPT_")]
        demand(markers == result["observation"] and
               (markers == native_expected) == result["matches_archived_native_values"],
               "LOADGLOBAL replay observations differ from raw history")
        rows.append(_row(case_id, name, mode, SAVED_RUN, PY310, "pyemuera",
                         replay["engine_sha256"][1], format_name, asset["path"],
                         "/results/" + mode, pointers, condition, verdict,
                         {**result, "save_format": format_name}))
    final_path = "compatibility/loadglobal-truncation-f034.json"
    final_replay = _loads((root / final_path).read_bytes())
    demand(final_replay["case_id"] == case_id, "wrong LOADGLOBAL final replay case")
    for format_name, result in final_replay["formats"].items():
        save_kind = {"json": "pyemuera", "emuera-text": "native"}[format_name]
        save_path = bundle + save_paths[save_kind]
        demand(any(item["path"] == save_path and item["sha256"] == files[save_paths[save_kind]]
                   for item in result["inputs"]), "LOADGLOBAL final replay lacks its format-specific input")
        history = result["outputs"]["history"]
        reference = "native" if save_kind == "native" else "public"
        demand(history["sha256"] == files["observed/" + reference + "/emuera.log"],
               "LOADGLOBAL final replay refers to the wrong OUTPUTLOG")
        markers = [line for line in (root / history["path"]).read_bytes().decode("utf-16").splitlines()
                   if line.startswith("CORRUPT_")]
        pointers = [_file_pointer(item, "prepared input") for item in result["inputs"]]
        pointers.extend(_file_pointer(item, role) for role, item in result["outputs"].items())
        details = {key: value for key, value in result.items() if key not in ("inputs", "outputs")}
        details.update(save_format=format_name, observation=markers)
        rows.append(_row(case_id, name, "f034-" + format_name, SAVED_RUN, PY310,
                         "pyemuera", final_replay["engine_sha256"], format_name,
                         final_path, "/formats/" + format_name, pointers,
                         condition, verdict, details))
    return rows


ADAPTERS = (
    ("current-three-engine", _rows_current_three_engine),
    ("input239-current-02", _rows_input239),
    ("array-range-current-20", _rows_array_range),
    ("active-key-foreground", _rows_active_key_foreground),
    ("active-key-current-04", _rows_active_key_current),
    ("printwait-current-02", _rows_printwait),
    ("case289-current-pyz", _rows_case289_current_pyz),
    ("case289-current-03", _rows_case289_current_03),
    ("cliconsole228-current", _rows_cliconsole),
    ("find-element-current-64", _rows_find_element),
    ("regex-strcmp-current-09", _rows_regex_strcmp),
    ("p37-current-clock", _rows_p37),
    ("case289-exact-replays-188", _rows_case289_exact),
    ("alternate-evidence-replays-current", _rows_alternate_replays),
    ("original-run-conditions", _rows_original_run_conditions),
    ("strcmp-native-logs", _rows_strcmp_native_logs),
    ("case289-native-postfatal-followup", _rows_case289_postfatal),
    ("scoped-cli-current-103", _rows_scoped_cli),
    ("shared-cli-current-93", _rows_shared_cli),
    ("case-condition-comparisons", _rows_case_condition_comparisons),
    ("gui-followups", _rows_gui_followups),
    ("loadglobal-truncation", _rows_loadglobal_truncation),
)


def replay_import(root):
    """Replay the legacy adapters and check every row against the frozen index."""
    rows = []
    seen = set()
    counts = []
    for name, adapter in ADAPTERS:
        produced = adapter(root, name)
        for row in produced:
            key = row["row_id"]
            demand(key not in seen, "duplicate row_id: %s" % key)
            seen.add(key)
            rows.append(row)
        counts.append((name, len(produced)))
    expected = (root / INDEX_REL).read_bytes()
    preserved = [_loads(line) for line in expected.splitlines()]
    demand([row["row_id"] for row in rows] == [row["row_id"] for row in preserved],
           "legacy import changed the original record identities or order")
    approved = _loads((root / "compatibility/historical-import-differences.json").read_bytes())
    demand(sha256(expected).hexdigest() == approved["index_sha256"], "changed preserved run index")

    def digest(row):
        raw = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return sha256(raw).hexdigest()

    actual = {
        before["row_id"]: {"preserved": digest(before), "reimported": digest(after)}
        for before, after in zip(preserved, rows) if before != after
    }
    demand(actual == approved["rows"], "legacy import has new differences from the preserved version index")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    counts = replay_import(args.root)
    print(f"Verified preserved index: {sum(n for _, n in counts)} rows across {len(counts)} adapters.")
