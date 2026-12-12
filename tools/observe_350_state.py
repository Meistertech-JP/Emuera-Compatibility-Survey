"""Replay 51 P6 follow-ups without a desktop, Native process or terminal verdict changes.

From the Survey root, with a new output directory on the local filesystem:
python3 -B -X utf8 tools/observe_350_state.py --engine ../P6/PyEmuera.pyz \
    --followups ../Survey/plan02/followups.jsonl --output ../Survey/state/linux-cpython

Exit 0 means the scoped observations matched. See the separate limitations in
summary.json and condition records. Missing evidence or differences return 1.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import sys

from observe_350_state_common import NATIVE_SHA256, ROOT, Replay, check, digest
from observe_350_state_probes import compact_case, convert, graphics, rng, stopped_case, text_bytes
from observe_350_state_save import save
from replay_350_evidence import evidence_hash, identity, plan, read_rows, write_rows

COUNTS = dict(save_slot=19, graphics_state=14, stop_state_rng=13, text_file_bytes=4, fixed_companion=1)
# Only the 51 selected Survey plan02 records, independent of the other routes and JSON formatting.
SELECTION = "63902f534dfb91d06344370c7fbd0527206e18c8bf4110e0ba414eaf0f0521c3"


def observe(replay, item, cases):
    cid, route = item["id"], item["route"]
    keys = list(dict.fromkeys(item["terminal_keys"]))
    if route == "save_slot":
        return save(replay, item, keys)
    if route == "fixed_companion":
        return convert(replay, item, cases)
    if route == "graphics_state":
        return [graphics(replay, item, k) for k in keys]
    if route == "text_file_bytes":
        return [text_bytes(replay, cid, k) for k in keys]
    probe = rng if cid.startswith("RAND_") else compact_case if cid.startswith("ABS_") else stopped_case
    return [probe(replay, cid, k) for k in keys]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--followups", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    check(sys.platform in ("win32", "linux") and args.engine.suffix.lower() == ".pyz", "Expected Windows/Linux pyz")
    check(not out.is_relative_to(ROOT), "Use a new working directory outside the Survey tree")
    records = read_rows(args.followups, "id")
    selected = [item for cid, item in sorted(records.items()) if item["route"] in COUNTS]
    check(Counter(i["route"] for i in selected) == COUNTS and identity(selected) == SELECTION,
          "Expected the frozen 51 state follow-ups from plan02")
    cases, recipes = plan("main")
    for item in selected:
        check(item["terminal_keys"] == list(cases[item["id"]]), "Main input changed")
        for ref in item.get("review_684", {}).get("evidence", []):
            check(evidence_hash(ref["path"]) == ref["sha256"], "Survey evidence changed")
    replay = Replay(args.engine.resolve(), out, recipes)
    out.mkdir(parents=True)
    rows = []
    for item in selected:
        cid = item["id"]
        row = dict(id=cid, route=item["route"], terminal_keys=item["terminal_keys"],
                   prior_terminal_unverified=item["terminal_unverified"])
        try:
            observations = observe(replay, item, cases)
            check({r["condition_key"] for r in observations if "related_main_id" not in r}
                  == set(item["terminal_keys"]), "Incomplete condition coverage")
            outcomes = {r["outcome"] for r in observations}
            row["outcome"] = next(s for s in ("different_scoped", "unobserved", "matched_scoped") if s in outcomes)
            row["conditions"] = observations
        except Exception as error:
            # Keep local paths, environment details and raw exception messages out of the ledger.
            trace = error.__traceback__
            while trace.tb_next and Path(trace.tb_next.tb_frame.f_code.co_filename).name.startswith("observe_350_state"):
                trace = trace.tb_next
            row.update(outcome="unobserved", error=type(error).__name__,
                       function=trace.tb_frame.f_code.co_name, line=trace.tb_lineno)
            print(cid, row["error"], row["function"], row["line"], flush=True)
        rows.append(row)
    check(digest(replay.engine.read_bytes()) == replay.pin, "Engine changed during replay")
    write_rows(out / "cases.jsonl", rows)
    alerts = [r["id"] for r in rows if r["outcome"] != "matched_scoped"]
    counts = {route: Counter(r["outcome"] for r in rows if r["route"] == route) for route in COUNTS}
    conditions = [c for r in rows for c in r.get("conditions", [])]
    summary = dict(engine_sha256=replay.pin, native_sha256=NATIVE_SHA256,
                   platform=sys.platform, runtime=platform.python_implementation(), python=platform.python_version(),
                   architecture=platform.machine(), selection_sha256=SELECTION,
                   followups_sha256=digest(args.followups.read_bytes()), cases_sha256=digest((out / "cases.jsonl").read_bytes()),
                   observers={p.name: digest(p.read_bytes()) for p in sorted(Path(__file__).parent.glob("observe_350_state*.py"))},
                   cases=len(rows), routes=counts, alerts=alerts,
                   prior_terminal_unverified=sum(r["prior_terminal_unverified"] for r in rows),
                   observed_main_keys=len({c["condition_key"] for c in conditions
                                           if "related_main_id" not in c and c["outcome"] != "unobserved"}),
                   companion_ids=[c["related_main_id"] for c in conditions if "related_main_id" in c],
                   inherited_native_dat=[c["condition_key"] for c in conditions
                                         if c.get("native_readback") == "inherited_identical_dat"],
                   unique_main_keys=len({k for r in rows for k in r["terminal_keys"]}),
                   scope=["Saved Native observations only. No new Native, GUI, pixel or timing run.",
                          "Terminal outcomes unchanged. CONVERT has a separate revised fixture.",
                          "Slot encodings, JSON-only behavior and host exits are not Native expectations.",
                          "See persistence setup and collision diagnostics, binary differences and DAT inheritance in cases.jsonl."])
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    print(json.dumps(dict(routes=counts, alerts=alerts)))
    return int(bool(alerts))


if __name__ == "__main__":
    sys.exit(main())
