"""P6 extra observations from the existing Survey Tk routes (never replaces terminal verdicts).

From Survey root, supply --followups ../plan02/followups.jsonl --engine ../PyEmuera.pyz
--output ../tk/run01. Use a fresh directory. Linux needs an isolated Xvfb DISPLAY.
The held-key probes also need Xvfb with -displayfd and libXtst.so.6 on Linux.
Windows stops before key injection. Exit 1 indicates a difference or unobserved case.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import runpy
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "evidence/native-v24/main-review06"
WORKER = Path(__file__).with_name("observe_350_tk_worker.py").resolve()
sys.path.insert(0, str(ROOT / "harness/playlists"))
from native_replay import NATIVE_SHA256, encode, plan, read_rows, stage
from main import check
from observe_350_tk_compare import compare

PRIVATE_RUN = runpy.run_path(str(ROOT / 'harness/native.py'))['run']

ROUTES = {"tk_display_input": 107, "tk_pointer": 4, "tk_debug": 3}
TK_PIN = "fc2d4e832dcc144567f95f34de6f7c82db3b4d686cb6d3e17e5ea9054b61d3c8"


def digest(raw):
    return sha256(raw).hexdigest()


def verified(raw, expected):
    check(digest(raw) == expected, "Survey input or observation hash mismatch")
    return raw


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open("xb") as stream:
        stream.write(encode(data) + b"\n")


def pins(files):
    return {name: digest(raw) for name, raw in files.items()}


def selected(path):
    raw = path.read_bytes().splitlines()
    lines = [line for line in raw if json.loads(line)["route"] in ROUTES]
    verified(b"\n".join(lines) + b"\n", TK_PIN)
    rows = list(map(json.loads, lines))
    check(Counter(r["route"] for r in rows) == ROUTES and len({r["id"] for r in rows}) == len(rows),
          "Unexpected Tk roster")
    seen = set()
    for row in rows:
        for entry in row.get("review_684", {}).get("evidence", []):
            pair = entry["path"], entry["sha256"]
            if pair not in seen:
                verified((ROOT / pair[0]).read_bytes(), pair[1])
                seen.add(pair)
    return rows


def prepare(rows):
    cases, recipes = plan("main")
    gui = {**read_rows(NATIVE / "gui-observations.jsonl", "id"),
           **read_rows(NATIVE / "graphics-gui-observations.jsonl", "id")}
    reviews = read_rows(NATIVE / "cases.jsonl", "id")
    debug = next(r["review_684"] for r in rows if r["id"] == "DEBUGOUTPUT218_DEBUGCLEAR")
    for r in rows:
        cid = r["id"]
        check(list(cases[cid]) == r["terminal_keys"], f"Wrong main condition for {cid}")
        for key in cases[cid]:
            recipe = recipes[key]
            files = dict(recipe["files"])
            spec = dict(mode="passive", inputs=[])
            evidence = r.get("review_684", debug)["evidence"][0]["path"]
            name = Path(evidence).name
            member = key + "/native-outputlog.bin"
            if cid in gui:
                item = gui[cid]
                by_hash = {digest(data): data for data in files.values()}
                files = {k: by_hash[v["sha256"]] for k, v in item["fixture"].items()}
                native = item["native"]
                source = native["path"]
                expected = verified((ROOT / source).read_bytes(), native["sha256"])
                spec["gui_condition_key"] = item["gui_condition_key"]
                if cid.startswith("DISPLAYLINES"):
                    spec["mode"] = "display"
                elif cid.startswith(("GRAPHICS", "UIQUERY236")):
                    spec["mode"] = "graphics"
            elif cid.startswith("MES_R05"):
                spec["mode"] = "skip"
                source = evidence
                expected = (ROOT / source).read_bytes()
            elif cid.startswith("ACTIVE_ONEINPUTS"):
                spec["mode"] = "cold"
                old = r["fixed_222"]
                source = old["本家直接参照"]
                expected = verified((ROOT / source).read_bytes(), old["本家直接参照SHA256"])
            else:
                with ZipFile(ROOT / evidence) as archive:
                    members = archive.namelist()
                    info = json.loads(archive.read("observations.json")) if "observations.json" in members else {}
                    check(info.get("native_sha256", NATIVE_SHA256) == NATIVE_SHA256, "Wrong Native engine")
                    if name.startswith("classic243-"):
                        member = "original/native-outputlog-01.utf16"
                    elif name.startswith("active-warm-"):
                        mode = "held" if cid.startswith("KEY_") else "active" if cid.startswith("ACTIVE_REAL") else "released"
                        spec["mode"] = mode
                        case, = [item for item in info["plan"]["cases"] if cid in item["case_ids"]]
                        check(case["id"] == key and pins(files) == case["files"], cid)
                    elif name.startswith("uiquery237-"):
                        member = key + "/native-01/native-outputlog.bin"
                    elif name.startswith("debugclear-"):
                        spec["mode"] = "debug"
                        spec["console"] = archive.read("native-debug.log").decode("ascii").splitlines()
                    elif name.startswith("line-input-"):
                        saved = json.loads(archive.read("summary.json"))
                        case, = [item for item in saved["conditions"] if item["original_key_sha256"] == key]
                        inputs = case["inputs"]
                        kind = "string" if cid.startswith("INPUTS_") else "integer"
                        spec.update(mode="line", inputs=inputs, kinds=[kind]*len(inputs), retry=True)
                    elif name.startswith("native-timed-"):
                        case, = [item for item in info["plan"]["cases"] if item["id"] == cid]
                        check(case["key"] == key and pins(files) == case["files"], cid)
                        member = cid + "/native-outputlog.bin"
                        spec.update(mode="timed", inputs=case["input"], timed_kind=case["kind"],
                                    kinds=[case["kind"]]*len(case["input"]), retry=True)
                    elif name.startswith("tinput-recovered-"):
                        check(info["original_condition_key"] == key, cid)
                        files = {k: archive.read("fixture/" + k) for k in ("ERB/TINPUTINVALIDRETRY01.ERB", "emuera.config")}
                        member = "native/01/outputlog.bin"
                        inputs = json.loads(archive.read("fixture/typed-inputs.json"))
                        check(info["input"] == inputs and all(recipe["files"][f] == b for f, b in files.items()), cid)
                        spec.update(mode="timed", inputs=inputs, kinds=["timed_integer"]*len(inputs),
                                    retry=True, recovered_key=info["recovered_condition_key"])
                    elif name.startswith("key-and-timed-"):
                        with ZipFile(BytesIO(archive.read("fixtures.zip"))) as z:
                            case = json.loads(z.read("manifest.json"))[cid]
                        check(case["condition_key"] == key and pins(files) == case["files"], cid)
                        spec.update(mode="waitany", inputs=case["native_inputs"], kinds=["key_wait", "key_wait", "integer"])
                    elif name.startswith("alternate-"):
                        if cid.startswith("ONEINPUT_"):
                            case = json.loads(archive.read("oneinput/windows/result.json"))["cases"][cid]
                            directory = ROOT / "evidence/review05-oneinput-gui" / cid
                            inputs = read(directory / "input.json")["input"]
                            check(inputs == case["input"], cid)
                            files = {k: verified((directory / "fixture" / k).read_bytes(), pin)
                                     for k, pin in case["fixture_sha256"].items()}
                            spec.update(mode="one", inputs=inputs, kinds=[s["kind"] for s in case["submitted"]],
                                        retry=case["submitted"][0]["wait_preserved"])
                            native = case["native_archive"]
                            source = native["path"]
                            expected = verified((ROOT / source).read_bytes(), native["sha256"])
                        elif r["route"] == "tk_pointer":
                            index = read(NATIVE / "pointer-replay/index.json")
                            pointer = index["cases"][cid]
                            check(index["native_sha256"] == NATIVE_SHA256 and pointer["condition_key"] == key, cid)
                            spec.update(mode="pointer", axis=pointer["axis"], form=pointer["form"])
                            source = pointer["native_log"]
                            expected = verified((ROOT / source).read_bytes(), pointer["native_log_sha256"])
                        else:
                            if cid.startswith(("FONTCLIENT", "HTMLBUFFER")):
                                spec["mode"] = "font" if cid.startswith("FONT") else "html"
                            ref = reviews[cid]["observed_differences"][0]["platforms"]["linux"][0]["source"]
                            check(ref["member"] == "native/" + key + ".bin", cid)
                            with ZipFile(ROOT / ref["path"]) as z:
                                expected = verified(z.read(ref["member"]), ref["sha256"])
                            source = ref["path"] + "#" + ref["member"]
                    if name != "alternate-captures.zip":
                        expected = archive.read(member)
                        source = evidence + "#" + member
                        for path in members:
                            for prefix in (key + "/fixture/", "fixture/"):
                                if path.startswith(prefix) and path != "fixture/typed-inputs.json":
                                    check(archive.read(path) == files[path[len(prefix):]], cid)
            check(expected and expected.decode("utf16").strip(), cid)
            spec.update(key=key, files=pins(files), empty_dirs=recipe["empty_dirs"])
            yield r, spec, dict(recipe, files=files), source, expected


def launch(folder, engine, timeout):
    argv = ["-I", "-B", "-X", "utf8", str(WORKER), str(engine)]
    if sys.platform == "win32":

        def identify(_desk, name, *_):
            (folder / "desktop.sha256").write_text(digest(name.encode()), encoding="ascii")
            return {"input_sent": False}

        receipt = PRIVATE_RUN(Path(sys.executable), folder, timeout, observe=identify, argv=argv)
        receipt.pop("pid")
        write(folder / "isolation.json", receipt)
        if receipt["outcome"] != "natural_rc0" or not receipt["desktop_closed"]:
            return {"unobserved": receipt["outcome"]}
    else:
        try:
            child = subprocess.run([sys.executable, *argv], cwd=folder, stdin=subprocess.DEVNULL,
                                   capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"unobserved": "worker_timeout"}
        if child.returncode:
            return {"unobserved": "worker_exit"}
    return read(folder / "facts.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--followups", required=True, type=Path)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--case", action="append")
    args = parser.parse_args()
    plan_pin = digest(args.followups.read_bytes())
    rows = selected(args.followups)
    if args.case:
        check(set(args.case) <= {r["id"] for r in rows}, "Not a Tk case")
    check(sys.platform == "win32" or (sys.platform == "linux" and os.getenv("DISPLAY")), "Use Windows or Xvfb")
    engine = args.engine.resolve()
    pin = digest(engine.read_bytes())
    with ZipFile(engine) as archive:
        check(engine.suffix.lower() == ".pyz" and b'__version__ = "3.5.0"' in
              archive.read("pyemuera/__init__.py").splitlines(), "Expected PyEmuera 3.5.0 pyz")
    out = args.output.resolve()
    check(not out.is_relative_to(ROOT), "Use a fresh output directory outside Survey")
    groups = defaultdict(list)
    for row, spec, recipe, source, expected in prepare(rows):
        if not args.case or row["id"] in args.case:
            spec["engine_sha256"] = pin
            groups[digest(encode(spec))].append((row, spec, recipe, source, expected))
    out.mkdir(parents=True)
    results = defaultdict(list)

    def execute(group):
        condition, items = group
        row, spec, recipe, _, _ = items[0]
        folder = out / condition[:16]
        folder.mkdir()
        stage(folder / "game", recipe)
        write(folder / "spec.json", dict(spec, ids=[r["id"] for r, *_ in items]))
        facts = launch(folder, engine, 60 if spec["mode"] == "timed" else 28)
        return items, folder, facts

    # Each Windows worker has its own desktop. Keep focus-sensitive Xvfb runs serial.
    with ThreadPoolExecutor(max_workers=3 if sys.platform == "win32" else 1) as pool:
        for i, (items, folder, facts) in enumerate(pool.map(execute, groups.items()), 1):
            row, spec, *_ = items[0]
            log = folder / "game/.pyemuera/logs/emuera.log"
            actual = verified(log.read_bytes(), facts["log_sha256"]) if "log_sha256" in facts else b""
            for r, _, _, ref, raw in items:
                cid = r["id"]
                result = compare(cid, spec, facts, raw, actual)
                results[cid].append(dict(run=folder.name, condition_key=spec["key"], native=ref,
                                         native_log_sha256=digest(raw), log_sha256=facts.get("log_sha256"), **result))
            print(i, len(groups), row["id"], facts.get("unobserved", ""), flush=True)
    check(digest(engine.read_bytes()) == pin and digest(args.followups.read_bytes()) == plan_pin,
          "Inputs changed during replay")
    cases = []
    for r in rows:
        if r["id"] not in results:
            continue
        checks = results[r["id"]]
        check([c["condition_key"] for c in checks] == r["terminal_keys"], "Missing condition")
        status = {c["outcome"] for c in checks}
        outcome = next(s for s in ("different_scoped", "unobserved", "environment_difference", "matched_scoped") if s in status)
        cases.append(dict(id=r["id"], route=r["route"], outcome=outcome, checks=checks))
    with (out / "cases.jsonl").open("xb") as stream:
        for case in cases:
            stream.write(encode(case) + b"\n")
    tools = [Path(__file__), WORKER, WORKER.with_name("observe_350_tk_compare.py"),
             ROOT / "harness/native.py", ROOT / "harness/playlists/native_replay.py",
             ROOT / "harness/playlists/main.py", NATIVE / "pointer-replay/replay.py",
             ROOT / "evidence/version-comparison-3.2.0/supplement/harness/private_desktop.py",
             ROOT / "evidence/review05-graphics-original-tk/probe_graphics_original_tk.py",
             ROOT / "evidence/review05-passive-input-viewport-tk/probe.py"]
    summary = dict(engine_sha256=pin, native_sha256=NATIVE_SHA256, followups_sha256=plan_pin,
                   observers={t.name: digest(t.read_bytes()) for t in tools}, os=sys.platform,
                   python=platform.python_version(), implementation=platform.python_implementation(),
                   full_selection=not args.case, runs=len(groups), ids=len(cases),
                   cases=len(cases), conditions=sum(len(r["checks"]) for r in cases),
                   alerts=[r["id"] for r in cases if r["outcome"] in ("different_scoped", "unobserved")],
                   scope=["Saved Native Tk follow-ups only. No change to terminal verdicts.",
                          "Windows uses unswitched private desktops and client callbacks, no OS input.",
                          "Shift+A requires a private Xvfb and XTest. Physical input is outside this run."],
                   outcomes=Counter(r["outcome"] for r in cases),
                   routes={k: Counter(r["outcome"] for r in cases if r["route"] == k) for k in ROUTES},
                   cases_sha256=digest((out / "cases.jsonl").read_bytes()))
    write(out / "summary.json", summary)
    print(json.dumps(summary, indent=2))
    return int(bool(set(summary["outcomes"]) - {"matched_scoped", "environment_difference"}))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, ValueError, OSError, AssertionError) as exc:
        print(f"Tk replay incomplete ({type(exc).__name__}): {exc}", file=sys.stderr)
        raise SystemExit(2)
