"""Replay the 80 graphics CLI cases with their distinct historical input layouts."""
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

PINS = {"public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
        "candidate": "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"}


def digest(data):
    return sha256(data).hexdigest()


def jobs(survey, exact):
    with ZipFile(survey) as z:
        manifest = {row["path"]: row for row in json.loads(z.read("manifests/public-file-set.json"))["files"]}

        def data(path, pin=None):
            raw = z.read(path)
            assert (len(raw), digest(raw)) == (manifest[path]["size"], manifest[path]["sha256"])
            assert pin is None or digest(raw) == pin
            return raw

        old = json.loads(data("evidence/graphics80-final-cli/index.json"))["cases"]
        original = json.loads(data("evidence/historical-shared-149/index.json"))["cases"]
        assert set(old) == set(exact)
        for cid, row in old.items():
            native = data(row["native_log_path"])
            expected = exact[cid]
            assert expected["native_log_sha256"] == digest(native)
            historical = original[cid]
            assert row["historical_verdict"] == historical["historical_verdict"]
            release = {ref["role"].split()[-1]: data(ref["path"], ref["sha256"])
                       for ref in historical["files"] if ref["role"].startswith("public")
                       and ref["role"].endswith((" stdout", " stderr"))}
            assert set(release) == {"stdout", "stderr"}
            assert expected["public_stderr_sha256"] == digest(release["stderr"])
            fixtures = {}
            for current, layout in [("public", "original_release"), ("candidate", "original_native")]:
                fixtures[current] = {name: data(ref["path"], ref["sha256"])
                                     for name, ref in row["input_members"][layout].items()}
            yield cid, fixtures, release, expected


def launch(engine, inputs):
    with TemporaryDirectory(prefix="pyemuera-graphics-survey-") as temp:
        root = Path(temp)
        (root / "CSV").mkdir()
        for name, raw in inputs.items():
            entry = PurePosixPath(name)
            assert not entry.is_absolute() and ".." not in entry.parts and "\\" not in name and ":" not in name
            path = root / entry
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(raw)
        env = {key: value for key, value in os.environ.items()
               if key not in {"PYTHONPATH", "PYTHONUTF8", "PYTHONIOENCODING", "PYTHONHOME"}}
        return subprocess.run([sys.executable, "-I", "-B", str(engine), "--debug", "."],
                              cwd=root, env=env, input=b"", capture_output=True, timeout=45)


def capture(job, engines, out):
    cid, fixtures, archived_release, expected = job
    assert len(PurePosixPath(cid).parts) == 1 and cid not in (".", "..") and "\\" not in cid
    result = {}
    for role, engine in engines.items():
        observed = launch(engine, fixtures[role])
        # The published version stopped at command/function resolution in all 80 cases.
        if role == "public":
            assert observed.returncode == expected["public_exit"], cid
            assert observed.stdout == archived_release["stdout"] and observed.stderr == archived_release["stderr"], cid
        else:
            assert observed.returncode == expected["candidate_exit"], cid
            assert digest(observed.stdout) == expected["candidate_stdout_sha256"], cid
            assert digest(observed.stderr) == expected["candidate_stderr_sha256"], cid
        folder = out / cid / role
        folder.mkdir(parents=True)
        (folder / "stdout.bin").write_bytes(observed.stdout)
        (folder / "stderr.bin").write_bytes(observed.stderr)
        result[role] = {"exit": observed.returncode, "stdout_sha256": digest(observed.stdout),
                        "stderr_sha256": digest(observed.stderr)}
    return cid, result


def main(survey, public, candidate, expectation, output):
    engines = {"public": public, "candidate": candidate}
    assert all(digest(path.read_bytes()) == PINS[role] for role, path in engines.items())
    exact = json.loads(expectation.read_bytes())
    assert exact["engines"] == PINS
    required = list(jobs(survey, exact["cases"]))
    assert len(required) == 80
    output.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = dict(pool.map(lambda job: capture(job, engines, output), required))
    counts = {role: dict(Counter(v[role]["exit"] for v in result.values())) for role in engines}
    receipt = {"survey_sha256": digest(survey.read_bytes()), "engine_sha256": PINS,
               "both_streams_exact": len(result), "counts": counts, "cases": result}
    (output / "replay.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")
    print(json.dumps({"cases": len(result), "counts": counts}))


if __name__ == "__main__":
    assert __debug__
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
