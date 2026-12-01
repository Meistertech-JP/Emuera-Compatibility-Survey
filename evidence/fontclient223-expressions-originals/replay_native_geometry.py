"""Read FONTCLIENT223 history and Native drawing geometry on an isolated desktop."""

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GEOMETRY_HELPER = HERE.parent / "skip-call-classic-original-historical/replay_classic243.py"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("lock_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists")

    sys.path.insert(0, str(ROOT / "harness"))
    import harness
    import native

    observe_windows = runpy.run_path(str(GEOMETRY_HELPER))["windows_after_done"]
    vendor = ROOT / "vendor/emuera/Emuera1824-v24-with-notices.zip"
    with ZipFile(vendor) as outer, ZipFile(BytesIO(outer.read("Emuera1824+v24.zip"))) as inner:
        exe_data = inner.read("Emuera1824+v24/Emuera1824+v24.exe")
    assert sha256(exe_data).hexdigest() == harness.NATIVE_SHA
    cases = json.loads((HERE / "index.json").read_bytes())["cases"]
    results = {}
    logs = {}
    with TemporaryDirectory(dir=args.output.resolve().parent) as scratch, harness.shared_lock(args.lock_dir) as lock:
        assert not harness.wait_for_native_absence(), "another Native engine is active"
        for case_id, case in cases.items():
            variant = case_id.split("_", 1)[1]
            game = Path(scratch) / variant
            (game / "CSV").mkdir(parents=True)
            exe = game / "Emuera1824+v24.exe"
            exe.write_bytes(exe_data)
            inputs = {}
            for ref in case["inputs"]:
                name = Path(ref["file"]).relative_to(variant)
                raw = (HERE / ref["file"]).read_bytes()
                assert sha256(raw).hexdigest() == ref["sha256"]
                path = game / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(raw)
                inputs[name.as_posix()] = ref["sha256"]

            log = game / "emuera.log"
            start = datetime.now(timezone.utc).isoformat()
            harness.check_lock(args.lock_dir, lock)
            run = native.run(exe, game, timeout=1, observe=observe_windows(log, f"DONE_{variant}"))
            harness.check_lock(args.lock_dir, lock)
            assert not harness.wait_for_native_absence()
            run.pop("pid", None)
            raw = log.read_bytes()
            digest = sha256(raw).hexdigest()
            assert all(ref["sha256"] == digest for ref in case["outputs"]["Emuera"]), case_id
            dimensions = {
                key: int(value) for key, value in
                (line.split("=") for line in raw.decode("utf-16").splitlines()
                 if line.startswith(("width=", "height=", "width_repeat=", "height_repeat=")))
            }
            assert dimensions["height"] == dimensions["height_repeat"] == 461
            if variant == "client-expression":
                assert dimensions["width"] == dimensions["width_repeat"] == 760
            (form, child), = [
                (form, child) for form in run["observation"]["forms"] for child in form["children"]
                if child["class"].startswith("WindowsForms10.Window.8.")
                and child["origin_in_form"][0] == 0 and child["origin_in_form"][1] > 0
            ]
            assert child["size"][1] == dimensions["height"]
            if variant == "client-expression":
                assert child["size"][0] == dimensions["width"]
            assert run["desktop_closed"] and run["observation"]["done"]
            assert not run["input_sent"] and not run["observation"]["input_sent"]
            assert all(sha256((game / name).read_bytes()).hexdigest() == pin for name, pin in inputs.items())
            log_name = variant + ".log"
            results[case_id] = {
                "historical_verdict": case["historical_verdict"], "observed_utc": start, "inputs": inputs,
                "native_sha256": harness.NATIVE_SHA, "erb_dimensions": dimensions,
                "matching_drawing_child": child, "form_size": form["size"], "replay": run,
                "log": log_name, "log_sha256": digest, "identical_to_archived_native_logs": True,
            }
            logs[log_name] = raw
            print(case_id, dimensions, child["size"])
    with ZipFile(args.output, "x", ZIP_DEFLATED) as archive:
        archive.writestr("result.json", json.dumps({"cases": results}, indent=2) + "\n")
        for name, raw in logs.items():
            archive.writestr(name, raw)


if __name__ == "__main__":
    main()
