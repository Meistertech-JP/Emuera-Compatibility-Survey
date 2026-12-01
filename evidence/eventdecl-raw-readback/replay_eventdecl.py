"""Recheck EVENTDECL cases using the original inputs in a survey ZIP."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

INDEX = "evidence/eventdecl-raw-readback/index.json"
RUNNER = "evidence/scoped-cli-current-103/replay.py"
PUBLIC = "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"
OBSERVED_DEV = {
    "806a53a8ef6fccc469e13b481e044e48c2ad1e79a003ced07a7fd42d92aa469b",
    "653e83f0048b3732fb5012925dbc9a22132523ce77542a9da4c96af83b7a65d0",
}


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare(args):
    require(sys.platform == "win32", "The byte comparison requires Windows.")
    survey = args.survey.resolve(strict=True)
    pyz = args.pyz.resolve(strict=True)
    version = digest(pyz.read_bytes())
    require(digest(survey.read_bytes()) == args.survey_sha256.lower(), "Wrong survey SHA-256")
    require(version == PUBLIC or version in OBSERVED_DEV, "Unknown engine SHA-256")
    if args.lock_dir:
        require(args.lock_dir.is_dir(), "Shared lock directory does not exist")
        require(not any((args.lock_dir / pin).exists() for pin in ("MEASURE_LOCK.json", "NATIVE_LOCK.json")),
                "Native or measurement job is using the machine")
    with ZipFile(survey) as archive, TemporaryDirectory() as directory:
        manifest = {row["path"]: (row["size"], row["sha256"])
                    for row in json.loads(archive.read("manifests/public-file-set.json"))["files"]}

        def read(path, identity=None):
            raw = archive.read(path)
            actual = digest(raw)
            require(manifest[path] == (len(raw), actual), f"Manifest mismatch: {path}")
            require(identity in (None, actual), f"Evidence mismatch: {path}")
            return raw

        helper = Path(directory) / "replay.py"
        helper.write_bytes(read(RUNNER))
        replay = runpy.run_path(str(helper))["replay"]
        cases = json.loads(read(INDEX))["cases"]
        selected = args.case or sorted(cases)
        require(set(selected) <= cases.keys(), "Unknown EVENTDECL case")
        require(len(set(selected)) == len(selected), "Duplicate requested case ID")
        output = {}
        copied = {}
        for case_id in selected:
            row = cases[case_id]
            assets = {ref["label"]: read(ref["path"], ref["sha256"]) for ref in row["files"]}
            fixture = {name: assets[name] for name in row["input_hashes"]}
            for name, raw in fixture.items():
                require(row["input_hashes"][name] == digest(raw), f"Original fixture mismatch: {case_id}")
            require(row["public_engine_sha256"] == PUBLIC, "Unexpected reference engine")
            exit_code, streams, _, began, ended = replay(
                case_id, fixture, ("--debug", "."), b"", pyz, False, directory, True)
            history = streams.get("history", b"")
            chosen = [line for line in history.decode("utf-16").splitlines()
                      if line == "BEFORE" or line.startswith("AFTER A=")]
            comparison = {"exit": exit_code == 0, "native_state_lines": chosen == row["selected_state"]}
            if version == PUBLIC:
                label = "PyEmuera 3.0.0"
            else:
                label = "PyEmuera replay 806a53a8"
                comparison["native_history_bytes"] = history == assets["Native 1 display history"]
                comparison["native_warning"] = row["replay_warning"] in streams["stdout"].decode("cp932").splitlines()
            if version in (PUBLIC, row["replay_engine_sha256"]):
                comparison.update({channel: streams[channel] == assets[f"{label} {channel}"]
                                   for channel in ("stdout", "stderr")})
                comparison["archived_history_bytes"] = history == assets[f"{label} exported history"]
            copied.update({f"{case_id}/{channel}.bin": raw for channel, raw in streams.items()})
            output[case_id] = {"exit": exit_code, "selected_state": chosen, "checks": comparison,
                               "input_hashes": row["input_hashes"],
                               "stream_sha256": {channel: digest(raw) for channel, raw in streams.items()},
                               "started_utc": began, "finished_utc": ended}
    return {"engine_sha256": version, "survey_sha256": args.survey_sha256.lower(),
            "python": sys.version, "args": ["--debug", "."], "cases": output}, copied


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("survey", "pyz", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--survey-sha256", required=True)
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--lock-dir", type=Path)
    args = parser.parse_args()
    report, assets = compare(args)
    with ZipFile(args.output, "x", ZIP_DEFLATED) as z:
        z.writestr("result.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        for name, raw in assets.items():
            z.writestr(name, raw)
    failed = [case for case, row in report["cases"].items() if not all(row["checks"].values())]
    print(json.dumps({"cases": len(report["cases"]), "failed": failed}))
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())