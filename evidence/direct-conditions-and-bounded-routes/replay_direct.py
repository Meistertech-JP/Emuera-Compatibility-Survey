"""Replay the original-input direct-evidence cohorts with exact archived baselines."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

GROUPS = {
    "observed-boundary-original-historical": 55,
    "inrange-config-original-historical": 32,
    "compound-248-original-historical": 20,
}
PINS = {
    "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "candidate": "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff",
}
ROUTES = (
    ((), ("--debug", "."), b""),
    (("-X", "utf8"), ("--debug", "."), b""),
)


def sha(buf):
    return sha256(buf).hexdigest()


def source(survey):
    with ZipFile(survey) as z:
        manifest = {r["path"]: r for r in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        alternate = set(json.loads(z.read("evidence/execution-routes-521/index.json"))["cases"])

        def read(path, expected=None):
            data = z.read(path)
            assert len(data) == manifest[path]["size"] and sha(data) == manifest[path]["sha256"]
            assert expected is None or sha(data) == expected
            return data

        def load(refs):
            return {name: read(row["path"], row["sha256"]) for name, row in refs.items()}

        for group, count in GROUPS.items():
            index = json.loads(read(f"evidence/{group}/index.json"))
            assert index["pyemuera_sha256"] == PINS["public"]
            assert len(index["cases"]) == count and not (set(index["cases"]) & alternate)
            for cid, row in index["cases"].items():
                for step, condition in row.get("conditions", {"0": row}).items():
                    yield (group, cid, step, load(condition["inputs"]), load(condition["outputs"]),
                           condition["pyemuera_exit_code"])


def run(engine, inputs, route):
    flags, opts, stdin = route
    env = {k: val for k, val in os.environ.items()
           if k not in {"PYTHONPATH", "PYTHONHOME", "PYTHONUTF8", "PYTHONIOENCODING"}}
    with TemporaryDirectory(prefix="pyemuera-direct-survey-") as tmp:
        root = Path(tmp)
        (root / "CSV").mkdir()
        for name, data in inputs.items():
            rel = PurePosixPath(name)
            assert not rel.is_absolute() and ".." not in rel.parts and "\\" not in name and ":" not in name
            dest = root / rel
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(data)
        result = subprocess.run([sys.executable, "-I", "-B", *flags, str(engine), *opts],
                                cwd=root, env=env, input=stdin, capture_output=True,
                                timeout=35, check=False)
        history = root / ".pyemuera/logs/emuera.log"
        streams = {"stdout.bin": result.stdout, "stderr.bin": result.stderr}
        if history.is_file():
            streams["pyemuera-emuera.log"] = history.read_bytes()
        assert all((root / name).read_bytes() == data for name, data in inputs.items())
    return result.returncode, streams


def capture(job, engines, out):
    group, cid, step, inputs, expected, exit_code = job
    label = "/".join((group, cid, step))
    assert all(len(PurePosixPath(value).parts) == 1 and value not in (".", "..") and "\\" not in value
               for value in (group, cid, step))
    folder = out / label
    folder.mkdir(parents=True)
    checks = [name for name in expected if name != "native.log"]

    def stored_equal(code, logs):
        return code == exit_code and all(logs.get(name) == expected[name] for name in checks)

    for route in ROUTES:
        old_code, old = run(engines["public"], inputs, route)
        if stored_equal(old_code, old):
            break
    else:
        for name, data in old.items():
            (folder / ("public-" + name)).write_bytes(data)
        print(label, "historical_public_bytes_differ", flush=True)
        return label, {"result": "historical_public_bytes_differ", "exit": old_code,
                       "expected_exit": exit_code, "compared": {name: old.get(name) == expected[name] for name in checks}}

    new_code, new = run(engines["candidate"], inputs, route)
    for prefix, stream in (("public", old), ("candidate", new), ("archived", {"native.log": expected["native.log"]})):
        for name, data in stream.items():
            (folder / (prefix + "-" + name)).write_bytes(data)
    report = {
        "result": "executed", "case": cid, "condition": step,
        "input_sha256": {name: sha(data) for name, data in inputs.items()},
        "route": {"python_flags": route[0], "options": route[1], "stdin_hex": route[2].hex()},
        "public_exit": old_code, "candidate_exit": new_code,
        "native_log_sha256": sha(expected["native.log"]),
        "candidate_stream_sha256": {name: sha(raw) for name, raw in new.items()},
        "candidate_history_matches_native": new.get("pyemuera-emuera.log") == expected["native.log"],
        "candidate_same_as_public": (new_code, new) == (old_code, old),
    }
    print(label, new_code, report["candidate_history_matches_native"], report["candidate_same_as_public"], flush=True)
    return label, report


def main(survey, public, candidate, output):
    engines = {"public": public, "candidate": candidate}
    assert all(sha(path.read_bytes()) == PINS[role] for role, path in engines.items())
    jobs = list(source(survey))
    assert len(jobs) == 113 and len({job[1] for job in jobs}) == 107
    output.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(pool.map(lambda job: capture(job, engines, output), jobs))
    counts = Counter(row["result"] for row in results.values())
    report = {"cases": 107, "counts": counts, "launches": results,
              "survey_sha256": sha(survey.read_bytes()), "engine_sha256": PINS}
    (output / "replay.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(counts))


if __name__ == "__main__":
    assert __debug__
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
