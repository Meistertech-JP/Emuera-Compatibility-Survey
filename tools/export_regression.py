"""Export saved survey regressions or verify their accepted ZIP provenance.

The frozen product index is a historical input. New regressions are selected
from compatibility/records.jsonl by setting comparison.regression to
{"expected_observation_id": "<one of the comparison's observation IDs>"}.
No engine or saved replay command is executed by this tool.
"""

from __future__ import annotations

import argparse
import ast
from collections import Counter, defaultdict
from contextlib import ExitStack
from functools import cache
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo

from file_set_manifest import collision_key, is_link, safe_relative


ROOT = Path(__file__).resolve().parents[1]
BASELINE = "cases/regression-baseline.zip"
PRODUCT_COMMIT = "fd8ff6b7e63f1e2bc7ab51428f8b217bf516b4a3"
PRODUCT_SHA = "a26bc77060bd70626cac95e892d8a515e5d964bc9da0469efbb76106cc00826c"
PRODUCT_PYZ_SHA = "b7be49f9bff3c832d66bb666a8954bb92357cd93dc7fc818b98342e2288fb740"
SURVEY_SHA = "ad0eb8fe495aecfcf92574a0522c6a64882b212a5c240cf9ad59346395d33a12"
SURVEY_COMMIT = "4f6e417d41fa37b67b6586ce822159106d55ff15"
SURVEY_SIZE = 61107120
PUBLIC_BASE = "1306dcfe74a1b4fb0b6f42e08c8683b377cbf415"
MANIFEST = "manifests/public-file-set.json"
SCENARIOS = "results/survey.json"
REQUIREMENTS = "evidence/694-target-trace-20261117/requirements/requirements.jsonl"
IMPORT = "dev/SURVEY_REGRESSION_IMPORT.json"
STATUS = "dev/COMPATIBILITY_3_1_STATUS.json"
SAVE_LOAD = "dev/save-load-difference-ledger.json"
TRACE = "dev/SURVEY_REGRESSION_REQUIREMENT_TRACE.json"
RECEIPTS = "dev/survey-regression-receipts/"
READBACK = RECEIPTS + "c3-original953-current-readback.json"
INDEXES = (IMPORT, STATUS, SAVE_LOAD, TRACE, READBACK)
PRIVATE_LOCATOR = re.compile(r"(?i)\.(?:7z|docx|pdf)\b|(?:^|\s)[a-z]:[\\/]|\.codex[\\/]|chatgpt\.com/")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(raw, expected, name):
    require(digest(raw) == expected, f"SHA-256 mismatch: {name}")
    return raw


def reject_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def document(raw):
    return json.loads(raw, object_pairs_hook=reject_duplicates)


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")


def rows(raw, key, label):
    result = {}
    for line in raw.splitlines():
        row = document(line)
        identity = row[key]
        require(identity not in result, f"Duplicate {label} ID: {identity}")
        result[identity] = row
    return result


def index(values, key, label):
    result = {row[key]: row for row in values}
    require(len(result) == len(values), f"Duplicate {label} IDs")
    return result


def selected(value, pointer):
    """Resolve an RFC 6901 pointer without interpreting numeric object keys."""
    require(isinstance(pointer, str) and (not pointer or pointer.startswith("/")),
            f"Invalid JSON pointer: {pointer!r}")
    for token in pointer.split("/")[1:]:
        require(not re.search(r"~(?![01])", token), f"Invalid JSON pointer: {pointer}")
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            require(re.fullmatch(r"0|[1-9][0-9]*", token) is not None, f"Invalid list index: {pointer}")
            value = value[int(token)]
        else:
            value = value[token]
    return value


def check_portable(value, source):
    """Reject private archive or workstation locators in exported product values."""
    if isinstance(value, dict):
        for key, item in value.items():
            check_portable(key, source)
            check_portable(item, source)
    elif isinstance(value, list):
        for item in value:
            check_portable(item, source)
    elif isinstance(value, str):
        require(not PRIVATE_LOCATOR.search(value), f"Nonportable product locator in {source}")


def checkout_reader(root):
    root = Path(root).resolve()

    def read(name):
        path = root
        for part in safe_relative(name).split("/"):
            path /= part
            require(not is_link(local_path(path).lstat()), f"Linked survey path: {name}")
        return local_path(path).read_bytes()

    return read


def local_path(path):
    # Some frozen evidence paths exceed MAX_PATH under a normal checkout.
    if os.name != "nt":
        return path
    name = str(path)
    return Path("\\\\?\\UNC\\" + name[2:] if name.startswith("\\\\") else "\\\\?\\" + name)


def zip_files(archive):
    files = {}
    seen = set()
    for info in archive.infolist():
        require(info.filename == info.orig_filename, f"Truncated ZIP name: {info.orig_filename!r}")
        name = safe_relative(info.filename.rstrip("/") if info.is_dir() else info.filename)
        key = collision_key(name)
        require(key not in seen, f"Duplicate or colliding ZIP member: {name}")
        seen.add(key)
        require((info.external_attr >> 16) & 0o170000 != 0o120000, f"ZIP symlink: {name}")
        if not info.is_dir():
            files[name] = info
    return files


def open_pinned(stack, path, expected_sha, expected_size=None):
    stream = stack.enter_context(Path(path).open("rb"))
    size = os.fstat(stream.fileno()).st_size
    if expected_size is not None:
        require(size == expected_size, f"ZIP size mismatch: {path}")
    hasher = sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        hasher.update(block)
    actual_sha = hasher.hexdigest()
    require(expected_sha is None or actual_sha == expected_sha, f"ZIP SHA-256 mismatch: {path}")
    return stack.enter_context(ZipFile(stream)), actual_sha, size


def verify_final_zip(archive, expected_commit, fixed):
    files = zip_files(archive)
    commit = archive.comment.decode("ascii") if archive.comment else None
    require(commit is None or re.fullmatch(r"[0-9a-f]{40}", commit), "Invalid survey ZIP commit comment")
    require(expected_commit is None or commit == expected_commit, "Survey ZIP Git commit mismatch")
    if fixed:
        require(len(files) == 30193, "Survey ZIP file count changed")
    manifest = document(archive.read(MANIFEST))
    require(manifest["schema"] == "selected-file-set.v1" and manifest["roots"] == ["repo"]
            and manifest["manifest_location"] == {"root": "repo", "path": MANIFEST},
            "Unexpected survey manifest identity")
    entries = index(manifest["files"], "path", "manifest path")
    require(entries.keys() == files.keys() - {MANIFEST}, "Survey ZIP and manifest file sets differ")
    for name, entry in entries.items():
        require(entry["root"] == "repo" and files[name].file_size == entry["size"],
                f"Survey ZIP member size or root mismatch: {name}")
        checked(archive.read(files[name]), entry["sha256"], name)
    return len(files), commit


def product_snapshot(product):
    """Read original conditions, index revisions, fixtures and replay entry paths."""
    files = zip_files(product)
    checked(product.read("PyEmuera.pyz"), PRODUCT_PYZ_SHA, "product PyEmuera.pyz")
    sources = {name: product.read(name) for name in INDEXES}
    indexes = {name: document(sources[name]) for name in INDEXES}
    for name, value in indexes.items():
        check_portable(value, name)
    imports, ledger, trace = (indexes[name] for name in (IMPORT, SAVE_LOAD, TRACE))
    groups = imports["groups"]
    manifest_names = {g["manifest"] for g in groups.values()}
    manifest_names.update(g["case_map"] for g in groups.values() if "case_map" in g)
    manifests = {name: product.read(name) for name in manifest_names}
    parsed = {name: document(raw) for name, raw in manifests.items()}
    checked_paths = {}
    for group in groups.values():
        for field in ("manifest", "case_map", "input_archive"):
            if field in group:
                path = group[field]
                require(path.startswith("tests/fixtures/"), f"Non-fixture path: {path}")
                raw = manifests[path] if path in manifests else product.read(path)
                checked(raw, group[field + "_sha256"], path)
                checked_paths[path] = group[field + "_sha256"]
    conditions = {}
    for case_id, ref in imports["cases"].items():
        group = groups[ref["group"]]
        source = group.get("case_map", group["manifest"])
        value = selected(parsed[source], ref["pointer"])
        check_portable(value, source + "#" + ref["pointer"])
        conditions[case_id] = {"sha256": digest(encode(value)), "value": value}
    expectations = {}
    for row in ledger["cases"]:
        path, pointer = row["observed_expectation"].split("#", 1)
        if path not in parsed:
            raw = product.read(path)
            checked_paths[path] = digest(raw)
            parsed[path] = document(raw)
        value = selected(parsed[path], pointer)
        check_portable(value, path + "#" + pointer)
        expectations[row["case_id"]] = {"sha256": digest(encode(value)), "value": value}
    for name, expected in trace["receipt_files"].items():
        path = RECEIPTS + safe_relative(name)
        checked(product.read(path), expected, path)
        checked_paths[path] = expected

    replay_paths = set()
    for group in groups.values():
        replay = group.get("replay", "")
        replay_paths.update(re.findall(r"\btools/[A-Za-z0-9_]+\.py\b", replay))
        replay_paths.update("tests/" + module + ".py" for module in re.findall(r"\b(test_[A-Za-z0-9_]+)(?:\.py|\.)", replay))
        for test_id in [*group.get("test_ids", ()), *group.get("formal_test_ids", ()), group.get("test_id", "")]:
            if test_id:
                replay_paths.add("tests/" + test_id.split(".", 1)[0] + ".py")
    formal_tests = {test_id for row in trace["cases"].values() for test_id in row["formal_test_ids"]}
    test_paths = {"tests/" + name.split(".", 1)[0] + ".py" for name in formal_tests}
    replay_paths.update(test_paths)
    for row in ledger["cases"]:
        replay_paths.update(re.findall(r"\b(?:tests|tools)/[A-Za-z0-9_]+\.py\b", row["regression_test"]))
    for path in sorted(replay_paths):
        require(path in files, f"Missing product replay entry: {path}")
        checked_paths[path] = digest(product.read(path))
    modules = {path: ast.parse(product.read(path), filename=path) for path in test_paths}
    for test_id in formal_tests:
        module, *parts = test_id.split(".")
        node = modules[f"tests/{module}.py"]
        for name in parts:
            node = next((child for child in node.body if getattr(child, "name", None) == name), None)
            require(node is not None, f"Missing named test in source: {test_id}")
    fixture_roots = tuple(path.rsplit("/", 1)[0] + "/" for path in manifest_names
                          if path.count("/") > 2)
    fixture_inventory = {}
    for path in sorted(files):
        if path.startswith(fixture_roots) or path.startswith("tests/fixtures/survey-save-load/"):
            fixture_inventory[path] = digest(product.read(path))
    fixture_inventory.update({p: h for p, h in checked_paths.items() if p.startswith("tests/fixtures/")})
    return sources, {
        "conditions": conditions,
        "expectations": expectations,
        "members": checked_paths,
        "fixtures": fixture_inventory,
        "indexes": {name: digest(raw) for name, raw in sources.items()},
        "product_source_sha256": PRODUCT_SHA,
        "schema": "pyemuera-frozen-regression.v1",
    }


def baseline_data(read):
    with ZipFile(BytesIO(read(BASELINE))) as baseline:
        require(zip_files(baseline).keys() == {"index.json", *INDEXES}, "Unexpected regression baseline entries")
        metadata = document(baseline.read("index.json"))
        require(metadata["schema"] == "pyemuera-frozen-regression.v1" and
                metadata["product_source_sha256"] == PRODUCT_SHA, "Unknown regression baseline pin")
        sources = {name: checked(baseline.read(name), metadata["indexes"][name], name) for name in INDEXES}
    return sources, metadata


def asset_index(read):
    return rows(read("cases/artifacts.jsonl"), "id", "artifact")


def export_registered(root):
    """Return eligible comparisons with their original observations and run bindings."""
    root = Path(root).resolve()
    if not (root / "compatibility" / "records.jsonl").is_file():
        return []
    from survey_browser import compatibility_records

    registry = compatibility_records.load(root)
    output = []
    for comparison_id, comparison in sorted(registry.comparisons.items()):
        if "regression" not in comparison:
            continue
        expected_id = comparison["regression"]["expected_observation_id"]
        observations = [registry.observations[ref] for ref in comparison["observations"]]
        expected = registry.observations[expected_id]
        runs = [registry.runs[obs["run_id"]] for obs in observations]
        run = registry.runs[expected["run_id"]]
        artifact_ids = {ref for related in runs for ref in related["fixture"] + related["evidence"]}
        output.append({
            "id": comparison_id, "case_id": run["case_id"], "condition_id": run["condition_id"],
            "comparison": comparison, "expected": expected, "observations": observations,
            "fixture": run["fixture"], "execution": run["execution"], "runs": runs,
            "engine": registry.engines[run["engine_sha256"]],
            "artifacts": {ref: registry.artifacts[ref] for ref in sorted(artifact_ids)},
        })
    return output


def export_legacy(read, sources, metadata):
    imports, status, ledger, trace, readback = (document(sources[name]) for name in INDEXES)
    cases = rows(read("cases/cases.jsonl"), "case_id", "survey case")
    artifacts = asset_index(read)
    groups, references = imports["groups"], imports["cases"]
    require((len(groups), len(references), len(trace["cases"])) == (118, 1447, 953),
            "Unexpected frozen regression counts")
    require(references.keys() == metadata["conditions"].keys(), "Regression condition IDs changed")
    for cid, condition in metadata["conditions"].items():
        require(digest(encode(condition["value"])) == condition["sha256"], f"Invalid product condition: {cid}")
    require(trace["cases"].keys() == readback["cases"].keys(), "Original 953 IDs differ from C3 readback")
    require(imports["published_commit"] == PUBLIC_BASE, "Published survey baseline changed")
    scenarios = index(document(checked(read(SCENARIOS), trace["survey_catalog_sha256"], SCENARIOS))[
        "main_scenarios"], "case_id", "main scenario")
    catalog_path = imports["catalog_path"]
    historical = index(document(checked(read(catalog_path), imports["catalog_sha256"], catalog_path))[
        "main_scenarios"], "case_id", "historical difference")
    requirements = rows(checked(read(REQUIREMENTS), trace["requirements_sha256"], REQUIREMENTS),
                        "requirement_id", "requirement")
    require((len(scenarios), len(historical), len(requirements)) == (2898, 1071, 3359),
            "Unexpected pinned survey inventory")
    status_by_case = index(status["cases"], "case_id", "product status")
    require(historical.keys() == status_by_case.keys() and status["source_catalog_sha256"] == imports["catalog_sha256"],
            "Product status and survey difference inventory disagree")
    for cid, row in status_by_case.items():
        require(row["regression_group"] == references[cid]["group"]
                and row["historical_verdict"] == historical[cid]["verdict"]
                and row["targets"] == historical[cid]["targets"], f"Product status changed: {cid}")
        require(cases[cid]["historical_verdict"] == row["historical_verdict"]
                and cases[cid]["targets"] == row["targets"], f"Normalized historical difference changed: {cid}")
    save_load = index(ledger["cases"], "case_id", "SAVE/LOAD")
    require(len(save_load) == ledger["case_count"] == 36 and save_load.keys() <= trace["cases"].keys()
            and save_load.keys() == metadata["expectations"].keys(), "SAVE/LOAD regression set changed")
    for cid, expectation in metadata["expectations"].items():
        require(digest(encode(expectation["value"])) == expectation["sha256"], f"Invalid SAVE/LOAD expectation: {cid}")

    @cache
    def file_digest(path):
        return digest(read(path))

    @cache
    def survey_json(path):
        return document(read(path))

    def verify_artifact(entry):
        path = entry["path"]
        if "archive_member" not in entry:
            require(file_digest(path) == entry["sha256"], f"Artifact SHA-256 mismatch: {path}")
            return
        archive = checked(read(path), entry["archive_sha256"], path)
        with ZipFile(BytesIO(archive)) as zipped:
            member = safe_relative(entry["archive_member"])
            checked(zipped.read(member), entry["sha256"], f"{path}#{member}")

    output = {}
    used_artifacts = set()
    links_checked = set()
    for cid, trace_row in sorted(trace["cases"].items()):
        case, scenario = cases[cid], scenarios[cid]
        require(case["historical_verdict"] == scenario["scenario_verdict"] ==
                trace_row["historical_verdict"] == readback["cases"][cid]["historical_verdict"]
                and case["targets"] == scenario["targets"], f"Historical case changed: {cid}")
        ref = references[cid]
        group = groups[ref["group"]]
        binding = trace_row["fixture_or_condition"]
        condition = metadata["conditions"][cid]
        for field in ("manifest", "manifest_sha256", "case_map", "case_map_sha256"):
            require(binding.get(field) == group.get(field), f"Fixture binding changed: {cid}/{field}")
        require(binding["pointer"] == ref["pointer"] and binding["condition_sha256"] == condition["sha256"],
                f"Original regression condition changed: {cid}")
        original = trace_row["original_typed_requirement_ids"]
        added = trace_row["additional_witnesses"]
        require(bool(original) != bool(added), f"Ambiguous requirement linkage: {cid}")
        ids = set(original)
        for witness in added:
            require(witness["receipt"] in trace["receipt_files"] and witness["requirement_ids"],
                    f"Missing requirement witness: {cid}")
            ids.update(witness["requirement_ids"])
            require(all(requirements[r]["typed_key"]["kind"] == "structural_syntax"
                        for r in witness["related_structural_requirements"]), f"Invalid structural requirement: {cid}")
        require(all(requirements[r]["typed_key"] in case["targets"] for r in ids),
                f"Typed requirement linkage changed: {cid}")
        tests = trace_row["formal_test_ids"]
        require(tests == readback["cases"][cid]["formal_test_ids"]
                and (tests or group.get("replay")), f"Missing replay entry: {cid}")
        evidence = case["evidence"]
        fixture = evidence["inputs"]["case_linked_evidence"] + evidence["inputs"]["shared_inputs"]
        native = evidence["outputs"]["Emuera"]
        require(fixture and native, f"Missing survey fixture or native evidence: {cid}")
        for refs in (*evidence["inputs"].values(), *evidence["outputs"].values()):
            used_artifacts.update(refs)
        for link in evidence["supplemental_links"]:
            path, expected = link["path"], link.get("sha256")
            record_path, pointer = link.get("record_path"), link.get("record_pointer")
            key = (path, expected, record_path, pointer)
            if key in links_checked:
                continue
            actual = file_digest(path)
            require(not expected or actual == expected, f"Evidence SHA-256 mismatch: {path}")
            if pointer is not None:
                selected(survey_json(record_path or path), pointer)
            links_checked.add(key)
        output[cid] = {
            "survey_case": case, "fixture": fixture, "native_evidence": native,
            "import_reference": ref, "condition": condition, "requirement_trace": trace_row,
            "product_status": status_by_case[cid], "accepted_readback": readback["cases"][cid],
            "comparison_rule": {"source": "original_product_assertions", "scope": group["scope"],
                                "replay": group.get("replay"), "formal_test_ids": tests},
            "replay_binding_type": trace_row["regression_evidence_type"],
            "save_load_reference": save_load.get(cid), "save_load_expectation": metadata["expectations"].get(cid),
        }
    for aid in sorted(used_artifacts):
        verify_artifact(artifacts[aid])
    return {
        "cases": output,
        "artifacts": {aid: artifacts[aid] for aid in sorted(used_artifacts)},
        "import_index": imports, "status_index": status, "save_load_index": ledger,
        "trace": trace, "accepted_readback": readback,
        "conditions": metadata["conditions"], "product_members": metadata["members"],
        "product_fixtures": metadata["fixtures"], "product_indexes": metadata["indexes"],
        "historical_aliases": {cid: ref["historical_alias_of"] for cid, ref in references.items()
                               if "historical_alias_of" in ref},
        "product_only_reference_ids": sorted(references.keys() - cases.keys()),
        "supplemental_refs_verified": len(links_checked),
    }


def export_assets(root, survey_read=None, registered_only=False):
    root = Path(root).resolve()
    result = {"schema": "pyemuera-survey-regression.v1", "registered": export_registered(root)}
    if not registered_only:
        checkout = checkout_reader(root)
        result["legacy"] = export_legacy(survey_read or checkout, *baseline_data(checkout))
    return result


def write_assets(path, result, read, registered_read):
    """Write a new ZIP of selected survey bytes and the resolution index."""
    legacy = result.get("legacy", {})
    paths = {entry["path"]: read for entry in legacy.get("artifacts", {}).values()}
    for case in legacy.get("cases", {}).values():
        for link in case["survey_case"]["evidence"]["supplemental_links"]:
            paths[link["path"]] = read
            if link.get("record_path"):
                paths[link["record_path"]] = read
    for entry in result["registered"]:
        for artifact in entry["artifacts"].values():
            name = artifact["path"]
            if name in paths:
                require(paths[name](name) == registered_read(name), f"Different sources for asset path: {name}")
            paths[name] = registered_read
    with ZipFile(path, "x") as target:
        target.writestr(ZipInfo("regression.json"), encode(result) + b"\n", compress_type=ZIP_DEFLATED)
        for name, reader in sorted(paths.items()):
            target.writestr(ZipInfo("survey/" + safe_relative(name)), reader(name), compress_type=ZIP_DEFLATED)


def verify_provenance(root, survey_zip, product_source_zip, *, candidate=False, survey_sha=None, survey_commit=None):
    """Check the fixed survey baseline or a successor against the pinned product."""
    if not candidate:
        survey_sha, survey_commit = SURVEY_SHA, SURVEY_COMMIT
    with ExitStack() as stack:
        survey, actual_sha, actual_size = open_pinned(stack, survey_zip, survey_sha, None if candidate else SURVEY_SIZE)
        product, _, _ = open_pinned(stack, product_source_zip, PRODUCT_SHA)
        file_count, actual_commit = verify_final_zip(survey, survey_commit, fixed=not candidate)
        if candidate:
            require("tools/export_regression.py" in survey.namelist(), "Candidate is missing its export tool")
        sources, metadata = baseline_data(survey.read if candidate else checkout_reader(root))
        require(product_snapshot(product) == (sources, metadata),
                "Portable metadata differs from the accepted product source ZIP")
        result = export_legacy(survey.read, sources, metadata)
        previous = result["trace"]
        status_source = result["status_index"]["cli_scope_review_source"]
        evidence_map = survey.read(status_source["path"])
        mapped = document(evidence_map)
        scoped = [row for row in result["status_index"]["cases"]
                  if row.get("cli_scope_review", {}).get("reference", "").startswith("/cases/")]
        for row in scoped:
            final = selected(mapped, row["cli_scope_review"]["reference"])
            require((final["case_id"], final["verdict"], final["targets"]) ==
                    (row["case_id"], row["historical_verdict"], row["targets"]),
                    f"Old scope pointer now resolves to another case, verdict or target: {row['case_id']}")
        imports = result["import_index"]
        reference_counts = Counter(row["group"] for row in imports["cases"].values())
        product_by_hash = defaultdict(list)
        for path, sha in result["product_fixtures"].items():
            product_by_hash[sha].append(path)
        manifest = document(survey.read(MANIFEST))
        matching_product_fixtures = {path for row in manifest["files"] for path in product_by_hash[row["sha256"]]}
        return {
            "survey_commit": actual_commit, "survey_zip_sha256": actual_sha,
            "survey_zip_files": file_count, "survey_zip_bytes": actual_size,
            "survey_mode": "successor" if candidate else "fixed_baseline",
            "survey_outer_sha256_pinned": survey_sha is not None,
            "baseline_survey_commit": SURVEY_COMMIT, "baseline_survey_zip_sha256": SURVEY_SHA,
            "published_commit": PUBLIC_BASE, "product_commit": PRODUCT_COMMIT, "product_source_sha256": PRODUCT_SHA,
            "product_pyz_sha256": PRODUCT_PYZ_SHA,
            "previous_trace_zip_sha256": previous["survey_zip_sha256"],
            "previous_compatible_zip_sha256": previous["verified_catalog_compatible_zip_sha256"],
            "previous_evidence_map": status_source,
            "final_evidence_map_sha256": digest(evidence_map),
            "historical_evidence_map_case_pointers_verified": len(scoped),
            "unchanged_difference_catalog_sha256": result["import_index"]["catalog_sha256"],
            "unchanged_scenario_catalog_sha256": previous["survey_catalog_sha256"],
            "unchanged_requirements_sha256": previous["requirements_sha256"],
            "cases": len(result["cases"]), "groups": len(imports["groups"]),
            "import_references": len(imports["cases"]),
            "historical_aliases": result["historical_aliases"],
            "product_only_reference_ids": result["product_only_reference_ids"],
            "group_count_differences": {
                name: {"recorded": group["case_count"], "references": reference_counts[name]}
                for name, group in imports["groups"].items() if group["case_count"] != reference_counts[name]
            },
            "save_load_cases": len(result["save_load_index"]["cases"]),
            "artifact_ids_verified": len(result["artifacts"]),
            "supplemental_refs_verified": result["supplemental_refs_verified"],
            "product_fixture_files_verified": len(result["product_fixtures"]),
            "product_fixture_files_present_by_sha_in_survey": len(matching_product_fixtures),
            "replay_binding_types": dict(Counter(row["regression_evidence_type"] for row in previous["cases"].values())),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="survey checkout or extracted survey root")
    sub = parser.add_subparsers(dest="command", required=True)
    export = sub.add_parser("export", help="write JSON to stdout, or package JSON and survey evidence")
    export.add_argument("--registered-only", action="store_true", help="export opted-in canonical comparisons only")
    export.add_argument("--survey-zip", type=Path, help="read frozen survey evidence from the pinned final ZIP")
    export.add_argument("--output", type=Path, help="new asset ZIP path")
    verify = sub.add_parser("verify-provenance", help="verify both accepted ZIPs and the portable regression metadata")
    verify.add_argument("--survey-zip", type=Path, required=True)
    verify.add_argument("--product-source-zip", type=Path, required=True)
    verify.add_argument("--candidate", action="store_true", help="verify a successor ZIP with its embedded manifest and metadata")
    verify.add_argument("--survey-sha256", help="optional expected outer SHA-256 for a successor ZIP")
    verify.add_argument("--survey-commit", help="optional expected Git ZIP comment for a successor ZIP")
    args = parser.parse_args()
    try:
        if args.command == "verify-provenance":
            if not args.candidate and (args.survey_sha256 or args.survey_commit):
                parser.error("--survey-sha256 and --survey-commit require --candidate")
            result = verify_provenance(args.root, args.survey_zip, args.product_source_zip, candidate=args.candidate,
                                       survey_sha=args.survey_sha256, survey_commit=args.survey_commit)
        else:
            with ExitStack() as stack:
                reader = checkout_reader(args.root)
                if args.survey_zip:
                    survey, _, _ = open_pinned(stack, args.survey_zip, SURVEY_SHA, SURVEY_SIZE)
                    reader = survey.read
                result = export_assets(args.root, reader, args.registered_only)
                if args.output:
                    write_assets(args.output, result, reader, checkout_reader(args.root))
                    return
        sys.stdout.buffer.write(encode(result) + b"\n")
    except (BadZipFile, IndexError, KeyError, OSError, ValueError) as exc:
        parser.exit(1, f"Regression export failed: {exc}\n")


if __name__ == "__main__":
    main()
