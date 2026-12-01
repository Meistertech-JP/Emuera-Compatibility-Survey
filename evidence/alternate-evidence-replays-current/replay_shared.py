"""Replay four historical shared display fixtures with separate public and current products."""
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZipFile

PINS = {"public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
        "candidate": "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"}
BASE = "evidence/"
BATCHES = {"multi-group-second-72-20261117/0": 20, "multi-group-second-72-20261117/33": 8,
           "multi-group-second-72-20261117/35": 6, "multi-group-101-20261117/61": 17}


CSV_BATCHES = {"multi-group-101-20261117/58": 16, "multi-group-101-20261117/59": 1,
               "multi-group-101-20261117/60": 1}


def sha(raw):
    return sha256(raw).hexdigest()


def run(engine, inputs, folder, stdin):
    (folder / "CSV").mkdir(parents=True)
    for name, raw in inputs.items():
        path = folder / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(raw)
    env = {name: value for name, value in os.environ.items()
           if name not in {"PYTHONPATH", "PYTHONHOME", "PYTHONIOENCODING", "PYTHONUTF8"}}
    result = subprocess.run([sys.executable, "-I", "-B", str(engine), ".", "--debug"],
                            cwd=folder, env=env, input=stdin, capture_output=True,
                            timeout=45, check=False)
    history = (folder / ".pyemuera/logs/emuera.log").read_bytes()
    streams = {"stdout": result.stdout, "stderr": result.stderr, "history": history}
    for channel, raw in streams.items():
        (folder / (channel + ".bin")).write_bytes(raw)
    assert all((folder / name).read_bytes() == raw for name, raw in inputs.items())
    return result.returncode, streams


def replay(survey, released, candidate, out, batches):
    engines = {"public": released, "candidate": candidate}
    assert all(sha(engine.read_bytes()) == PINS[role] for role, engine in engines.items())
    out.mkdir()
    receipt = {}
    with ZipFile(survey) as z:
        manifest = {row["path"]: row for row in json.loads(z.read("manifests/public-file-set.json"))["files"]}

        def read(path, pin=None):
            raw = z.read(path)
            assert len(raw) == manifest[path]["size"] and sha(raw) == manifest[path]["sha256"]
            assert pin is None or sha(raw) == pin
            return raw

        shared = json.loads(read(BASE + "historical-shared-149/index.json"))["cases"]
        routes = json.loads(read(BASE + "execution-routes-521/index.json"))["cases"]

        for batch, count in batches.items():
            group, slot = batch.split("/")
            ref = BASE + group + "/"
            batch_row = json.loads(read(ref + "index.json"))["batches"][int(slot)]
            label = batch_row["group"]
            if batch in CSV_BATCHES:
                label += "-" + batch_row["batch_id"]
            selected = [cid for cid, row in shared.items() if row["batch"] == batch
                        and (routes.get(cid, {}).get("input") or {}).get("scope") == "selected_condition_observed_in_both"]
            assert len(selected) == count
            streams, csv_inputs = {}, {}
            for mode in batch_row["modes"]:
                role = mode["mode"]
                roles = ("fixture", "config", "stdout", "stderr", "history")
                assets = [item for item in mode["assets"] if item["role"] in roles and item["status"] == "included"]
                streams[role] = {item["role"]: read(ref + item["path"], item["sha256"]) for item in assets}
                assert len(streams[role]) == len(assets)
                csv_inputs[role] = {}
                for item in mode["assets"]:
                    if item["role"] == "input_csv" and item["status"] == "included":
                        name = item["input_name"]
                        relative = PurePosixPath(name)
                        assert relative.parts[0].casefold() == "csv" and len(relative.parts) == 2
                        assert "\\\\" not in name and ":" not in name and name not in csv_inputs[role]
                        csv_inputs[role][name] = read(ref + item["path"], item["sha256"])
            assert all(items == next(iter(csv_inputs.values())) for items in csv_inputs.values())
            n1, n2, original = streams.values()
            assert all(n1[k] == n2[k] == original[k] for k in ("fixture", "config"))
            assert n1["history"] == n2["history"]
            folder = out / label
            folder.mkdir()
            (folder / "native-history.bin").write_bytes(n1["history"])
            for name in ("history", "stdout", "stderr"):
                (folder / ("archived-public-" + name + ".bin")).write_bytes(original[name])
            inputs = {"ERB/SEARCHBOUND01.ERB": original["fixture"], "emuera.config": original["config"]}
            inputs.update(next(iter(csv_inputs.values())))
            stdin = b"\r\n" * 8 if label == "print-wait-normal-20261113-240" else b""
            results = {}
            for role, engine in engines.items():
                code, actual = run(engine, inputs, folder / role, stdin)
                checks = {k: raw == original[k] for k, raw in actual.items()}
                results[role] = {"exit": code, "archive_exact": checks,
                                 "raw_sha256": {k: sha(raw) for k, raw in actual.items()}}
            print(label, len(selected), results, flush=True)
            receipt[label] = {"cases": selected, "results": results,
                              "input_sha256": {name: sha(raw) for name, raw in inputs.items()},
                              "stdin_hex": stdin.hex(), "archived_source": ref + "index.json",
                              "archived_batch_index": int(slot)}
    identity = {"survey_sha256": sha(survey.read_bytes()), "engine_sha256": PINS}
    (out / "identity.json").write_text(json.dumps(identity, indent=2) + "\n", encoding="utf8")
    (out / "replay.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    assert __debug__
    mode = sys.argv[5] if len(sys.argv) == 6 else "display"
    replay(*(Path(arg).resolve() for arg in sys.argv[1:5]), {"display": BATCHES, "csv": CSV_BATCHES}[mode])
