"""Recheck all archived execution-condition cases on the pinned current engine."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

INDEX = "evidence/paired-launch-replays-20261127/index.json"
PINS = {
    "survey": "9b08f1849cc3738b7a4da89c7c97e5ec336b9a3745be5964ae3d170b580c4b09",
    "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "candidate": "4f6dad82316f79f63569fad823b6a615c799374609e1b105cdff8fe05b0e68b5",
}
OLD_BUILD = "806a53a8ef6fccc469e13b481e044e48c2ad1e79a003ced07a7fd42d92aa469b"
ALLOWED_ARGS = {(".",), ("--debug", "."), (".", "--no-wait")}


def digest(data):
    return sha256(data).hexdigest()


def stop(exit_row):
    return exit_row["exit"] if "exit" in exit_row else exit_row["exit_code"]


def replay(case, inputs, launch, stdin, pyz, readonly, scratch, use_history):
    with TemporaryDirectory(dir=scratch) as tmp:
        root = Path(tmp)
        (root / "CSV").mkdir()
        for name, raw in inputs.items():
            path = PurePosixPath(name)
            assert path.parts and not path.is_absolute() and ".." not in path.parts
            assert ":" not in name and chr(92) not in name
            dst = root / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(raw)
        slot = root / ".pyemuera/saves/3.json"
        if readonly:
            slot.chmod(stat.S_IREAD)
        try:
            env = {k: v for k, v in os.environ.items() if k not in
                   {"PYTHONIOENCODING", "PYTHONUTF8", "PYTHONPATH", "PYTHONHOME"}}
            began = datetime.now(timezone.utc).isoformat()
            try:
                cp = subprocess.run([sys.executable, "-I", "-B", str(pyz), *launch], input=stdin,
                                    cwd=root, env=env, capture_output=True, timeout=35,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
                exit_code, stdout, stderr = cp.returncode, cp.stdout, cp.stderr
            except subprocess.TimeoutExpired as error:
                exit_code, stdout, stderr = None, error.stdout or b"", error.stderr or b""
            elapsed_end = datetime.now(timezone.utc).isoformat()
            streams = {"stdout": stdout, "stderr": stderr}
            if use_history:
                path = root / ".pyemuera/logs/emuera.log"
                if path.is_file():
                    streams["history"] = path.read_bytes()
            state = {}
            if readonly:
                assert slot.is_file(), case
                state = {"slot_preserved": slot.read_bytes() == inputs[".pyemuera/saves/3.json"],
                         "slot_readonly": not bool(slot.stat().st_mode & stat.S_IWRITE)}
            return exit_code, streams, state, began, elapsed_end
        finally:
            if readonly and slot.is_file():
                slot.chmod(stat.S_IWRITE | stat.S_IREAD)


def main():
    parser = ArgumentParser(description=__doc__)
    for name in (*PINS, "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    for name, pin in PINS.items():
        path = getattr(args, name).resolve(strict=True)
        assert digest(path.read_bytes()) == pin, name
        setattr(args, name, path)
    args.out.mkdir()
    cases = {}
    stored = set()
    counts = Counter()
    with ZipFile(args.survey) as z, ZipFile(args.out / "replay-outputs.zip", "x", ZIP_DEFLATED) as outputs:
        manifest = {r["path"]: (r["size"], r["sha256"]) for r in
                    json.loads(z.read("manifests/public-file-set.json"))["files"]}

        def read(name, pin=None):
            raw = z.read(name)
            assert manifest[name] == (len(raw), digest(raw)) and (pin is None or digest(raw) == pin), name
            return raw

        def archive(raw):
            pin = digest(raw)
            if pin not in stored:
                outputs.writestr(f"objects/{pin}.bin", raw)
                stored.add(pin)
            return pin

        history = {r["case_id"]: r["scenario_verdict"] for r in
                   json.loads(read("results/survey.json"))["main_scenarios"]}
        for case, row in json.loads(read(INDEX))["cases"].items():
            if row["family"] != "execution_condition_readback":
                continue
            assert row["historical_verdict"] == history[case], case
            record = row["comparison"]
            launch = record["launch_options"]
            assert tuple(launch) in ALLOWED_ARGS
            stdin = bytes.fromhex(record["stdin_hex"] or "")
            native = record["native"]
            for ref in native["outputs"]:
                read(ref["path"], ref["sha256"])
            inputs = {b["relative_name"]: read(b["path"], b["sha256"]) for b in record["inputs"]}
            assert len(inputs) == len(record["inputs"])
            fst = bool(record.get("filesystem_scope"))
            assert not fst or case == "SAVEIO204_delete_readonly", case
            scoped = dict(historic_verdict=history[case], input_provenance=record["input_provenance"],
                          observation_scope=record["scope"], launch_options=launch,
                          stdin_sha256=digest(stdin), native_ref=native["outputs"], runs={})
            for side, saved_key, saved_engine in (("public", "3.0.0", PINS["public"]),
                                                  ("candidate", "3.1.0.dev1", OLD_BUILD)):
                reference = record["runs"][saved_key]
                assert reference["engine_sha256"] == saved_engine, (case, saved_key)
                saved = {key: read(v["path"], v["sha256"]) for key, v in reference["outputs"].items()}
                result, actual, state, started, ended = replay(case, inputs, launch, stdin,
                    getattr(args, side), fst, args.out, "history" in saved)
                expected_state = {n: reference[n] for n in ("slot_preserved", "slot_readonly") if n in reference}
                eq = {"exit_code": result == stop(reference), "filesystem_state": state == expected_state}
                eq.update({k: actual[k] == saved[k] if k in actual and k in saved else False for k in actual.keys() | saved.keys()})
                exact = all(eq.values())
                counts[f"{side}_{'exact' if exact else 'changed'}"] += 1
                scoped["runs"][side] = {"engine_sha256": PINS[side], "saved_engine_sha256": saved_engine,
                    "began_utc": started, "ended_utc": ended, "exit_code": result, "filesystem_state": state,
                    "saved_outputs_match": eq, "outputs": {k: archive(v) for k,v in actual.items()}}
            cases[case] = scoped
            if not all(all(v["saved_outputs_match"].values()) for v in scoped["runs"].values()):
                print(case, {s: [k for k,v in r["saved_outputs_match"].items() if not v]
                             for s,r in scoped["runs"].items()}, flush=True)
            elif len(cases) % 25 == 0:
                print("cases", len(cases), flush=True)
    assert len(cases) == 103
    report = dict(artifact_sha256=PINS, python=sys.version, platform=sys.platform, counts=dict(counts),
                  output_archive_sha256=digest((args.out/"replay-outputs.zip").read_bytes()),
                  scope="New isolated CLI runs on both engines. The Native observations are previously archived.",
                  cases=cases)
    (args.out / "readback.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
    print(dict(counts))


if __name__ == "__main__":
    main()
