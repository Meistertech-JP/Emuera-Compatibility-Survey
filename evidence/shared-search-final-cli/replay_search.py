"""Verify or replay the packaged string-array search observations."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

GROUP = "evidence/find-element-current-64"
INDEX = GROUP + "/index.json"


def digest(raw):
    return sha256(raw).hexdigest()


def verify(archive, public=None, candidate=None, case_id=None):
    index = json.loads(archive.read(INDEX))
    cases = index["cases"]
    runs = index["fixtures"]
    assert len(cases) == 64 and len(runs) == 61
    source = json.loads(archive.read(index["original_trace"]))["cases"]
    assert cases.keys() == source.keys()
    checks = Counter()

    def asset(ref):
        raw = archive.read(ref["path"])
        assert digest(raw) == ref["sha256"] and len(raw) == ref["bytes"], ref["path"]
        return raw

    def markers(lines, marker):
        pattern = re.compile(r"^(?:BEFORE|ARG|AFTER|EVAL|ARRAY) " + re.escape(marker) + r"(?: |$)")
        return [line for line in lines if pattern.match(line)]

    selected = {case_id: cases[case_id]} if case_id else cases
    required = set()
    for case, row in selected.items():
        archived = source[case]
        currents = runs[row["fixture"]]
        required.add(row["fixture"])
        assert archived["historical_verdict"] == row["historical_verdict"] == "different_scoped"
        assert archived["fixture"] == row["fixture"] and archived["condition_pointer"] == row["condition_pointer"]
        assert archived["inputs"] == currents["inputs"]
        assert all(asset(ref) is not None for ref in row["files"])
        marker = row["marker"]
        observations = archived["observations"]
        old_native = observations["native-01"]
        native_logs = [asset(observations[mode]["raw"]).decode("utf-16").splitlines()
                       for mode in ("native-01", "native-02")]
        native = markers(native_logs[0], marker)
        assert native and native == markers(old_native["lines"], marker)
        assert native == markers(native_logs[1], marker)
        original = observations["public-01"]
        old_current = currents["public"]
        assert asset(original["raw"]) == asset(old_current["stdout"])
        assert asset(original["stderr"]) == asset(old_current["stderr"])
        assert old_current["exit"] == original["termination"]["process_returncode"]
        current = currents["candidate"]
        assert native == markers(asset(current["stdout"]).decode("cp932").splitlines(), marker)
        checks["case_markers_match_native"] += 1
        if row["stop_line"] is not None:
            assert old_native["outcome"] in ("range_error", "regex_error")
            native_stop = f"MAIN.ERBの{row['stop_line']}行目でエラーが発生しました:"
            assert all(any(line.startswith(native_stop) for line in log) for log in native_logs)
            stderr = asset(current["stderr"]).decode("cp932")
            expected = rf"(?:ERB/)?MAIN\.ERB:{row['stop_line']}:"
            assert current["exit"] == 1 and re.search(expected, stderr, re.I)
            checks["stops_at_recorded_line"] += 1
        else:
            assert current["exit"] == 0 and any(line.startswith("AFTER ") for line in native)
            checks["reaches_after_marker"] += 1
    if public is not None or candidate is not None:
        assert public is not None and candidate is not None
        env = {key: value for key, value in os.environ.items()
               if key not in {"PYTHONIOENCODING", "PYTHONUTF8", "PYTHONPATH", "PYTHONHOME"}}
        for side, engine in (("public", public), ("candidate", candidate)):
            pin = index["engine_sha256"]["public"] if side == "public" else "cb96d06f2aa5c586b4960ce461396bbc6539395ec5aa2b70dd1783f6ed113ceb"
            assert digest(engine.read_bytes()) == pin
            for fixture_id in sorted(required):
                fixture = runs[fixture_id]
                with TemporaryDirectory(prefix="find-element-survey-") as scratch:
                    folder = Path(scratch)
                    (folder / "CSV").mkdir()
                    assert set(fixture["inputs"]) == {"ERB/MAIN.ERB", "emuera.config"}
                    for name, ref in fixture["inputs"].items():
                        dst = folder / name
                        dst.parent.mkdir(exist_ok=True)
                        dst.write_bytes(asset(ref))
                    cp = subprocess.run([sys.executable, "-I", "-B", str(engine), "."],
                                        cwd=folder, env=env, input=b"", capture_output=True, timeout=35)
                expected = fixture[side]
                assert cp.returncode == expected["exit"]
                assert cp.stdout == asset(expected["stdout"]) and cp.stderr == asset(expected["stderr"])
                checks[side + "_exact_cli_replays"] += 1
    return {"cases": len(selected), "fixtures": len(required), **checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path)
    parser.add_argument("--case")
    for name in ("public", "candidate"):
        parser.add_argument("--" + name, type=lambda path: Path(path).resolve(strict=True))
    args = parser.parse_args()
    with ZipFile(args.survey) as archive:
        print(json.dumps(verify(archive, args.public, args.candidate, args.case)))


if __name__ == "__main__":
    main()

