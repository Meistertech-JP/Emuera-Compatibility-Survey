"""Replay all eight CSVNUM conditions using their packaged inputs and outputs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


ENGINE_SHA = {
    "3.0.0": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "3.1.0.dev1": "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff",
}
INPUT_PATHS = {"ERB/MAIN.ERB", "csv/CHARA10.CSV", "csv/CHARA30.CSV", "emuera.config"}


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def replay(archive, engines):
    manifest = {row["path"]: row for row in json.loads(
        archive.read("manifests/public-file-set.json"))["files"]}

    def asset(ref):
        name = ref["path"]
        raw = archive.read(name)
        require((digest(raw), len(raw)) == (ref["sha256"], ref["size"])
                == (manifest[name]["sha256"], manifest[name]["size"]), f"Asset differs: {name}")
        return raw

    path = "evidence/paired-launch-replays-20261127/index.json"
    index = json.loads(asset(manifest[path]))["cases"]
    rows = {key: item["comparison"] for key, item in index.items()
            if item["family"] == "csvnum_sp_original_and_corrected_replay"}
    require(len(rows) == 8, "Expected eight CSVNUM rows")
    results = {}
    for key, row in rows.items():
        peer = rows[row["counterpart_case"]]
        require(peer["counterpart_case"] == key and peer["input_variant"] != row["input_variant"],
                f"Counterpart differs: {key}")
        require(row["inputs"].keys() == peer["inputs"].keys() == INPUT_PATHS,
                f"Input paths differ: {key}")
        delta = {path for path in INPUT_PATHS if row["inputs"][path]["sha256"] != peer["inputs"][path]["sha256"]}
        require(delta == {"csv/CHARA10.CSV", "csv/CHARA30.CSV"}, f"Case delta differs: {key}")
        history = asset(row["native"]["log"])
        require(digest(history) == row["native"]["log_sha256"], f"Native replay log differs: {key}")
        logs = history.decode("utf-16").splitlines()
        stop = row["native_stop_line"]
        if row["input_variant"] == "original":
            require(stop == 15 and any(f"の{stop}行目でエラー" in line for line in logs)
                    and not any(line.startswith("DONE_") for line in logs), f"Old stop differs: {key}")
        else:
            require(stop is None and any(line.startswith("DONE_") for line in logs),
                    f"Observed completion differs: {key}")
        inputs = {name: asset(ref) for name, ref in row["inputs"].items()}
        for version, engine in engines.items():
            require(digest(engine.read_bytes()) == ENGINE_SHA[version], f"Engine differs: {version}")
            with TemporaryDirectory(prefix="csvnum-sp-replay-") as temp:
                root = Path(temp)
                for name, raw in inputs.items():
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
                args = [sys.executable, "-I", "-X", "utf8", "-B", str(engine)]
                if row["cli_debug"]:
                    args.append("--debug")
                args.extend(row["cli_arguments"])
                process = subprocess.run(args, cwd=root, input=bytes.fromhex(row["cli_stdin_hex"]),
                                         capture_output=True, timeout=45)
            run = row["cli_runs"][version]
            require((process.returncode, process.stdout, process.stderr) == (
                run["exit"], asset(run["streams"]["stdout"]), asset(run["streams"]["stderr"])),
                f"CLI result differs: {key} {version}")
        results[key] = {"input_variant": row["input_variant"], "both_cli_streams_byte_equal": True,
                        "native_log_sha256": digest(history), "native_stop_line": stop}
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("survey", "sha256", "release", "candidate", "output"):
        parser.add_argument(arg, type=str if arg == "sha256" else Path)
    args = parser.parse_args()
    require(digest(args.survey.read_bytes()) == args.sha256, "Survey ZIP SHA-256 differs")
    with ZipFile(args.survey) as archive:
        result = replay(archive, {"3.0.0": args.release.resolve(), "3.1.0.dev1": args.candidate.resolve()})
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        json.dump({"survey_sha256": args.sha256, "cli_launches": 2 * len(result), "cases": result},
                  output, indent=2)
        output.write("\n")
    print(len(result), 2 * len(result))
