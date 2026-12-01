#!/usr/bin/env python3
"""Validate case mapping, evidence bytes, semantics, and privacy boundaries."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
_BUILD_SPEC = importlib.util.spec_from_file_location("priority_save_build", HERE / "build.py")
if _BUILD_SPEC is None or _BUILD_SPEC.loader is None:
    raise RuntimeError("could not load local build module")
build = importlib.util.module_from_spec(_BUILD_SPEC)
_BUILD_SPEC.loader.exec_module(build)
EXPECTED_IDS = {
    "SAVEVAR_PARSER_20261115_arity_two",
    "SAVEVAR_PARSER_20261115_filename_numeric",
    "SAVEVAR_PARSER_20261115_caption_numeric",
    "SAVEVAR_PARSER_20261115_omitted_variable",
    "SAVEVAR_PARSER_20261115_expression_variable",
    "SAVEVAR_PARSER_20261115_character_variable",
    "SAVEVAR_PARSER_20261115_duplicate_variable",
    "SAVEVAR_PARSER_20261115_calc_token_charanum",
    "SAVEVAR_PARSER_20261115_local_token",
    "SAVEVAR_PARSER_20261115_calc_token_window_title",
    "SAVEVAR_ANALYSIS_DUPLICATE_DISTINCT_INDICES_20261116",
    "LOADGLOBAL_CORRUPT_TRUNCATION_20261115",
    "LOADGLOBAL_CORRUPT_SECOND_VALUE_20261115",
    "LOADCHARA_CORRUPT_ID_VERSION_HELPER_20261115",
}


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _display_text(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp932", errors="replace")


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _assets(case: dict) -> dict[str, dict]:
    return {artifact["path"]: artifact for artifact in case.get("artifacts", [])}


def _read(package: Path, artifact: dict) -> bytes:
    candidate = (package / artifact["path"]).resolve(strict=True)
    candidate.relative_to(package)
    raw = candidate.read_bytes()
    _assert(_sha(raw) == artifact["sha256"], f"SHA-256 mismatch: {artifact['path']}")
    _assert(len(raw) == artifact["size"], f"size mismatch: {artifact['path']}")
    return raw


def _check_private_paths(package: Path) -> None:
    drive_path = re.compile(rb"[A-Za-z]:[\\/][^\r\n]{0,180}(?:Users|Private_Dev|Downloads|Documents)[\\/]")
    unc_path = re.compile(rb"\\\\[^\\\s]{1,100}\\(?:Users|Private_Dev|Downloads|Documents)\\")
    for path in package.rglob("*"):
        if path.is_file():
            raw = path.read_bytes()
            _assert(not drive_path.search(raw), f"private drive path found in {path.relative_to(package)}")
            _assert(not unc_path.search(raw), f"private UNC path found in {path.relative_to(package)}")


def validate() -> dict:
    data = build.load_data()
    cases = data.get("cases", [])
    ids = [case.get("case_id") for case in cases]
    _assert(len(ids) == 14 and len(set(ids)) == 14, "expected 14 unique cases")
    _assert(set(ids) == EXPECTED_IDS, "case IDs do not match the requested 11+3 scope")
    _assert(data.get("scope") == {"savevar_cases": 11, "corrupt_save_cases": 3, "case_total": 14,
                                   "native": "Emuera 1.824 +v24", "pyemuera": "PyEmuera 3.0.0"},
            "scope metadata mismatch")
    by_id = {case["case_id"]: case for case in cases}
    parser_cases = [case for case in cases if case["case_id"].startswith("SAVEVAR_PARSER_")]
    _assert(len(parser_cases) == 10, "expected ten SAVEVAR parser cases")
    _assert(len([case for case in cases if case["family"] == "corrupt-save"]) == 3,
            "expected three corrupt-save survey cases")

    for case in cases:
        case_map = case.get("case_map", {})
        _assert(case_map.get("pointer", "").startswith("/cases/"), f"missing survey pointer: {case['case_id']}")
        _assert(isinstance(case_map.get("line"), int), f"missing source register line: {case['case_id']}")
        _assert(case_map.get("semantic_scope") in {"savevar", "corrupt_save"},
                f"unexpected semantic scope: {case['case_id']}")
        _assert(case.get("source_record") and not re.search(r"[A-Za-z]:[\\/]", case["source_record"]),
                f"absolute source path: {case['case_id']}")
        _assert(case.get("input_summary") and case.get("native_summary") and case.get("pyemuera_summary")
                and case.get("comparison"), f"incomplete bilingual views: {case['case_id']}")
        for field in ("title", "question", "verdict", "input_summary", "native_summary", "pyemuera_summary", "comparison"):
            value = case.get(field)
            _assert(isinstance(value, dict) and value.get("ja") and value.get("en"),
                    f"missing bilingual field {field}: {case['case_id']}")

        seen_paths = set()
        for artifact in case.get("artifacts", []):
            _assert(artifact["path"] not in seen_paths, f"duplicate artifact reference: {artifact['path']}")
            seen_paths.add(artifact["path"])
            _assert(artifact["path"].startswith("assets/") and ".." not in Path(artifact["path"]).parts,
                    f"unsafe artifact path: {artifact['path']}")
            _read(HERE, artifact)
            if artifact.get("exact_source_bytes_included") is False:
                _assert(re.fullmatch(r"[0-9a-f]{64}", artifact.get("source_sha256", "")) is not None,
                        f"projection lacks original byte hash: {artifact['path']}")
                _assert("private absolute path" in artifact.get("projection_note", ""),
                        f"projection reason missing: {artifact['path']}")
        for condition in case.get("conditions", []):
            _assert(condition.get("classification") in {"different_scoped", "matched_scoped"},
                    f"condition classification missing: {case['case_id']}:{condition.get('name')}")
            for path in condition.get("artifacts", []):
                _assert(path in seen_paths, f"condition points outside its case artifacts: {path}")

    # Parser inputs and outputs are exact archival bytes, tied to their case IDs.
    for case in parser_cases:
        refs = _assets(case)
        fixture = next(a for a in refs.values() if a["role"] == "input")
        native = next(a for a in refs.values() if a["role"] == "output" and a["side"] == "Emuera")
        stdout = next(a for a in refs.values() if a["role"] == "output" and a["side"] == "PyEmuera 3.0.0" and a["path"].endswith("stdout.bin"))
        stderr = next(a for a in refs.values() if a["role"] == "output" and a["side"] == "PyEmuera 3.0.0" and a["path"].endswith("stderr.bin"))
        fixture_bytes = _read(HERE, fixture)
        _assert(case["input_command"].encode("ascii") in fixture_bytes, f"input/case mapping mismatch: {case['case_id']}")
        input_check = case.get("input_verification", {})
        _assert(input_check.get("byte_identical") is True
                and input_check.get("native_size") == len(fixture_bytes)
                and input_check.get("pyemuera_3_0_0_size") == len(fixture_bytes)
                and input_check.get("native_sha256") == fixture["sha256"]
                and input_check.get("pyemuera_3_0_0_sha256") == fixture["sha256"],
                f"paired SAVEVAR fixture bytes are not verified: {case['case_id']}")
        native_bytes = _read(HERE, native)
        _assert(case["input_command"] in _display_text(native_bytes),
                f"Native log/input mismatch: {case['case_id']}")
        _assert(b"E_SOURCE_UNIMPLEMENTED" in _read(HERE, stderr), f"missing 3.0.0 handler stop: {case['case_id']}")
        _assert(b"AFTER_" not in _read(HERE, stdout), f"unexpected post-command marker: {case['case_id']}")

    analysis = by_id["SAVEVAR_ANALYSIS_DUPLICATE_DISTINCT_INDICES_20261116"]
    analysis_assets = _assets(analysis)
    main = next(a for a in analysis_assets.values() if a["path"].endswith("/input/MAIN.ERB"))
    state = next(a for a in analysis_assets.values() if a["path"].endswith("/input/STATE.ERH"))
    _assert(b'SAVEVAR "same-token-index-pair", "caption", ZZSVDUP:0, ZZSVDUP:1' in _read(HERE, main),
            "analysis fixture does not match the case")
    _assert(b"#DIM ZZSVDUP,2" in _read(HERE, state), "analysis state declaration mismatch")
    _assert(analysis.get("input_verification", {}).get("byte_identical") is True
            and len(analysis["input_verification"].get("modes", [])) == 3
            and len({row["main_sha256"] for row in analysis["input_verification"]["modes"]}) == 1
            and len({row["state_sha256"] for row in analysis["input_verification"]["modes"]}) == 1,
            "Analysis input bytes are not verified across all modes")
    projections = [a for a in analysis_assets.values() if a.get("exact_source_bytes_included") is False]
    _assert(len(projections) == 3, "analysis case must expose three normalized output views")
    for artifact in projections:
        raw = _read(HERE, artifact)
        _assert(b"F:\\" not in raw and b"C:\\Users" not in raw, "private path leaked into projection")

    trunc = by_id["LOADGLOBAL_CORRUPT_TRUNCATION_20261115"]
    trunc_assets = _assets(trunc)
    native_save = next(a for a in trunc_assets.values() if a["path"].endswith("native-global.sav"))
    py_save = next(a for a in trunc_assets.values() if a["path"].endswith("pyemuera-global.json"))
    _assert(len(_read(HERE, native_save)) == 163 and len(_read(HERE, py_save)) == 441,
            "truncated LOADGLOBAL save sizes mismatch")
    for cid in ("LOADGLOBAL_CORRUPT_TRUNCATION_20261115", "LOADGLOBAL_CORRUPT_SECOND_VALUE_20261115"):
        case = by_id[cid]
        values = _assets(case)
        fixture = next(a for a in values.values() if a["role"] == "input" and a["path"].endswith("SEARCHBOUND01.ERB"))
        _assert(case.get("input_command") == "LOADGLOBAL"
                and b"LOADGLOBAL" in _read(HERE, fixture), f"LOADGLOBAL input command mismatch: {cid}")
        native = next(a for a in values.values() if a["role"] == "input" and a["side"] == "Emuera" and a["path"].endswith(".sav"))
        public = next(a for a in values.values() if a["role"] == "input" and a["side"] == "PyEmuera 3.0.0" and a["path"].endswith(".json"))
        check = case.get("input_verification", {})
        _assert(check.get("native_sha256") == native["sha256"] and check.get("native_size") == native["size"]
                and check.get("pyemuera_3_0_0_sha256") == public["sha256"]
                and check.get("pyemuera_3_0_0_size") == public["size"]
                and check.get("same_corruption_bytes") is False,
                f"format-specific input mapping mismatch: {cid}")
    second = _assets(by_id["LOADGLOBAL_CORRUPT_SECOND_VALUE_20261115"])
    native_bad = next(a for a in second.values() if a["path"].endswith("native-global.sav"))
    py_bad = next(a for a in second.values() if a["path"].endswith("pyemuera-global.json"))
    _assert(b"BAD" in _read(HERE, native_bad), "Native second-value corruption bytes missing")
    _assert(b'"BAD"' in _read(HERE, py_bad), "PyEmuera second-value corruption bytes missing")

    chara = by_id["LOADCHARA_CORRUPT_ID_VERSION_HELPER_20261115"]
    _assert(len(chara["conditions"]) == 5, "LOADCHARA composite case must retain all five conditions")
    _assert([c["classification"] for c in chara["conditions"]] ==
            ["different_scoped", "matched_scoped", "matched_scoped", "matched_scoped", "matched_scoped"],
            "LOADCHARA condition classifications mismatch")
    chara_refs = _assets(chara)
    for condition in chara["conditions"]:
        _assert(condition.get("native_observation", {}).get("ja")
                and condition.get("native_observation", {}).get("en")
                and condition.get("pyemuera_observation", {}).get("ja")
                and condition.get("pyemuera_observation", {}).get("en"),
                f"missing side-specific observation: {condition['name']}")
        for side, field in (("Emuera", "native_sha256"), ("PyEmuera 3.0.0", "pyemuera_3_0_0_sha256")):
            erb = next(a for a in chara_refs.values() if a.get("condition") == condition["name"]
                       and a["role"] == "input" and a["side"] == side and a["path"].endswith(".ERB"))
            _assert(condition.get("input_verification", {}).get(field) == erb["sha256"]
                    and condition["input_verification"].get("byte_identical") is True,
                    f"condition fixture pair mismatch: {condition['name']}")
            _assert(condition["input_command"].encode("ascii") in _read(HERE, erb),
                    f"condition command/fixture mismatch: {condition['name']}:{side}")
        native_log = next(a for a in chara_refs.values() if a.get("condition") == condition["name"]
                          and a["role"] == "output" and a["side"] == "Emuera")
        public_log = next(a for a in chara_refs.values() if a.get("condition") == condition["name"]
                          and a["role"] == "output" and a["side"] == "PyEmuera 3.0.0")
        logs_equal = native_log["sha256"] == public_log["sha256"]
        _assert(logs_equal is (condition["classification"] == "matched_scoped"),
                f"condition classification/output mismatch: {condition['name']}")
    for side,needle in (("Emuera","Emuera-seed.dat"),("PyEmuera 3.0.0","PyEmuera-3.0.0-seed.dat")):
        seed = next(a for a in chara_refs.values() if a["path"].endswith(needle))
        corrupted = next(a for a in chara_refs.values() if a["condition"] == "corrupt" and a["role"] == "input" and a["side"] == side and a["path"].endswith("chara.dat"))
        before,after=_read(HERE,seed),_read(HERE,corrupted)
        diffs=[i for i,(x,y) in enumerate(zip(before,after)) if x!=y]
        _assert(len(before)==len(after) and diffs==[16] and before[16]==3 and after[16]==255,
                f"LOADCHARA mutation is not the audited one-byte change for {side}")

    _check_private_paths(HERE)
    _assert(build.INDEX_PATH.read_bytes() == build.render_index(data), "generated index.html is stale")
    expected_manifest=(json.dumps(build.file_manifest(),ensure_ascii=False,indent=2)+"\n").encode("utf-8")
    _assert(build.MANIFEST_PATH.read_bytes() == expected_manifest, "generated manifest.json is stale")
    return {"case_count":len(cases),"savevar_count":11,"corrupt_save_count":3,
            "artifact_count":sum(len(c.get("artifacts",[])) for c in cases),
            "private_path_scan":"passed","index_and_manifest":"current"}


if __name__ == "__main__":
    print(json.dumps(validate(), ensure_ascii=False, indent=2))
