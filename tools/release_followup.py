"""Re-evaluate a scoped follow-up against the original Emuera logs."""
from collections import Counter
from functools import cache
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

from export_regression import checked, document, require, rows
from file_set_manifest import safe_relative
from release_scope import NATIVE, native_bytes

# Use the *published* 3.5 observations to define the population, never as
# expected output for a comparison. Scope and expected logs come from v24.
PARENT = "2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572"
# These candidates retain the original 3.6.0 scenario observations.
INHERITED_ROSTERS = {"review-02": 4457, "review-03": 4461}
PLATFORMS = ("Wcp", "Wpp", "Lcp", "Lpp")


def previous(read, index):
    entry = index["release_histories"][PARENT]
    parent = document(checked(read(entry["path"]), entry["sha256"], "history"))
    require(parent["version"] == "3.5.0" and parent["main"]["native_sha256"] == NATIVE,
            "Previous scope must be a Native v24 comparison")
    ref = parent["archive"]
    with ZipFile(BytesIO(checked(read(ref["path"]), ref["sha256"], "archive"))) as bundle:
        raw = checked(bundle.read("main.jsonl"), ref["members"]["main.jsonl"], "main")
    return rows(raw, "id", "previous observations")


def check_terminal(root, read, terminal, member):
    """Replay the public comparator on captured channels, retaining absent contracts."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "harness/playlists"))
    try:
        from native_expectations import compare, load
    finally:
        sys.path.pop(0)
    raw = rows(member("terminal-runs.jsonl"), "id", "terminal captures")
    require(raw.keys() == terminal.keys(), "Different terminal cases")
    keys = {(cid, c["condition_key"]) for cid, item in terminal.items() for c in item["conditions"]}
    contracts = []
    for line in read("cases/native-expectations/main.jsonl").splitlines():
        record = document(line)
        cid = record["id"]
        if cid in terminal and (record["condition_key"] is None or (cid, record["condition_key"]) in keys):
            contracts.append(line)
    oracle = load(root.resolve(), "main", keys, content=b"\n".join(contracts))
    for cid, record in raw.items():
        expected = {c["condition_key"]: c for c in terminal[cid]["conditions"]}
        seen = set()
        for row in record["conditions"]:
            key = row["condition_key"]
            require(key in expected and key not in seen and row["version_capture"] == "identical_observation"
                    and row["candidate_run"] == row["version_run"], "Different version streams")
            seen.add(key)
            capture = {}
            for channel, ref in row["candidate_run"]["streams"].items():
                data = checked(member("streams/" + ref["sha256"]), ref["sha256"], channel)
                require(len(data) == ref["size"], "Truncated terminal capture")
                capture[channel] = data.decode("utf-16" if channel == "outputlog" else "utf-8", "replace")
            result = compare(oracle.get((cid, key), oracle.get((cid, None))), capture)
            require(result == row["native"] and result["outcome"] == expected[key]["native_outcome"],
                    "Terminal observation differs from the Native contract: " + cid)
        require(seen == expected.keys(), "Missing terminal condition")


def supplementary_replay(read, summary, member):
    """Bind the independent subset to its actual engine and original native logs."""
    ref = summary["supplementary_replay"]
    result = document(member("recheck.json"))
    require(result["schema"] == "pyemuera.survey-recheck.v1"
            and ref["member"] == "recheck.json"
            and result["engine_sha256"] == ref["pyz_sha256"] == summary["measurement"]["pyz_sha256"],
            "Supplementary replay engine differs")
    items = result["checks"]
    require(len(items) == ref["cases"] == 31
            and Counter(row["mode"] for row in items.values()) == {"tk": 29, "cli": 2}
            and (ref["tk"], ref["cli"]) == (29, 2), "Supplementary scope changed")
    for key, item in items.items():
        if "archive" in item:
            with ZipFile(BytesIO(read(safe_relative(item["archive"])))) as logs:
                native = logs.read(item["condition_key"] + "/native-outputlog.bin")
        else:
            inputs = {name: checked(native_bytes(read, safe_relative(info["path"]).replace("!", "#", 1)),
                                    info["sha256"], name)
                      for name, info in item["inputs"].items()}
            native = inputs[key + "/native.bin"]
        checked(native, item["expected"], key)
        if "diagnostic" in item:
            diagnostic = item["diagnostic"]
            text = native.decode("utf-16")
            require(diagnostic["file"] == "ERB/GRAPHICS233.ERB"
                    and diagnostic["line"] == 21 and "GRAPHICS233.ERBの21行目" in text
                    and diagnostic["diagnostic_message"] in text
                    and 0 < item["prefix_bytes"] < len(native),
                    "Missing native diagnostic")
            checked(native[:item["prefix_bytes"]], item["actual"], key + " stop prefix")
        elif key == "TWAITCASE01":
            # Only the measured wait varies. Bind both durations to their original logs.
            before, after = item["native_ms"], item["observed_ms"]
            require(type(before) is type(after) is int and min(before, after) >= 500,
                    "Early timed wait")
            marker = ("SURVEY_TWAIT_MS=" + str(before) + "\r\n").encode("utf-16-le")
            replacement = ("SURVEY_TWAIT_MS=" + str(after) + "\r\n").encode("utf-16-le")
            require(native.count(marker) == 1, "Missing native wait duration")
            checked(native.replace(marker, replacement), item["actual"], key + " wait markers")
        else:
            require(item["actual"] == item["expected"], "Supplementary log mismatch")


def inherited_scenarios(read, summary, member):
    """Validate retained review-01 observations without relabeling their engine SHA."""
    proof = summary.get("observation_inheritance")
    require(isinstance(proof, dict) and proof.get("schema") == "pyemuera.observation-inheritance.v1"
            and proof.get("review") == summary["review"]
            and proof.get("inherits_review") == "review-01"
            and proof.get("performance_oracle") is False,
            "Missing observation inheritance receipt")
    summary_path = safe_relative(proof["review01_summary_path"])
    receipts_path = safe_relative(proof["review01_receipts_path"])
    old_summary_raw = checked(read(summary_path), proof["review01_summary_sha256"],
                              "inherited review-01 summary")
    old = document(old_summary_raw)
    require(old.get("review") == "review-01" and old.get("version") == "3.6.0"
            and old["measurement"]["pyz_sha256"] == proof["observed_engine_sha256"]
            and old["measurement"]["source_zip_sha256"] == proof["observed_source_zip_sha256"]
            and old["archive"]["sha256"] == proof["review01_receipts_sha256"]
            and proof["review01_source_zip_sha256"] == old["distribution"]["source_zip_sha256"],
            "Observation inheritance points to a different review-01 source")
    old_receipt_raw = checked(read(receipts_path), proof["review01_receipts_sha256"],
                              "inherited review-01 receipts")
    with ZipFile(BytesIO(old_receipt_raw)) as archive:
        names = set(archive.namelist())
        require({"main.jsonl", "windows.json", "linux.json"} <= names,
                "Inherited review-01 receipt is incomplete")
        old_main = checked(archive.read("main.jsonl"),
                           old["archive"]["members"]["main.jsonl"], "review-01 main observations")
    inherited_main = checked(member("main.jsonl"), proof["review01_main_jsonl_sha256"],
                             "inherited main observations")
    require(document(member("inheritance.json")) == proof,
            "Receipt inheritance document differs from its summary")
    require(inherited_main == old_main and summary["main"] == old["main"],
            "Candidate changed the retained review-01 observation rows")
    observed = {row.get("engine_sha256") for row in old["main"]["current"].values()}
    require(observed == {proof["observed_engine_sha256"]},
            "Review-01 observation target SHA is not preserved consistently")
    main = rows(inherited_main, "id", "inherited review-01 main")
    require(len(main) == old["main"]["cases"], "Inherited main roster size differs")
    return main


def replay_scope(read, index, summary, member, root):
    if summary.get("review") in INHERITED_ROSTERS:
        return inherited_scenarios(read, summary, member)
    from observe_350_tk_compare import compare

    base = previous(read, index)
    scope = summary["main"]
    require(scope["parent"] == PARENT and scope["native_sha256"] == NATIVE
            and set(scope["current"]) == set(PLATFORMS), "Missing follow-up environment")
    targets = {cid for cid, row in base.items()
               if any(v["outcome"] == "environment_difference" for v in row["effective"].values())}
    engine = summary["measurement"]["pyz_sha256"]
    require(len(targets) == 10, "Unexpected environmental scope")
    old_pyz = index["publications"][PARENT]
    old = document(checked(read(old_pyz["path"]), old_pyz["sha256"], "prior distribution"))
    terminal = rows(member("terminal.jsonl"), "case_id", "terminal probes")
    require(len(terminal) == 14 and terminal.keys() <= base.keys()
            and targets.isdisjoint(terminal), "Unexpected terminal selection")
    for cid, row in terminal.items():
        # Some historical direct comparisons never needed a separate route plan.
        route = base[cid].get("route_plan")
        keys = (route["terminal_keys"] if route is not None else
                base[cid]["terminal_320_candidate"]["windows"]["conditions"])
        observations = row["conditions"]
        require(row["candidate_sha256"] == engine and row["baseline_sha256"] == old["pyz_sha256"]
                and row["p3_vs_native"] in {"matched_scoped", "unverified"}
                and row["p3_vs_3_5"] == "identical_observation"
                and len(observations) == len(keys) > 0
                and {c["condition_key"] for c in observations} == set(keys)
                and all(c["native_outcome"] == row["p3_vs_native"]
                        and c["p3_vs_3_5_observation"] == row["p3_vs_3_5"] for c in observations),
                "Unbound terminal comparison " + cid)

    check_terminal(root, read, terminal, member)
    cache_read = cache(read)
    native = cache(lambda key: native_bytes(cache_read, key))
    current = {cid: {"id": cid, "effective": {}, "followups": {}} for cid in base}
    for env in PLATFORMS:
        info = scope["current"][env]
        require(info["engine_sha256"] == engine and info["cases"] == len(targets)
                and info["os"] == ("windows" if env.startswith("W") else "linux")
                and info["implementation"] == ("CPython" if env.endswith("cp") else "PyPy"),
                "Wrong environment identity")
        observations = rows(member("tk/" + env + ".jsonl"), "id", "Tk observations")
        require(observations.keys() == targets, "Incomplete Tk retest")
        for cid, source in base.items():
            row = current[cid]
            outcome = source["effective"][env]["outcome"]
            basis = "retained-v350"
            if cid in targets:
                check = observations[cid]
                original, = source["current_alternate"][env]["checks"]
                spec, facts = check["spec"], check["facts"]
                require(spec["key"] == original["condition_key"]
                        and spec["mode"] == original["scope"]
                        and spec["engine_sha256"] == engine == facts["engine_sha256"]
                        and facts["window_system"] == ("win32" if env.startswith("W") else "x11")
                        and facts["viewable"], "Unbound Tk measurement " + cid)
                expected = checked(native(original["native"]), original["native_log_sha256"], cid)
                actual = checked(member("logs/" + facts["log_sha256"]), facts["log_sha256"], cid)
                result = compare(cid, spec, facts, expected, actual)
                outcome = result["outcome"]
                require(result == check["comparison"] and outcome in {"matched_scoped", "environment_difference"},
                        "Recorded and replayed Tk observations differ: " + cid)
                basis = "tk-v24"
                row["followups"][env] = dict(result, condition_key=spec["key"],
                    native=original["native"], native_log_sha256=original["native_log_sha256"],
                    log_sha256=facts["log_sha256"])
            elif env == "Wcp" and cid in terminal:
                row["terminal"] = terminal[cid]
                # A matching version pair alone cannot establish Native agreement.
                if terminal[cid]["p3_vs_native"] == "matched_scoped":
                    outcome, basis = "matched_scoped", "terminal-v24"
            row["effective"][env] = {"outcome": outcome, "basis": basis}
    return current


def totals(main):
    return {env: dict(Counter(row["effective"][env]["outcome"] for row in main.values()))
            for env in PLATFORMS}
