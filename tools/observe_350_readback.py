"""Check the 102 P6 readbacks using the main playlist captures, without rerunning any game.

Pass --engine PyEmuera.pyz --main RUN/main --output NEW_DIR. The adjacent
followups.jsonl is the default. With --followups PLAN/followups.jsonl alone
(in place of --main), validate the bindings and archived Windows or Linux
CPython observations and leave all candidate results unobserved.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import BadZipFile, ZipFile

from replay_350_evidence import (NATIVE, NATIVE_SHA256, ROOT, SAVED, check, identity, plan,
                                 read, read_rows, stream_delta, write_rows)
from survey_browser.compatibility_records import selected_value, verify_artifact
from native_expectations import (compare, evidence_path, expected_lines, lines, load,
                                 pyemuera_diagnostics, selected_state)
from native_replay import STOPPED_STATE_OBSERVER, read_compatibility_capture

ROUTE = "terminal_and_scope_review"
# The fixed_222 objects of just this route in plan02, keyed by case ID.
FIXED = "e8e7db735e240e959455e5296ee03f87332766c27f95ee30b84fef1200491a34"
CHECKPOINT = "TRAINLIFE220_STOP_INACTIVE_CHECKPOINT"
SHARED = "TRAINLIFE220_stop-inactive"
REGISTRY = ROOT / "compatibility/records.jsonl"
EXPECTATIONS = ROOT / "cases/native-expectations/main.jsonl"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def file_hashes(recipe):
    return {name: sha256(raw).hexdigest() for name, raw in recipe["files"].items()}


def bindings(path, cases):
    items = {i: row for i, row in read_rows(path, "id").items() if row["route"] == ROUTE}
    check(len(items) == 102 and identity({i: x["fixed_222"] for i, x in items.items()}) == FIXED,
          "Expected the 102 fixed readbacks from plan02")
    for cid, row in items.items():
        fixed = row["fixed_222"]
        name, pointer = fixed["原票パス・ポインタ"].split("#")
        raw = evidence_path(ROOT, name).read_bytes()
        original = selected_value(raw, {"pointer": pointer})
        check(sha256(raw).hexdigest() == fixed["原票SHA256"] and
              (pointer == f"/cases/{cid}" or original.get("case_id") == cid), f"Unbound original for {cid}")
        check(row["action"] == "check_observation_coverage" and not row["terminal_unverified"]
              and tuple(row["terminal_keys"]) == cases[cid], f"Changed terminal plan for {cid}")
    # The checkpoint is an alias. Only use the other row as an input to this ID.
    selected = items.keys() | {SHARED}
    keys = {(cid, key) for cid in selected for key in cases[cid]}
    raw = b"\n".join(line for line in EXPECTATIONS.read_bytes().splitlines()
                     if json.loads(line)["id"] in selected)
    contracts = load(ROOT, "main", keys, content=raw)
    check(contracts.keys() == keys and all(c["checks"] and not c["missing"] for c in contracts.values()),
          "Incomplete Native contracts")
    return items, contracts


def registered(items, cases, recipes):
    """Resolve the recorded Native selector, never a historical candidate value or verdict."""
    refs = read_rows(REGISTRY, "id")
    table = list(refs.values())
    runs = {row["case_id"]: row for row in table
            if row["kind"] == "run" and row["engine_sha256"] == NATIVE_SHA256}
    observations = {row["run_id"]: row for row in table
                    if row["kind"] == "observation" and row["channel"] == "state"}
    result = {}
    for cid, item in items.items():
        fixed = item["fixed_222"]
        record = fixed["readback"]
        if "registered_case_id" not in record:
            continue
        ids = record.get("registered_case_ids", [record["registered_case_id"]])
        labels = [x.split("@") for x in fixed["追補登録ID@records.jsonl行"].split("; ")]
        check([x for x, _ in labels] == ids and all(table[int(n) - 1]["id"] == x for x, n in labels),
              f"Missing registration for {cid}")
        keys = list(dict.fromkeys(cases[cid]))
        for j, name in enumerate(ids):
            run = runs[name]
            obs = observations[run["id"]]
            asset = refs[obs["evidence"][0]]
            raw = verify_artifact(ROOT, asset)
            doc = json.loads(raw)
            value = selected_value(raw, obs["selector"])
            check(refs[name]["related_case_id"] == cid and obs["status"] == "observed"
                  and asset["id"] in run["evidence"] and value == obs["value"], f"Bad projection for {cid}")
            selected = [keys[j]] if len(ids) > 1 else keys
            validate_inputs(cid, doc, [refs[x] for x in run["fixture"]], selected, recipes)
            if "condition_evidence" in doc:
                values = value
            elif "batch_conditions" in doc:
                values = {v["condition_key"]: value[k] for k, v in doc["batch_conditions"].items()}
            else:
                key, = selected
                values = {key: value}
            check(set(selected) == values.keys(), f"Missing condition projection for {cid}")
            for key, expected in values.items():
                check((cid, key) not in result, f"Duplicate registration for {cid}")
                result[cid, key] = (name, asset["sha256"], expected, doc)
    return result


def validate_inputs(cid, doc, assets, keys, recipes):
    stored = set()
    first = recipes[keys[0]]
    for asset in assets:
        raw = verify_artifact(ROOT, asset)
        path = ROOT / asset["path"]
        if path.suffix == ".zip":
            with ZipFile(path) as z:
                check({p[len(cid)+1:]: z.read(p) for p in z.namelist() if p.startswith(cid + "/")
                       and not p.endswith("/")} == first["files"], f"ZIP input mismatch for {cid}")
            stored.update(file_hashes(first).values())
        elif path.name in ("stdin.json", "input.bin"):
            check((json.loads(raw)["hex"] if path.suffix == ".json" else raw.hex()) == first["stdin_hex"],
                  f"Changed input for {cid}")
        else:
            stored.add(asset["sha256"])
    cond = doc.get("receipt", {}).get("condition", {})
    # The two array fixtures use CLI defaults. Native's default config is retained separately.
    native_only = {cond["fixture"][n]["sha256"] for n in cond.get("native_only_config", [])}
    check(stored == native_only | {h for k in keys for h in file_hashes(recipes[k]).values()},
          f"Fixture mismatch for {cid}")
    source = doc.get("source", {})
    for key in keys:
        recipe = recipes[key]
        for src in (doc, cond, source, doc.get("condition_evidence", {}).get(key, {})):
            for field in ("arguments", "replay_arguments", "candidate_arguments", "stdin_hex", "candidate_stdin_hex"):
                if field in src:
                    check(src[field] == recipe["arguments" if field.endswith("arguments") else "stdin_hex"],
                          f"Different {field} for {cid}")
            for field in ("condition_key", "key"):
                if field in src:
                    check(src[field] == key, f"Different key for {cid}")
            for field in ("fixture", "input_files", "emulator_input"):
                if field in src:
                    inputs = {n: x["sha256"] for n, x in src[field].items() if x["sha256"] not in native_only}
                    check(inputs == file_hashes(recipe), f"Different file placement for {cid}")


def checkpoint(item, cases, recipes, contracts):
    path = ROOT / "evidence/trainlife220-queue-copy-observed-historical/index.json"
    check(digest(path) == "0b44a102dcab66f1f6dc573566c756132d241420320226aff9b49a3bb64d1bb0",
          "Changed training index")
    data = read(path)["cases"]
    key, = cases[SHARED]
    old, = cases[CHECKPOINT]
    original = {x["file"].split("/inputs/")[1]: x["sha256"] for x in data[SHARED]["inputs"]}
    saved = item["fixed_222"]["readback"]["archived_native_log_sha256"]
    checks = contracts[SHARED, key]["checks"]
    check(data[CHECKPOINT]["related_case_ids"] == [SHARED]
          and file_hashes(recipes[key]) == original
          and sorted(file_hashes(recipes[old]).values()) == sorted(original.values())
          and all(recipes[key][f] == recipes[old][f] for f in ("arguments", "stdin_hex"))
          and {x["sha256"] for x in data[SHARED]["outputs"]["Emuera"]} == {saved}
          and {c["expected"]["sha256"] for c in checks} == {saved}
          and any(c.get("line", "").startswith("T|STOP_INACTIVE|") for c in checks)
          and any(c["kind"] == "transcript" for c in checks), "Unbound STOP_INACTIVE checkpoint")
    return key


def interval(rows, start, end):
    if rows.count(start) == rows.count(end) == 1:
        return rows[rows.index(start):rows.index(end) + 1]
    return []


def rules(cid, key, item, contract, projections):
    """Prove coverage by value and input. Return only the comparisons missing from ordered row checks."""
    cs = contract["checks"]
    expected = [c.get("line", c.get("value")) for c in cs]
    ref = cs[0]["expected"]
    fixed = item["fixed_222"]["readback"]
    if cid == CHECKPOINT:
        check(cs[0]["kind"] == "before_native_stop", "Missing original alias stop")
        return "shared_checkpoint", {}, {}
    if "lines" in fixed:
        # Only the old index omitted padding. Preserve every space in the actual comparison.
        window = interval(expected_lines(ROOT, ref, {}), expected[0], expected[-1])
        check(window == expected and [s.strip() for s in window if s.strip()] == fixed["lines"],
              f"Bad paired marker window for {cid}")
        return "paired_markers", {}, {"outputlog_window": window}

    name, pin, value, doc = projections[cid, key]
    link = dict(registration=name, projection_sha256=pin)
    group = "registered_values"
    extra = {}
    if cs[-1]["kind"] == "selected_state":
        group = "stop_slots_and_trace"
        check(value == expected[-1] and len(value) in (3, 7), f"Changed slots for {cid}")
        if len(value) == 7:
            extra["argument_trace"] = [c["line"] for c in cs if c["kind"] == "wrapped_output_line"]
    elif cs[0]["kind"] == "utf16_scalar_stop":
        group = "scalar_rejection"
        check(value == dict(line=expected[0][1], reached_completion=False, rejected_low_surrogate_index=True)
              and "下位サロゲート" in expected[0][2], f"Unbound rejection for {cid}")
    elif cs[-1]["kind"] == "transcript":
        group = "training_trace"
        # The transcript retains one extra marker. Rejoin only the declared wrapped rows.
        transcript = expected[-1].copy()
        for c in reversed(cs):
            if c["kind"] == "logical_output_line":
                start = c["expected"]["line"] - 1
                transcript[start:start + len(c["physical_rows"])] = [c["line"]]
        check(value == interval(transcript, expected[0], expected[-2]), f"Changed training projection for {cid}")
    else:
        if "trace" in value:
            diagnostic = value["diagnostic"]
            value = value["trace"] + ([diagnostic["location"], diagnostic["reason"]] if diagnostic else [])
        elif "outputlog" in value:
            if "debug" in value:
                group = "named_debug_line"
                debug = doc["source"]["debug"]
                prefix, = debug["starts"]
                sources = [debug["ref"]] if "ref" in debug else debug["disabled_receipts"]
                check(sources and all([s for s in expected_lines(ROOT, src, {}) if prefix in s] == value["debug"]
                                      for src in sources), f"Changed Native debug channel for {cid}")
                extra["debug_marker"] = [prefix, value["debug"]]
            value = value["outputlog"]
        elif "raw_log_lines" in doc:
            keys = ("ARG", "AFTER", "UNITS", "RAW", "DONE")
            for log in doc["native_logs"]:
                raw = expected_lines(ROOT, dict(log, encoding="utf-16"), {})
                check(all("".join(raw[n-1] for n in doc["raw_log_lines"][k]) == value[k] for k in keys),
                      f"Changed physical rows for {cid}")
            value = [value[k] for k in keys]
        check(value == expected, f"Terminal projection is incomplete for {cid}")

    if "condition_evidence" in doc or "batch_conditions" in doc or "receipt" in doc or "shared_batch" in doc:
        group = "full_outputlog_bytes"
        check(all(c["channel"] == "outputlog" and c["expected"]["sha256"] == ref["sha256"] for c in cs),
              f"Mixed output logs for {cid}")
        extra["outputlog_sha256"] = ref["sha256"]
    elif cid.startswith("OPCONT262_"):
        group = "operator_window"
        extra["stdout_window"] = interval(expected_lines(ROOT, ref, {}), expected[0], expected[-1])
        check(extra["stdout_window"], f"Missing operator window for {cid}")
    elif cid.startswith("PRINTLIST214_skip"):
        extra["outputlog_window"] = expected
    elif cid.startswith(("CALL_FAMILY_", "PRINTMODE_A_")) and not any(c["kind"] == "stop_location" for c in cs):
        extra["outputlog_lines"] = expected_lines(ROOT, ref, {})
    elif cs[0]["kind"] == "rendered_line":
        extra["outputlog_lines"] = expected_lines(ROOT, ref, {})

    # The regular line matcher allows extra lines. Bind the complete pre-stop effects too.
    stop = next((c for c in cs if c["kind"] in ("stop_location", "utf16_scalar_stop")), None)
    if stop and "argument_trace" not in extra:
        loc = stop["expected"]
        extra["before_stop"] = expected_lines(ROOT, loc, {})[:loc["line"] - 1] + [""]
    return group, link, extra


def evaluate(contract, extra, capture, terminal=None):
    receipt, actual = capture
    result = {"terminal": terminal or compare(contract, actual)["outcome"]}
    if actual is None:
        return result
    for kind, expected in extra.items():
        if kind == "outputlog_sha256":
            value = receipt["streams"].get("outputlog", {}).get("sha256")
        elif kind == "debug_marker":
            prefix, expected = expected
            value = [s for s in lines(actual["stderr"]) if prefix in s]
        elif kind == "argument_trace":
            value = [s for s in lines(actual["stdout"]) if s.startswith(("TRACE ", "AFTER ", "DONE "))]
        elif kind == "before_stop":
            value = lines(actual["stdout"])
        else:
            channel = kind.split("_")[0]
            value = lines(actual[channel]) if channel in actual else None
            if value is not None and kind.endswith("_window"):
                value = interval(value, expected[0], expected[-1])
        result[kind] = "unobserved" if value is None else "matched" if value == expected else "different"
    return result


def captures(folder, pin, cases, contracts, report):
    """Read only the requested streams. Recalculate the terminal checks using the original comparator."""
    info = read(folder / "summary.json")
    src = info["replay_inputs"]
    host = src["comparison_host"]
    rows = read_rows(folder / "cases.jsonl", "id")
    keys = {cid: [c["condition_key"] for c in row["conditions"]] for cid, row in rows.items()}
    check(info["mode"] == "compatibility" and info["engine_sha256"] == pin
          and info["native_sha256"] == NATIVE_SHA256 and src["suite"] == "main"
          and src["candidate_capture"] == "executed" and src["candidate_adapter"] == "builtin-pyemuera"
          and host == dict(os=sys.platform, python=sys.implementation.name, python_version=list(sys.version_info[:3]))
          and src["conditions_sha256"] == identity(keys) and src["expectations_sha256"] == digest(EXPECTATIONS)
          and src["comparator_sha256"] == report["comparator_sha256"]
          and src.get("state_observer_sha256") == digest(STOPPED_STATE_OBSERVER),
          "Wrong main replay, engine, host or comparator")
    report["main"] = dict(summary_sha256=digest(folder / "summary.json"),
                          cases_sha256=digest(folder / "cases.jsonl"), host=host)
    found, verified = {}, {}
    for cid in sorted({i for i, _ in contracts}):
        if cid not in rows:
            continue
        check(tuple(keys[cid]) == cases[cid], f"Changed main conditions for {cid}")
        for row in rows[cid]["conditions"]:
            key = row["condition_key"]
            run = row["candidate_run"]
            if key not in found:
                actual = None
                if run["termination"] == "exit":
                    actual = {}
                    for channel, ref in run["streams"].items():
                        check(channel in ("stdout", "stderr", "outputlog", "selected_state"), "Unknown stream")
                        file = folder / "captures" / key / "candidate" / (channel + ".bin")
                        raw = file.read_bytes()
                        check(len(raw) == ref["size"] and sha256(raw).hexdigest() == ref["sha256"],
                              f"Damaged capture {key} {channel}")
                        actual[channel] = (selected_state(raw) if channel == "selected_state"
                                           else raw.decode("utf-16" if channel == "outputlog" else "utf-8"))
                    actual.update(pyemuera_diagnostics(actual["stderr"], run["exit_code"], actual["stdout"]))
                found[key] = run, actual
            if (cid, key) not in verified:
                verified[cid, key] = compare(contracts[cid, key], found[key][1])
            check(found[key][0] == run and row["native"] == verified[cid, key],
                  f"Conflicting main receipt for {cid}")
    return found, {k: result["outcome"] for k, result in verified.items()}


def audit(args, host, pin):
    cases, recipes = plan("main")
    items, contracts = bindings(args.followups, cases)
    projections = registered(items, cases, recipes)
    shared = checkpoint(items[CHECKPOINT], cases, recipes, contracts)
    meta = read(NATIVE / "summary.json")["recomparison"]
    saved = meta["candidate_capture_source"]
    comparator = {n: digest(ROOT / "harness/playlists" / n)
                  for n in ("main.py", "native_replay.py", "native_expectations.py")}
    check(meta["expectations_sha256"] == digest(EXPECTATIONS) and meta["conditions_sha256"] == identity(cases)
          and meta["comparator_sha256"] == comparator, "Changed public replay inputs")
    prior, origin = read_compatibility_capture(ROOT / saved["path"], "main", host, SAVED, cases)
    check(origin["sha256"] == saved["sha256"], "Archived replay digest mismatch")
    report = dict(route=ROUTE, platform=host, python=sys.implementation.name,
                  python_version=list(sys.version_info[:3]), engine_sha256=pin, native_sha256=NATIVE_SHA256,
                  followups_sha256=digest(args.followups), fixed_sha256=FIXED, registry_sha256=digest(REGISTRY),
                  expectations_sha256=meta["expectations_sha256"], comparator_sha256=comparator,
                  observer_sha256=digest(Path(__file__)), state_observer_sha256=digest(STOPPED_STATE_OBSERVER),
                  archived_check=dict(engine_sha256=SAVED, archive=saved, host=origin["run"]["comparison_host"]),
                  additional_engine_runs=0, main=None)
    current, observed = captures(args.main, pin, cases, contracts, report) if args.main else ({}, {})
    results = []
    for cid, item in sorted(items.items()):
        checks = []
        status = set()
        for key in dict.fromkeys(cases[cid]):
            contract = contracts[cid, key]
            group, link, extra = rules(cid, key, item, contract, projections)
            archived = evaluate(contract, extra, prior[key])
            if cid == CHECKPOINT:
                archived["shared"] = compare(contracts[SHARED, shared], prior[shared][1])["outcome"]
                link.update(shared_id=SHARED, shared_key=shared,
                            shared_log_sha256=item["fixed_222"]["readback"]["archived_native_log_sha256"])
            check(set(archived.values()) <= {"matched", "matched_scoped"}, f"Review archived scope for {cid}")
            receipt = dict(condition_key=key, **link, terminal_checks=len(contract["checks"]),
                           channels=Counter(c["channel"] for c in contract["checks"]),
                           native_sources=sorted({c["expected"]["sha256"] for c in contract["checks"]}),
                           supplemental_checks=list(extra), archived_check=archived, candidate=None)
            if (cid, key) in observed:
                receipt["candidate_run_sha256"] = identity(current[key][0])
                now = evaluate(contract, extra, current[key], observed[cid, key])
                if cid == CHECKPOINT:
                    now["shared"] = observed.get((SHARED, shared), "unobserved")
                    if shared in current:
                        receipt["shared_changed_vs_archived"] = stream_delta(prior[shared][0], current[shared][0])
                receipt["candidate"] = now
                receipt["changed_vs_archived"] = stream_delta(prior[key][0], current[key][0])
                status.update(now.values())
            else:
                status.add("unobserved")
            checks.append(receipt)
        outcome = ("different" if "different" in status else
                   "matched_scoped" if status <= {"matched", "matched_scoped"} else "unobserved")
        coverage = ("shared_main" if cid == CHECKPOINT else
                    "read_main_streams" if any(c["supplemental_checks"] for c in checks) else "main_checks")
        results.append(dict(id=cid, route=ROUTE, scope=group, coverage=coverage,
                            original=item["fixed_222"]["原票パス・ポインタ"], conditions=checks, outcome=outcome))
    report.update(cases=len(results), terminal_entries=sum(len(cases[i]) for i in items),
                  case_conditions=sum(len(r["conditions"]) for r in results),
                  distinct_terminal_keys=len({k for i, k in contracts if i in items}),
                  shared_terminal_keys=[shared],
                  terminal_checks=sum(len(c["checks"]) for (i, _), c in contracts.items() if i in items),
                  scopes=Counter(r["scope"] for r in results), outcomes=Counter(r["outcome"] for r in results),
                  coverage=Counter(r["coverage"] for r in results),
                  archived_confirmed=sum(all(c["archived_check"]["terminal"] == "matched_scoped"
                                             for c in r["conditions"]) for r in results),
                  version_changes=[r["id"] for r in results if any(c.get("changed_vs_archived")
                                   or c.get("shared_changed_vs_archived") for c in r["conditions"])])
    check(digest(args.engine) == pin and digest(args.followups) == report["followups_sha256"],
          "Inputs changed during comparison")
    args.output.mkdir(parents=True)
    write_rows(args.output / "cases.jsonl", results)
    report["cases_sha256"] = digest(args.output / "cases.jsonl")
    (args.output / "summary.json").write_bytes(json.dumps(report, ensure_ascii=False, indent=2).encode() + b"\n")
    print(json.dumps(report["outcomes"], sort_keys=True))
    return int(bool(args.main) and report["outcomes"]["matched_scoped"] != len(items))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--main", type=Path, help="Main compatibility output including captures")
    parser.add_argument("--followups", type=Path, help="Defaults to the replay's followups.jsonl")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not args.followups:
        if not args.main:
            parser.error("Supply --main or --followups")
        args.followups = args.main.parent / "followups.jsonl"
    host = {"win32": "windows", "linux": "linux"}.get(sys.platform)
    if not host or args.output.exists() or args.output.resolve().is_relative_to(ROOT):
        parser.error("Use Windows or Linux and a new output directory outside the Survey")
    pin = digest(args.engine)
    with ZipFile(args.engine) as z:
        check(b'__version__ = "3.5.0"' in z.read("pyemuera/__init__.py").splitlines(),
              "Expected the integrated PyEmuera 3.5.0 zipapp")
    return audit(args, host, pin)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, BadZipFile, IndexError, KeyError, OSError, TypeError, ValueError) as exc:
        print(f"Incomplete readback ({type(exc).__name__}) {exc}", file=sys.stderr)
        raise SystemExit(2)
