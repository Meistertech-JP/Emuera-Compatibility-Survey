"""Replay the 54 additional non-collision cases and four collision cases."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path, PurePosixPath
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import FunctionType
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
BASE_RUNNER = HERE / "replay_direct.py"
GROUPS = {
    "mixed-text-array-original-historical": 20,
    "encoding-search-original-historical": 14,
    "aggregate-find-original-historical": 13,
    "const-original-historical": 11,
}
COLLISION_GROUP = "mixed-text-array-original-historical"
COLLISION_CASES = frozenset({
    "TEXTFILECOLLISION_LOADTEXTCMD",
    "TEXTFILECOLLISION_LOADTEXTEXPR",
    "TEXTFILECOLLISION_SAVETEXTCMD",
    "TEXTFILECOLLISION_SAVETEXTEXPR",
})
COLLISION_DIRECTORIES = ("txt07.txt", ".pyemuera/text-root/txt07.txt")
api = runpy.run_path(str(BASE_RUNNER))
PINS = api["PINS"]


def sha(data):
    return api["sha"](data)


def select_additional_conditions(indexes):
    assert set(indexes) == set(GROUPS)
    controlled = {
        cid for cases in indexes.values() for cid, row in cases.items()
        if row.get("precreated_directories")
    }
    assert controlled == COLLISION_CASES
    selected = []
    for group, count in GROUPS.items():
        cases = indexes[group]
        assert len(cases) == count
        for cid, row in cases.items():
            if cid in controlled:
                continue
            for step, condition in row.get("conditions", {"0": row}).items():
                selected.append((group, cid, step, condition))
    assert len(selected) == 54
    assert len({row[1] for row in selected}) == 54
    assert not ({row[1] for row in selected} & COLLISION_CASES)
    return selected


def source(survey, scope):
    assert scope in {"additional", "collisions"}
    with ZipFile(survey) as archive:
        manifest = {
            row["path"]: row
            for row in json.loads(archive.read("manifests/public-file-set.json"))["files"]
        }
        alternate = set(json.loads(archive.read("evidence/execution-routes-521/index.json"))["cases"])

        def read(path, expected=None):
            data = archive.read(path)
            assert len(data) == manifest[path]["size"] and sha(data) == manifest[path]["sha256"]
            assert expected is None or sha(data) == expected
            return data

        def load(refs):
            return {name: read(row["path"], row["sha256"]) for name, row in refs.items()}

        if scope == "collisions":
            index = json.loads(read(f"evidence/{COLLISION_GROUP}/index.json"))
            assert index["pyemuera_sha256"] == PINS["public"]
            assert COLLISION_CASES <= set(index["cases"])
            records = [(COLLISION_GROUP, cid, index["cases"][cid]) for cid in sorted(COLLISION_CASES)]
        else:
            indexes = {}
            for group, count in GROUPS.items():
                index = json.loads(read(f"evidence/{group}/index.json"))
                assert index["pyemuera_sha256"] == PINS["public"]
                assert len(index["cases"]) == count
                assert not (set(index["cases"]) & alternate)
                indexes[group] = index["cases"]
            records = select_additional_conditions(indexes)

        jobs = []
        for record in records:
            if scope == "collisions":
                group, cid, row = record
                conditions = row.get("conditions", {"0": row})
            else:
                group, cid, _step, _condition = record
                row = indexes[group][cid]
                conditions = {record[2]: record[3]}
            for step, condition in conditions.items():
                jobs.append((group, cid, step, load(condition["inputs"]), load(condition["outputs"]),
                             condition["pyemuera_exit_code"]))
        expected = 54 if scope == "additional" else 4
        assert len(jobs) == expected and len({job[1] for job in jobs}) == expected
        if scope == "collisions":
            assert {job[1] for job in jobs} == COLLISION_CASES
        return jobs


def prepare_collision_directories(root):
    for name in COLLISION_DIRECTORIES:
        (root / name).mkdir(parents=True)
    assert all((root / name).is_dir() for name in COLLISION_DIRECTORIES)


def run_collision(engine, inputs, route):
    flags, options, stdin = route
    env = {key: value for key, value in os.environ.items()
           if key not in {"PYTHONPATH", "PYTHONHOME", "PYTHONUTF8", "PYTHONIOENCODING"}}
    with TemporaryDirectory(prefix="pyemuera-collision-replay-") as temp:
        root = Path(temp)
        (root / "CSV").mkdir()
        prepare_collision_directories(root)
        for name, data in inputs.items():
            rel = PurePosixPath(name)
            assert not rel.is_absolute() and ".." not in rel.parts and "\\" not in name and ":" not in name
            target = root / rel
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(data)
        result = subprocess.run([sys.executable, "-I", "-B", *flags, str(engine), *options],
                                cwd=root, env=env, input=stdin, capture_output=True,
                                timeout=35, check=False)
        assert all((root / name).is_dir() for name in COLLISION_DIRECTORIES)
        logs = {"stdout.bin": result.stdout, "stderr.bin": result.stderr}
        history = root / ".pyemuera/logs/emuera.log"
        if history.is_file():
            logs["pyemuera-emuera.log"] = history.read_bytes()
        assert all((root / name).read_bytes() == data for name, data in inputs.items())
    return result.returncode, logs


def capture_with_run(run_function):
    original = api["capture"]
    isolated_globals = dict(original.__globals__)
    isolated_globals["run"] = run_function
    return FunctionType(original.__code__, isolated_globals, original.__name__,
                        original.__defaults__, original.__closure__)


def capture_collision(job, engines, output):
    capture = capture_with_run(run_collision)
    label, row = capture(job, engines, output)
    row["fixture_preconditions"] = list(COLLISION_DIRECTORIES)
    row["fixture_preconditions_retained"] = True
    return label, row


def main(survey, public, candidate, output, scope):
    engines = {"public": public, "candidate": candidate}
    assert all(sha(path.read_bytes()) == PINS[role] for role, path in engines.items())
    jobs = source(survey, scope)
    expected = 54 if scope == "additional" else 4
    output.mkdir()
    if scope == "collisions":
        capture = capture_collision
    else:
        capture = api["capture"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(pool.map(lambda job: capture(job, engines, output), jobs))
    counts = Counter(row["result"] for row in results.values())
    report = {"scope": scope, "cases": expected, "launch_count": len(results), "counts": counts,
              "launches": results, "survey_sha256": sha(survey.read_bytes()), "engine_sha256": PINS}
    (output / "replay.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(counts))


if __name__ == "__main__":
    assert __debug__
    if len(sys.argv) != 5:
        raise SystemExit("usage: replay_additional.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz OUTPUT")
    main(*(Path(arg).resolve() for arg in sys.argv[1:]), scope="additional")
