"""Repeat the linked Windows CLI observations from a sealed survey ZIP."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZipFile

GROUPS = {
    "csvnum": ("evidence/csv-numeric-45-20261117/", "evidence/csvnum-original-results/index.json"),
    "printdata": ("evidence/printdata-61-20261117/", "evidence/printdata-original-wait-inputs/index.json"),
}
DRIVER_ENV_OVERRIDES = {"PYTHONUTF8", "PYTHONPATH", "PYTHONIOENCODING", "PYTHONHOME"}


def pin(raw):
    return sha256(raw).hexdigest()


def checked_member(archive, manifest, name, expected):
    contents = archive.read(name)
    if pin(contents) != expected or manifest[name]["sha256"] != expected or len(contents) != manifest[name]["size"]:
        raise ValueError(f"Member identity differs: {name}")
    return contents


def fixture_path(name):
    logical = PurePosixPath(name)
    if logical.is_absolute() or ".." in logical.parts or ":" in name or "\\" in name:
        raise ValueError(f"Unsafe fixture path: {name}")
    return logical


def replay(archive, destination, engines, selected):
    env = {key: value for key, value in os.environ.items() if key not in DRIVER_ENV_OVERRIDES}
    manifest = {r["path"]: r for r in json.loads(archive.read("manifests/public-file-set.json"))["files"]}
    candidates = {}
    for label, (prefix, name) in GROUPS.items():
        collection = json.loads(checked_member(archive, manifest, name, manifest[name]["sha256"]))
        index_name = prefix + "index.json"
        archive_index = json.loads(checked_member(archive, manifest, index_name, manifest[index_name]["sha256"]))
        batches = {row["batch_id"]: row for row in archive_index["batches"]}
        pins = collection.get("engine_pins")
        if pins is None:
            csvnum_name = GROUPS["csvnum"][1]
            csvnum = checked_member(archive, manifest, csvnum_name, manifest[csvnum_name]["sha256"])
            pins = json.loads(csvnum)["engine_pins"]
        if any(pin(path.read_bytes()) != pins[role] for role, path in engines.items()):
            raise ValueError("Engine SHA-256 differs from the survey pins")
        for case, result in collection["cases"].items():
            batch = batches[result["batch"]]
            if batch["case_ids"] != [case]:
                raise ValueError(f"Case fixture binding differs: {case}")
            candidates[case] = (label, prefix, batch, result)
    if not set(selected) <= candidates.keys():
        raise ValueError("Unknown case IDs: " + ", ".join(set(selected) - candidates.keys()))

    destination.mkdir()
    receipts = {}
    for case in sorted(selected or candidates):
        label, prefix, batch, result = candidates[case]
        source, = (mode for mode in batch["modes"] if mode["mode"] == "public-01")
        inputs = {entry["relative_name"]: checked_member(archive, manifest, prefix + entry["path"], entry["sha256"])
                  for entry in source["inputs"]}
        stdin = bytes.fromhex(result.get("stdin_hex", ""))
        case_runs = {}
        for role, engine in engines.items():
            cwd = destination / fixture_path(case) / role
            (cwd / "CSV").mkdir(parents=True)
            for name, raw in inputs.items():
                path = cwd / fixture_path(name)
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(raw)
            proc = subprocess.run([sys.executable, "-B", "-I", str(engine), "."], cwd=cwd, env=env,
                                  input=stdin, capture_output=True, timeout=20, check=False)
            expected = result["runs"][role]
            expected_pins = expected.get("stream_sha256") or {x: expected[x + "_sha256"] for x in ("stdout","stderr")}
            streams = {"stdout": proc.stdout, "stderr": proc.stderr}
            for name, raw in streams.items():
                (cwd / (name + ".bin")).write_bytes(raw)
            expected_exit = expected.get("exit_code", expected.get("exit"))
            hashes = {name: pin(raw) for name, raw in streams.items()}
            untouched = all((cwd / fixture_path(name)).read_bytes() == raw for name,raw in inputs.items())
            case_runs[role] = {"exit": proc.returncode, "sha256": hashes,
                              "matches": hashes == expected_pins and proc.returncode == expected_exit and untouched}
        receipts[case] = {"family":label, "stdin_hex":stdin.hex(), "runs":case_runs}
    return receipts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path)
    parser.add_argument("public", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--case", action="append", default=[])
    settings = parser.parse_args()
    if sys.platform != "win32":
        parser.error("Exact raw comparison targets the archived Windows CLI encoding and line endings.")
    engines = {"public":settings.public.resolve(strict=True), "candidate":settings.candidate.resolve(strict=True)}
    with ZipFile(settings.survey) as archive:
        rows = replay(archive, settings.output.resolve(), engines, settings.case)
    report = {"cases": rows, "all_matches": all(run["matches"] for row in rows.values() for run in row["runs"].values())}
    (settings.output / "readback.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(json.dumps({"cases":len(rows),"all_matches":report["all_matches"]}))
    return 0 if report["all_matches"] else 1


if __name__ == "__main__":
    sys.exit(main())
