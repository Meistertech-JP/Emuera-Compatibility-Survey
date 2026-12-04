"""Verify stored inputs, observations and version comparisons without launching an engine."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import struct
import zipfile
import zlib

HERE = Path(__file__).resolve().parent

def read(name):
    return json.loads((HERE / name).read_bytes())

def rows(name):
    return [json.loads(line) for line in (HERE / name).read_bytes().splitlines()]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def check(value, description):
    if not value:
        raise ValueError(description)

def png_rgb(data):
    check(data.startswith(b"\x89PNG\r\n\x1a\n"), "PNG signature")
    offset, parts = 8, []
    while offset < len(data):
        size = int.from_bytes(data[offset:offset + 4], "big")
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:offset + 8 + size]
        if kind == b"IHDR":
            width, height, depth, rgb, comp, filt, lace = struct.unpack(">IIBBBBB", payload)
            check((depth, rgb, comp, filt, lace) == (8, 2, 0, 0, 0), "RGB format")
        elif kind == b"IDAT":
            parts.append(payload)
        offset += 12 + size
    raw = zlib.decompress(b"".join(parts))
    stride = 1 + width * 3
    check(len(raw) == height * stride and not any(raw[::stride]), "PNG scanline encoding")
    return width, height, b"".join(raw[i+1:i+stride] for i in range(0, len(raw), stride))

def main():
    ledger = read("../../../results/survey.json")
    modes = rows("supplemental-modes.jsonl")
    items = read("items.json")
    gui = rows("gui-cases.jsonl")
    summary = read("summary.json")
    ids = {r["mode"] for r in modes}
    check(len(ids) == len(modes) == 83, "83 unique modes")
    check(ids == {m["case_id"] for m in ledger["supplemental_modes"]}, "mode register")
    check(len(items) == 16 and {r["id"] for r in items} == {r["id"] for r in ledger["supplemental_items"]}, "16 items")
    for item in items:
        expected = {r["mode"] for r in modes if item["id"] in r["item_ids"]}
        check(expected == set(item["mode_ids"]) and len(expected) == item["observed_both"], item["id"])
    inputs = [f for mode in modes for f in mode["frozen_inputs"].values()]
    unique = {f["sha256"] for f in inputs}
    check((len(inputs), len(unique)) == (278, 94), "input counts")
    captures = 0
    with zipfile.ZipFile(HERE / "fixtures.zip") as fixtures, zipfile.ZipFile(HERE / "observations.zip") as archive:
        check(fixtures.testzip() is None and archive.testzip() is None, "zip CRC")
        check(set(fixtures.namelist()) == unique, "fixture members")
        for f in inputs:
            raw = fixtures.read(f["sha256"])
            check(len(raw) == f["size"] and digest(raw) == f["sha256"], f["member"])
        assets = {name: archive.read(name) for name in archive.namelist()}
        for name, raw in assets.items():
            check(name == "assets/" + digest(raw) + Path(name).suffix, name)
        def check_run(run):
            for channel in ("stdout", "stderr", "analysis_log"):
                r = run.get(channel)
                if r is None:
                    continue
                b = assets[r["member"]]
                check((digest(b), len(b)) == (r["published_sha256"], r["published_bytes"]), channel)
                if not r["root_substitution"]:
                    check((digest(b), len(b)) == (r["sha256"], r["bytes"]), channel)
            if "outputlog" in run:
                log = run["outputlog"]
                for r in [log["latest"], *log["snapshots_in_filename_order"]]:
                    if r:
                        b = assets[r["member"]]
                        check((digest(b), len(b)) == (r["sha256"], r["bytes"]), "OUTPUTLOG")
        groups = {}
        for ver in ("310", "320"):
            groups["supplement-"+ver] = [r["runs"][ver] for r in modes]
        for mode in modes:
            a, b = mode["runs"]["310"], mode["runs"]["320"]
            check(mode["status"] == "both_cli_observed", mode["mode"])
            check(a["exit"] == b["exit"] and not (a["timeout"] or b["timeout"]), mode["mode"])
            for channel in ("stdout","stderr","analysis_log"):
                x, y = (a.get(channel) or {}), (b.get(channel) or {})
                check(x.get("member") == y.get("member"), mode["mode"] + " " + channel)
            check(a["outputlog"] == b["outputlog"], mode["mode"] + " OUTPUTLOG")
        check(len(gui) == 9 and {r["case_id"] for r in gui} == {r["case_id"] for r in read("../../graphics-gui-observations-20261117/cases.json")["cases"]}, "GUI case IDs")
        for ver in ("310", "320"):
            groups["gui-cli-control-"+ver] = [r["cli_controls"][ver] for r in gui]
        groups["gui-protocol-check-310"] = [r["gui_310_launch"] for r in gui]
        for runs in groups.values():
            for run in runs:
                check_run(run)
        groups["gui-320"] = [a for r in gui for a in r["gui_320_attempts"]]
        check(len(groups["gui-320"]) == 15, "GUI trials")
        for trial in groups["gui-320"]:
            check(trial["status"] == "observed" and not trial["errors"] and trial["exit"] == 0, trial["case"])
            for phase in trial["phases"]:
                if "png_member" in phase:
                    width, height, b = png_rgb(assets[phase["png_member"]])
                    check([width, height] == phase["canvas"] and digest(b) == phase["rgb_sha256"], trial["case"])
                    captures += 1
        for key, runs in groups.items():
            entry = summary["measured_groups"][key]
            check(len(runs) == entry["processes"], key)
            check(round(sum(r["seconds"] for r in runs), 4) == entry["sum_seconds"], key)
            check(Counter(str(r["exit"]) for r in runs) == entry["exit_counts"], key)
    print(f"Verified 16 items, 83 paired modes, 278 input references, 9 GUI fixtures, 15 Tk trials and {captures} captured images.")

if __name__ == "__main__":
    main()

