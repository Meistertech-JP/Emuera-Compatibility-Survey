"""Replay the CLI observations in the graphics comparison panels."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

PANEL_INDEX = "evidence/case-condition-comparisons/index.json"
GRAPHICS_INDEX = "evidence/graphics80-final-cli/index.json"
DEBUG_HELPER = "evidence/invocation-paired-23/replay.py"
DIRECT_HELPER = "evidence/scoped-cli-current-103/replay.py"
DIRECT_RECEIPTS_SHA256 = "fe07a3802cc7a713dd95dd76dd61c5164fc07569fc14760dac024b71d152209d"
GRAPHICS_RUNS = {"graphics34-5ab5-01", "graphics46-5ab5-01"}
SPRITE_RUN = "c4-sprite-0804-evidence"


def digest(blob):
    return sha256(blob).hexdigest()


def require(condition, description):
    if not condition:
        raise ValueError(description)


def checked_input(archive):
    manifest = json.loads(archive.read("manifests/public-file-set.json"))["files"]
    entries = {item["path"]: (item["size"], item["sha256"]) for item in manifest}

    def read(name, pin=None):
        raw = archive.read(name)
        identity = digest(raw)
        require(entries[name] == (len(raw), identity), f"Manifest mismatch for {name}")
        require(pin is None or pin == identity, f"Evidence hash mismatch for {name}")
        return raw

    return read


def observations(read, engine):
    panels = json.loads(read(PANEL_INDEX))["cases"]
    inputs = json.loads(read(GRAPHICS_INDEX))["cases"]
    for case_id, source in inputs.items():
        panel_path = f"evidence/case-condition-comparisons/cases/{case_id}.json"
        panel_asset = next((asset for asset in panels.get(case_id, {}).get("files", ())
                            if asset["path"] == panel_path), None)
        if panel_asset is None:
            continue
        panel = json.loads(read(panel_path, panel_asset["sha256"]))
        require(panel["case_id"] == case_id, f"Case identity mismatch for {case_id}")
        for node in panel["observations"]["observations"]:
            observation = node["value"]["observation"]
            if observation.get("run_id") in GRAPHICS_RUNS and observation["candidate_sha256"] == engine:
                refs = observation["inputs"]
                require(refs == source["input_members"]["original_native"], f"Different inputs for {case_id}")
                yield case_id, refs, observation["exit"], observation["stream_sha256"], "--debug"
            if node["source_pointer"] == f"/followup/{SPRITE_RUN}/{case_id}" and observation["pyz_sha256"] == engine:
                yield case_id, source["input_members"]["original_native"], observation["exit"], {
                    stream: observation[stream + "_sha256"] for stream in ("stdout", "stderr")}, "--debug"


def direct_observations(read, engine):
    raw = Path(__file__).with_name("direct-cli-receipts.json").read_bytes()
    require(digest(raw) == DIRECT_RECEIPTS_SHA256, "Direct CLI evidence index SHA-256 mismatch")
    for case_id, evidence in json.loads(raw).items():
        prior = evidence["runs"].get(engine)
        if prior:
            for asset in prior["outputs"].values():
                read(asset["path"], asset["sha256"])
            yield case_id, evidence["inputs"], prior["exit"], {
                name: asset["sha256"] for name, asset in prior["outputs"].items()}, "direct"

def replay(args):
    require(sys.platform == "win32", "These stored byte comparisons use Windows.")
    survey = args.survey.resolve(strict=True)
    pyz = args.pyz.resolve(strict=True)
    require(digest(survey.read_bytes()) == args.survey_sha256.lower(), "Survey SHA-256 mismatch")
    engine = digest(pyz.read_bytes())

    def check_coordination():
        if args.coordination:
            require(args.coordination.is_dir(), "Shared lock directory does not exist")
            require(not any((args.coordination / name).exists()
                            for name in ("NATIVE_LOCK.json", "MEASURE_LOCK.json")),
                    "A Native or measurement job holds the shared lock")

    check_coordination()
    with ZipFile(survey) as archive:
        read = checked_input(archive)
        rows = [*observations(read, engine), *direct_observations(read, engine)]
        supported = {case for case, _, _, _, _ in rows}
        require(rows, "The survey has no graphics CLI receipt for this engine SHA-256")
        require(len(supported) == len(rows), "Multiple observations for a case and engine")
        requested = set(args.case) if args.case else supported
        require(requested <= supported, f"No applicable receipt for {sorted(requested - supported)}")
        args.out.mkdir()
        results = {}
        with TemporaryDirectory(dir=args.out) as scratch:
            debug_helper = Path(scratch) / "debug_helper.py"
            debug_helper.write_bytes(read(DEBUG_HELPER))
            observe = runpy.run_path(str(debug_helper))["observe"]
            direct_helper = Path(scratch) / "direct_helper.py"
            direct_helper.write_bytes(read(DIRECT_HELPER))
            replay_direct = runpy.run_path(str(direct_helper))["replay"]
            for case_id, refs, prior_exit, prior_streams, invocation in rows:
                if case_id not in requested:
                    continue
                require(re.fullmatch(r"[A-Za-z0-9_-]+", case_id), "Invalid case ID")
                check_coordination()
                fixture = {name: read(ref["path"], ref["sha256"]) for name, ref in refs.items()}
                if invocation == "--debug":
                    actual = observe(pyz, ["-I", "-B"], fixture, scratch)
                    status = actual.returncode
                    outputs = {"stdout": actual.stdout, "stderr": actual.stderr}
                else:
                    status, outputs, *_ = replay_direct(case_id, fixture, (".",), b"", pyz, False, scratch, False)
                result_folder = args.out / case_id
                result_folder.mkdir()
                observed_hashes = {}
                for stream in ("stdout", "stderr"):
                    raw = outputs[stream]
                    (result_folder / f"{stream}.bin").write_bytes(raw)
                    observed_hashes[stream] = digest(raw)
                results[case_id] = {"expected_exit": prior_exit, "exit": status,
                                    "expected_stream_sha256": prior_streams,
                                    "stream_sha256": observed_hashes,
                                    "exact": prior_exit == status and prior_streams == observed_hashes}
    return {"survey_sha256": args.survey_sha256.lower(), "pyz_sha256": engine,
            "python": sys.version, "cases": results, "exact": sum(row["exact"] for row in results.values())}


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("survey", "pyz", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--survey-sha256", required=True)
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--coordination", type=Path, help="Existing lock directory on a shared test machine.")
    args = parser.parse_args()
    result = replay(args)
    (args.out / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    total = len(result["cases"])
    print(f"Exact CLI observations: {result['exact']}/{total}")
    return int(result["exact"] != total)


if __name__ == "__main__":
    raise SystemExit(main())