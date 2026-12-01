"""Replay sealed array, control-flow and lookup fixtures against both CLI builds."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZipFile

GROUPS = {"matcharray-parent": 1, "skip-call-classic-original": 2,
          "config-lookup-method-original": 2}
PINS = {"public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
        "candidate": "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"}


def digest(data):
    return sha256(data).hexdigest()


def load_jobs(survey):
    with ZipFile(survey) as archive:
        manifest = {item["path"]: item for item in json.loads(
            archive.read("manifests/public-file-set.json"))["files"]}

        def read(path, pinned=None):
            data = archive.read(path)
            assert digest(data) == manifest[path]["sha256"]
            assert len(data) == manifest[path]["size"]
            assert pinned is None or pinned == digest(data)
            return data

        for group, depth in GROUPS.items():
            prefix = f"evidence/{group}-historical/"
            batches = defaultdict(dict)
            for case, row in json.loads(read(prefix + "index.json"))["cases"].items():
                batches[row["inputs"][0]["file"].split("/")[0]][case] = row
            for batch, cases in batches.items():
                first = next(iter(cases.values()))
                assert all(row["inputs"] == first["inputs"] and row["outputs"] == first["outputs"]
                           for row in cases.values())
                inputs = {}
                for item in first["inputs"]:
                    path = PurePosixPath(item["file"])
                    assert not path.is_absolute() and ".." not in path.parts and "\\" not in item["file"]
                    relative = PurePosixPath(*path.parts[depth:]).as_posix()
                    assert relative != "." and relative not in inputs
                    inputs[relative] = read(prefix + item["file"], item["sha256"])
                streams = {}
                for role, items in first["outputs"].items():
                    streams[role] = [(PurePosixPath(item["file"]).name,
                                      read(prefix + item["file"], item["sha256"])) for item in items]
                yield group, batch, cases, inputs, streams


def capture(job, engines, output):
    group, batch, cases, inputs, streams = job
    old = dict(streams["PyEmuera"])
    native = [raw for _, raw in streams["Emuera"]]
    observations = {}
    env = {k: v for k, v in os.environ.items()
           if k not in {"PYTHONHOME", "PYTHONPATH", "PYTHONUTF8", "PYTHONIOENCODING"}}
    for role, engine in engines.items():
        folder = output / batch / role
        (folder / "CSV").mkdir(parents=True)
        for path, raw in inputs.items():
            target = folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        result = subprocess.run([sys.executable, "-I", "-B", str(engine), ".", "--debug"],
                                cwd=folder, env=env, input=b"", capture_output=True,
                                timeout=45, check=False)
        seen = {"stdout.bin": result.stdout, "stderr.bin": result.stderr}
        history = folder / ".pyemuera/logs/emuera.log"
        if history.is_file():
            seen["emuera.log"] = history.read_bytes()
        for name, raw in seen.items():
            (folder / name).write_bytes(raw)
        observations[role] = {
            "exit": result.returncode,
            "sha256": {name: digest(raw) for name, raw in seen.items()},
            "matches_archived_public": {name: seen.get(name) == raw for name, raw in old.items()
                                        if name != "saved-outputlog.txt"},
            "history_matches_native": [seen.get("emuera.log") == raw for raw in native],
        }
        assert all((folder / path).read_bytes() == raw for path, raw in inputs.items())
    print(batch, len(cases), [(r["exit"], r["matches_archived_public"])
                             for r in observations.values()], flush=True)
    return batch, {
        "group": group, "cases": list(cases), "observations": observations,
        "input_sha256": {name: digest(raw) for name, raw in inputs.items()},
        "native_history_sha256": [digest(raw) for raw in native],
        "archived_public": {name: digest(raw) for name, raw in old.items()},
    }


def main(survey, public, candidate, output):
    engines = {"public": public, "candidate": candidate}
    assert all(digest(path.read_bytes()) == PINS[role] for role, path in engines.items())
    jobs = list(load_jobs(survey))
    assert len(jobs) == 26 and sum(len(batch[2]) for batch in jobs) == 82
    output.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(pool.map(lambda job: capture(job, engines, output), jobs))
    (output / "replay.json").write_text(json.dumps({
        "survey_sha256": digest(survey.read_bytes()), "engines": PINS, "batches": results
    }, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    assert __debug__
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
