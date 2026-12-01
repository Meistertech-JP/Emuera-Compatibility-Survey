"""Replay the corrected observer for the 33 blocked OPCONT262 originals."""
import json
from pathlib import Path
from runpy import run_path
import sys
from zipfile import ZipFile

cli = run_path(str(Path(__file__).with_name("replay_graphics.py")))
launch, digest, PINS = (cli[name] for name in ("launch", "digest", "PINS"))
FOLLOW = "evidence/opcont262-followup/index.json"
OP = "evidence/opcont268-historical"


def decode(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16").splitlines()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig").splitlines()
    return raw.decode("cp932").splitlines()


def markers(lines, prefix):
    return [line for line in lines if line.startswith(prefix)]


def main(survey, public, candidate, expected_file, output):
    engines = {"public": public, "candidate": candidate}
    assert all(digest(path.read_bytes()) == PINS[role] for role, path in engines.items())
    expected = json.loads(expected_file.read_bytes())
    assert expected["engines"] == PINS
    with ZipFile(survey) as archive:
        manifest = {row["path"]: row for row in json.loads(archive.read("manifests/public-file-set.json"))["files"]}

        def read(path, pin=None):
            raw = archive.read(path)
            assert (len(raw), digest(raw)) == (manifest[path]["size"], manifest[path]["sha256"])
            assert pin is None or digest(raw) == pin
            return raw

        routing = json.loads(read(FOLLOW))
        original = {}
        corrected = {}
        routes = list(routing["inputs_by_run"].values())
        assert len(routes) == 3 and all(route == routes[0] for route in routes)
        for name, path in routes[0].items():
            original[name] = read(path["original_path"], path["original_sha256"])
            corrected[name] = read(path["followup_path"], path["followup_sha256"])
        assert {name: digest(raw) for name, raw in corrected.items()} == expected["fixture_sha256"]
        assert {name for name in original if original[name] != corrected[name]} == {"ERB/REVIEW.ERB"}
        before, after = [decode(files["ERB/REVIEW.ERB"]) for files in (original, corrected)]
        changes = [{"line": num, "before": left, "after": right}
                   for num, (left, right) in enumerate(zip(before, after), 1) if left != right]
        assert len(before) == len(after)
        assert changes == [{k: row[k] for k in ("line", "before", "after")}
                           for row in routing["observer_changes"]]

        group = json.loads(read(OP + "/index.json"))
        logs = {}
        for mode, row in group["runs"].items():
            run_inputs = {name: read(f"{OP}/{ref['file']}", ref["sha256"]) for name, ref in row["inputs"].items()}
            assert run_inputs == corrected
            asset = row["output"]
            logs[mode] = read(f"{OP}/{asset['file']}", asset["sha256"])
        assert logs["native-01"] == logs["native-02"]
        results = {role: launch(path, corrected) for role, path in engines.items()}
        assert results["public"].stdout == logs["public-01"]
        for role, result in results.items():
            spec = expected[role]
            assert result.returncode == spec["exit"]
            assert digest(result.stdout) == spec["stdout_sha256"]
            assert digest(result.stderr) == spec["stderr_sha256"]

        current = decode(results["candidate"].stdout)
        recorded = {mode: decode(raw) for mode, raw in logs.items()}
        cases = {}
        for cid, route in routing["cases"].items():
            follow = route["case_id"]
            case = group["cases"][follow]
            assert case["historical_verdict"] == route["followup_verdict"]
            for mode, rows in recorded.items():
                start = case["first_line_1_based"][mode] - 1
                window = rows[start:start + case["line_count"][mode]]
                selected = case["selected_lines"][mode]
                marker = " ".join(selected[0].split()[:2]) + " "
                assert markers(window, marker) == selected
                assert markers(window, "EVENT ") == case["helper_order"][mode]
            selected = case["selected_lines"]["native-01"]
            start = current.index(selected[0])
            end = current.index(selected[-1], start + 1) + 1
            window = current[start:end]
            assert markers(window, " ".join(selected[0].split()[:2]) + " ") == selected
            assert markers(window, "EVENT ") == case["helper_order"]["native-01"]
            cases[cid] = {**route, "native_lines": selected, "current_lines": window,
                          "current_matches_native_selected_observations": True}
    assert len(cases) == 33
    output.mkdir()
    for role, observed in results.items():
        for channel in ("stdout", "stderr"):
            (output / f"{role}-{channel}.bin").write_bytes(getattr(observed, channel))
    report = {"survey_sha256": digest(survey.read_bytes()), "engine_sha256": PINS,
              "cases": cases, "streams": {role: expected[role] for role in engines}}
    (output / "replay.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print("33 corrected observer cases matched Native selected observations and helper order.")


if __name__ == "__main__":
    assert __debug__
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
