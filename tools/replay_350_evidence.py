"""Read frozen Survey 1.2.0 receipts. Never promote a former verdict to a new run."""
from collections import Counter
from dataclasses import dataclass
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from check_350_inheritance import NATIVE, ROOT, VERSION, read, rows
from survey_suites import NATIVE_PLAYLIST_DIRECTORY, SYNTAX_REPLAY, _native_playlist_records, repository_file

sys.path.insert(0, str(ROOT / "harness/playlists"))
from native_replay import NATIVE_SHA256, SUITES, change_from_native, encode, identity, plan, read_rows
from main import check

SAVED = "15eca211905795ea83ad9b5cbb8303e1ded576e5d428d9fb68b5cb41b92fd3e3"
M3 = VERSION / "review-05-03f8e194"


def write_rows(path, data):
    with path.open("xb") as stream:
        for row in data:
            stream.write(encode(row) + b"\n")


def keys(row):
    return [c["condition_key"] for c in row["conditions"]]


def stream_delta(before, after):
    fields = [k for k in ("termination", "exit_code") if before.get(k) != after.get(k)]
    left, right = before.get("streams", {}), after.get("streams", {})
    return fields + sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k))


@dataclass
class Playlist:
    name: str
    records: dict
    source: dict

    def compare(self, folder, selected, pin, summary, code):
        current = read_rows(folder / "cases.jsonl", "id")
        data = summary["replay_inputs"]
        outcomes = Counter(r["outcome"] for r in current.values())
        check(current.keys() == selected and summary["mode"] == "compatibility"
              and data["suite"] == self.name and data["candidate_capture"] == "executed"
              and data["candidate_adapter"] == "builtin-pyemuera"
              and data["comparison_host"]["os"] == sys.platform
              and summary["native_sha256"] == NATIVE_SHA256 and summary["engine_sha256"] == pin
              and data["expectations_sha256"] == self.source["expectations_sha256"]
              and data["conditions_sha256"] == identity({i: keys(self.records[i]) for i in selected})
              and outcomes == summary["outcomes"] and code == int(set(outcomes) != {"matched_scoped"}),
              f"Unexpected {self.name} replay identity, roster or totals")
        changes, alerts, comparisons, normalized = [], [], [], []
        for cid, result in current.items():
            prior = self.records[cid]
            check(keys(result) == keys(prior), f"Changed conditions for {cid}")
            bad = result["outcome"] != prior["outcome"]
            for old, new in zip(prior["conditions"], result["conditions"]):
                a, b = old["candidate_run"], new["candidate_run"]
                delta = stream_delta(a, b)
                was, now = old["native"]["outcome"], new["native"]["outcome"]
                bad |= now != was or b["termination"] != "exit"
                transcript = [c for c in old["native"]["checks"] if c["channel"] == "analysis_log"]
                same_log = bool(transcript) and transcript == [
                    c for c in new["native"]["checks"] if c["channel"] == "analysis_log"]
                if delta:
                    changes.append(cid)
                    if same_log:
                        normalized.append(cid)
                comparisons.append(dict(id=cid, condition_key=new["condition_key"], changed=delta,
                                        saved_run=a, candidate_run=b, saved_native=was, current_native=now,
                                        analysis_checks_equal=same_log if transcript else None,
                                        change_from_native=change_from_native(now, was)))
            if bad:
                alerts.append(cid)
        write_rows(folder / "vs-3.2.0.jsonl", comparisons)
        return dict(native_terminal=outcomes, native_alerts=alerts, version_changes=sorted(set(changes)),
                    raw_changes_with_same_analysis_checks=normalized,
                    conditions=len(comparisons), changed_conditions=len(changes), driver_exit=code)


def baseline(host):
    main = read(NATIVE / "summary.json")
    extra = read(ROOT / NATIVE_PLAYLIST_DIRECTORY / "supplemental.json")
    sources = {"main": main["recomparison"], "syntax": read(ROOT / SYNTAX_REPLAY),
               "supplemental": extra["followups"][-1]}
    suites = {}
    for suite, ref in sources.items():
        report = dict(ref, suite=suite, native_sha256=NATIVE_SHA256)
        archive = dict(_native_playlist_records(ROOT, report, ref, SAVED))
        records = {r["id"]: r for r in archive[host]}
        with ZipFile(ROOT / ref["archive"]["path"]) as z:
            saved = json.loads(z.read(host + "/summary.json"))
        capture = saved.get("candidate_capture_source", {}).get("run", saved["replay_inputs"])
        conditions, _ = plan(suite)
        roster = read_rows(ROOT / f"cases/{SUITES[suite]}.jsonl", "case_id" if suite == "main" else "id")
        expected = ROOT / f"cases/native-expectations/{suite}.jsonl"
        check(conditions.keys() == records.keys() == roster.keys()
              and identity(conditions) == ref["conditions_sha256"]
              and sha256(expected.read_bytes()).hexdigest() == ref["expectations_sha256"],
              f"Survey inputs or Native contracts changed for {suite}")
        suites[suite] = Playlist(suite, records, dict(engine_sha256=SAVED, platform=host,
            recorded_runtime=capture["comparison_host"],
            archive=ref["archive"]["path"], sha256=ref["archive"]["sha256"],
            expectations_sha256=ref["expectations_sha256"], conditions_sha256=ref["conditions_sha256"]))
    return suites


@cache
def evidence_hash(path):
    return sha256(repository_file(ROOT, path).read_bytes()).hexdigest()


def route(cid, detail, fixed):
    if cid.startswith("TEXTIO_PARENT_NORMAL_"):
        return "text_file_bytes"
    if not detail or set(detail["current_replay"].values()) == {"matched_scoped"}:
        if fixed and "_JSONL_GRAPHICS" in fixed["追補登録ID@records.jsonl行"]:
            return "graphics_state"
        if fixed and cid.startswith("DEBUGOUTPUT218_"):
            return "tk_debug"
        if fixed and fixed["別条件・後継ID"]:
            return "fixed_companion"
        return "terminal_and_scope_review" if fixed else "terminal"
    names = {Path(e["path"]).name for e in detail["evidence"]}
    if "native-before-terminal-input.zip" in names:
        return "before_input"
    if "native-unattended-followup.zip" in names:
        return "observer_log"
    if "successor-observations.jsonl" in names:
        return "called_operator" if cid.endswith("-uncalled") else "successor"
    if "alternate-captures.zip" in names:
        if cid.startswith(("FONTCLIENT", "HTMLBUFFER", "UIQUERY", "ONEINPUT")):
            return "tk_pointer" if "_mouse" in cid else "tk_display_input"
        return "save_slot" if cid.startswith("DATA_QUERY_") else "quit_log"
    if "skip-and-collision-followup.zip" in names:
        return "skip_collision"
    if "twait-zero-suspension-followup.zip" in names:
        return "twait_zero"
    if "clock-observations.zip" in names:
        return "p37" if cid.startswith("P37_") else "clock_interval"
    if cid in {"TWAITCASE01", "WAITCASE01"}:
        return "wait_history_timing"
    if names & {"gui-observations.jsonl", "graphics-gui-observations.jsonl", "native-right-click.log",
                "active-warm-06-observations.zip", "cold-key-observations.zip", "classic-viewports-followup.zip",
                "classic243-dimension-scoped.zip", "classic243-inactive-exact-receipts-review06.zip",
                "fontclient-clientdim-06-observations.zip", "key-and-timed-wait-followup.zip",
                "tinput-recovered-06-observations.zip", "native-timed-empty-integer-followup.zip"} or any("-tk-" in n for n in names):
        return "tk_display_input"
    if cid.startswith(("LOADREAD", "LOADCHARA_", "DATA_QUERY_", "SAVELOADALLOW", "SAVEWRITE")):
        return "save_slot"
    if any(n.startswith(("save", "persist-", "native-text-global", "read-only-")) for n in names):
        return "save_slot"
    if "compact-native-observations-06.zip" in names and cid.startswith("PRINT"):
        return "wait_history_timing"
    if any(n.startswith(("rand-", "stopped-state", "compact-native")) for n in names):
        return "stop_state_rng"
    if cid.startswith(("TWAIT", "WAIT")):
        return "wait_history_timing"
    if any(n.startswith(("wait-", "printwait-", "await-")) for n in names):
        return "wait_history_timing"
    return "diagnostic_or_input"


def followups(host, records, selected):
    summary = read(M3 / "summary.json")
    m3 = summary["m3_case_evidence"]
    path = M3 / m3["path"]
    check(sha256(path.read_bytes()).hexdigest() == m3["sha256"], "M3 digest mismatch")
    fixed = read_rows(path, "case_id")
    old = {r["case_id"]: r for r in rows(VERSION / "fixture-readback/readback.jsonl")
           if r["status"] not in ("case_label_readback", "target_site_readback")}
    ledger = M3 / "main.jsonl"
    check(sha256(ledger.read_bytes()).hexdigest() == summary["playlists"]["main"]["ledger_sha256"],
          "Additional observation ledger changed")
    bound = {r["id"]: r["additional_observation"]["details"]["additional_readback"]
             for r in rows(ledger) if "additional_observation" in r}
    detail = read_rows(NATIVE / "cases.jsonl", "id")
    pending = {i for i, r in records.items() if r["outcome"] == "unverified"}
    check(fixed.keys() == old.keys() == bound.keys() and len(fixed) == 222 and len(detail) == 684
          and len(fixed.keys() & detail.keys()) == 103 and len(pending) == 354 and pending <= detail.keys(),
          "Unexpected follow-up scope")
    successors = read_rows(NATIVE / "successor-observations.jsonl", "id")
    gui = {r["id"]: r for name in ("gui-observations", "graphics-gui-observations")
           for r in rows(NATIVE / (name + ".jsonl"))}
    selected.update(r["別条件・後継ID"] for cid, r in fixed.items()
                    if cid in selected and r["別条件・後継ID"] in records)
    selected.update(link["platforms"][host]["successor_id"] for cid, link in successors.items() if cid in selected)
    paired = {"OUTPUTLOG_COLLISION_20261114", "WAIT_FORCE_SKIPDISP_20261114"}
    if paired & selected:
        selected.update(paired)
    result = []
    for cid in sorted(fixed.keys() | detail.keys()):
        item, review = detail.get(cid), fixed.get(cid)
        entry = dict(id=cid, route=route(cid, item, review), terminal_keys=keys(records[cid]),
                     terminal_unverified=cid in pending)
        if review:
            entry["fixed_222"] = dict(review, original_status=old[cid]["status"], readback=bound[cid])
            if review["別条件・後継ID"] in records:
                entry["related_main_id"] = review["別条件・後継ID"]
        if item:
            for ref in item["evidence"]:
                check(evidence_hash(ref["path"]) == ref["sha256"], f"Evidence changed for {cid}")
            entry["review_684"] = {k: item[k] for k in (
                "result", "scope_ja", "scope_en", "evidence", "conditions", "supplemental_execution",
                "condition_key", "condition_status", "separate_axis") if k in item}
        if cid in gui:
            entry["gui_condition_key"] = gui[cid]["gui_condition_key"]
        if cid in successors:
            link = successors[cid]["platforms"][host]
            target = link["successor_id"]
            check(link["condition_keys"] and set(link["condition_keys"]) <= set(keys(records[target])), f"Wrong successor for {cid}")
            entry["successor"] = link
        if cid in selected:
            result.append(entry)
    return result
