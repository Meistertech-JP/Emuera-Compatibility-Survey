"""Verify the published C2 baseline and the three v24 boundaries offline.

Run with Python 3.10+ from a public checkout or extracted survey ZIP:
    python -I -B tools/verify_public_c2.py
The JSON report distinguishes saved observations from the scope decision.
"""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "manifests/public-file-set.json"
HISTORICAL = "results/survey.json"
HISTORICAL_SHA256 = "499652bad50c7e39576df8cbbc7d718d2aabd23d3c79298c8dfbdfd6dca4501f"
BOUNDARIES = "cases/c2-boundaries.jsonl"
STOP_INDEX = "evidence/varsave-ref-stop-replays-198/index.json"
REF_INDEX = "evidence/refcommand-parser-boundary/index.json"
DEC_INDEX = "evidence/paired-launch-replays-20261127/index.json"
NATIVE = "vendor/emuera/Emuera1824-v24-with-notices.zip"
ADDITIONAL = "evidence/direct-conditions-and-bounded-routes/additional-replay-expected.json"
COMPARISONS = "evidence/case-condition-comparisons/"
PERSIST = "VARSAVE207_UNREACHED_PLAN"
REFERENCE = "REFCOMMAND210_UNREACHED_REBIND"
DECREMENT = "CASE289_ABORT_DEC_NONLVALUE_RAW_TEXT_SERIALIZATION"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON key")
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique_object)


def rows(raw, key):
    records = [decode(line) for line in raw.splitlines()]
    indexed = {row[key]: row for row in records}
    require(len(indexed) == len(records), f"Duplicate {key}")
    return indexed


def run_saved(root, read, script, *args):
    read(script)
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", str(root / script), *args],
        cwd=root, capture_output=True, encoding="utf-8", errors="backslashreplace",
    )
    require(result.returncode == 0, f"{script}: {result.stderr.strip()}")
    return result.stdout.strip()


def check_catalog(root, read):
    raw = read(HISTORICAL)
    require(sha256(raw).hexdigest() == HISTORICAL_SHA256, "Historical survey pin changed")
    historical = decode(raw)["main_scenarios"]
    case_ids = {row["case_id"] for row in historical}
    current = rows(read("cases/cases.jsonl"), "case_id")
    require(len(historical) == len(case_ids) == 2898 and case_ids == current.keys(),
            "Main case identities differ from the historical catalog")

    script = "tools/query.py"
    read(script)
    lookup = runpy.run_path(str(root / script))["_case_evidence_lookup"](root)
    verdicts = Counter()
    routes = {"additional": set(), "collisions": set()}
    stored_route_ids = set()
    for row in historical:
        cid, verdict, targets = row["case_id"], row["scenario_verdict"], row["targets"]
        projected = lookup(cid)
        require(projected["case_id"] == cid
                and projected["historical_verdict"] == current[cid]["historical_verdict"] == verdict
                and projected["targets"] == current[cid]["targets"] == targets,
                f"Case identity, verdict or typed targets differ: {cid}")
        verdicts[verdict] += 1
        reproduction = projected.get("reproduction_routes", {})
        if "stored_observation_check" in reproduction:
            stored_route_ids.add(cid)
        if "direct_condition_replay" in reproduction:
            routes[reproduction["direct_condition_replay"]["mode"]].add(cid)

    expected = decode(read(ADDITIONAL))["scopes"]
    require(routes.keys() == expected.keys() and not routes["additional"] & routes["collisions"],
            "Invalid additional replay scopes")
    for mode, count in (("additional", 54), ("collisions", 4)):
        entries = expected[mode]["cases"]
        require(len(entries) == count == len(routes[mode])
                and {row["case_id"] for row in entries.values()} == routes[mode],
                f"Replay expectations do not cover the exact registered {mode} case set")
    return verdicts, routes, stored_route_ids, current


def check_boundaries(files, dispositions, verdicts):
    root, read = files.root, files.read
    records = {}
    for cid, path in ((PERSIST, STOP_INDEX), (REFERENCE, REF_INDEX), (DECREMENT, DEC_INDEX)):
        scope = dispositions[cid]
        require(scope["disposition"] == "owner_accepted_unreachable"
                and scope["decision_date"] == "2026-11-30"
                and scope["record"] == {"path": path, "pointer": "/cases/" + cid}
                and scope["unobserved"], f"Invalid C2 scope decision: {cid}")
        records[cid] = decode(read(path))["cases"][cid]
        require(records[cid]["historical_verdict"] == verdicts[cid],
                f"Boundary and historical verdict differ: {cid}")

    script = "tools/verify_observation_boundaries.py"
    read(script)
    stopped = runpy.run_path(str(root / script))
    stop_index = decode(read(STOP_INDEX))
    public_stops = stopped["stop_rows"](read, {STOP_INDEX: stop_index})

    script = "evidence/refcommand-parser-boundary/check_refcommand.py"
    read(script)
    # The existing verifier takes an object with a read(name) method, as ZipFile provides.
    ref = runpy.run_path(str(root / script))["verify_public"](files)
    ref_source = decode(read(REF_INDEX))["guard"]
    native_source, = [row for row in ref_source["source"] if row["member"].endswith("/Instraction.Child.cs")]
    with ZipFile(BytesIO(read(NATIVE))) as bundle:
        with ZipFile(BytesIO(bundle.read("Emuera1824+v24.zip"))) as native:
            source = native.read(native_source["member"]).decode("utf-8-sig").splitlines()
    for declaration, stop, command in ((1434, 1444, "SAVEVAR"), (1452, 1462, "LOADVAR")):
        require(f"class {command}_Instruction" in source[declaration - 1]
                and source[stop - 1].strip() == "throw new NotImplCodeEE();",
                f"Native v24 {command} source boundary differs")

    persist = records[PERSIST]
    markers = {}
    for cid in persist["related_case_ids"]:
        log, = stop_index["cases"][cid]["saved_native_outputs"]
        raw = stopped["load"](read, log["path"], log["sha256"])
        history = raw.decode("utf-16").splitlines()
        marker, = [line for line in history if line.startswith("BEFORE_")]
        require(not any(line.startswith(("AFTER_", "DONE")) for line in history),
                f"Unexpected continuation marker: {cid}")
        markers[cid] = marker

    case289 = decode(run_saved(root, read, "evidence/dec-nonlvalue-exact-followup/replay.py"))
    require(case289["historical_case"] == DECREMENT and case289["historical_verdict"] == verdicts[DECREMENT],
            "The saved CASE289 successor is attached to a different historical case")
    register = "evidence/case-register-2898-20261117/cases.jsonl"
    original_fields = rows(read(register), "case_id")[DECREMENT]["fields"]
    require(decode(original_fields["fixtures_and_initial_state"])["target_reached"] is False,
            "Original CASE289 register no longer records a pre-target stop")
    fixture = "evidence/dec-nonlvalue-exact-followup/inputs/ERB/REVIEW.ERB"
    statements = read(fixture).decode("utf-8-sig").splitlines()
    line = case289["stop_line"]
    require(statements[line - 2:line] == ["WAIT", "C=--(A+1)"]
            and statements[line + 5] == "OUTPUTLOG", "CASE289 fixture boundary differs")
    for run in records[DECREMENT]["comparison"]["native_runs"].values():
        history = read(run["outputs"]["game/emuera.log"]["path"]).decode("utf-16").splitlines()
        require(not any(row.startswith(("REVIEW AFTER ", "REVIEW STATE ", "REVIEW DONE ")) for row in history),
                "Unexpected CASE289 post-fault output")

    return {
        PERSIST: {
            "native_stop_line": 15, "native_prefault_markers": markers,
            "planned_post_command_observations": persist["planned_post_command_observations"],
            "observed_post_command_observations": persist["observed_post_command_observations"],
            "checked_child_cases": sorted(public_stops[PERSIST]["observations"]),
        },
        REFERENCE: {"native_stop_line": 14, **ref},
        DECREMENT: {
            "original_capture": {
                "target_reached": False, "source": register, "evidence_kind": "historical_projection",
                "observation": original_fields["observation_points_and_comparison"],
            },
            "fixed_input_followup": case289, "unreached_erb_lines": [line + 1, line + 6],
        },
    }


class PublicFiles:
    def __init__(self, root):
        self.root = root.resolve(strict=True)
        records = decode((self.root / MANIFEST).read_bytes())["files"]
        self.entries = {entry["path"]: entry for entry in records if entry["root"] == "repo"}
        require(len(self.entries) == len(records), "Invalid or duplicate public manifest entries")

    def read(self, name):
        entry = self.entries[name]
        file = (self.root / name).resolve(strict=True)
        require(file.is_relative_to(self.root), f"Public reference escapes repository: {name}")
        raw = file.read_bytes()
        require(len(raw) == entry["size"] and sha256(raw).hexdigest() == entry["sha256"],
                f"Public file differs from its manifest entry: {name}")
        return raw


def verify(root=ROOT):
    require(__debug__, "Assertions must be enabled for the saved evidence verifiers")
    files = PublicFiles(root)
    root, read = files.root, files.read
    verdict_counts, routes, stored_ids, ledger = check_catalog(root, read)
    stored = decode(run_saved(root, read, "harness/verify_historical_observations.py"))
    require(stored["verified_cases"] == len(stored_ids) == 917 and stored["cases"].keys() == stored_ids,
            "Stored observations differ from the historical baseline or published case routes")
    read(COMPARISONS + "index.json")
    comparison = run_saved(root, read, COMPARISONS + "check.py", str(root))
    matched = re.fullmatch(r"1158 observations with (\d+) distinct verified evidence files", comparison)
    require(matched is not None, "Case-condition comparison baseline differs")

    boundary_path = root / BOUNDARIES
    require(boundary_path.resolve(strict=True).is_relative_to(root), "C2 decision file escapes repository")
    scope_data = read(BOUNDARIES) if BOUNDARIES in files.entries else boundary_path.read_bytes()
    dispositions = rows(scope_data, "case_id")
    require(dispositions.keys() == {PERSIST, REFERENCE, DECREMENT}, "Expected the exact three scoped C2 decisions")
    verdicts = {cid: ledger[cid]["historical_verdict"] for cid in dispositions}
    actual = check_boundaries(files, dispositions, verdicts)

    return {
        "public_baseline": {
            "historical_catalog_sha256": HISTORICAL_SHA256,
            "historical_cases": sum(verdict_counts.values()), "historical_verdicts": verdict_counts,
            "stored_observations_checked": stored["verified_cases"],
            "case_condition_comparison_records_checked": 1158,
            "distinct_comparison_evidence_files_checked": int(matched[1]),
            "registered_replay_expectations": {mode: len(ids) for mode, ids in routes.items()},
            "replay_check_scope": "Case identities and published expectations. Engine executions performed: 0.",
        },
        "scope_decision": {
            "owner_approved_finite_c2_remaining_actions": 0,
            "recorded_post_stop_gaps": len(actual),
            "approval_provenance": "Public scope declaration. Original authorization and full C2 acceptance audit are retained separately.",
        },
        "boundaries": {
            cid: {**dispositions[cid], "historical_verdict": verdicts[cid], "verified_evidence": actual[cid]}
            for cid in dispositions
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Path to a public checkout or extracted survey ZIP")
    args = parser.parse_args()
    try:
        report = verify(args.root)
    except (AssertionError, OSError, ValueError, KeyError, IndexError, BadZipFile) as error:
        parser.exit(1, f"Public C2 verification failed: {error or type(error).__name__}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
