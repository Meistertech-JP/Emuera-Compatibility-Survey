"""Replay the CLI boundary and the two archived corrected observer fixtures."""
import json
from pathlib import Path
from runpy import run_path
import sys
from zipfile import ZipFile

common = run_path(str(Path(__file__).with_name("replay_graphics.py")))
launch, digest, PINS = (common[key] for key in ("launch", "digest", "PINS"))
CORRECTED = (
    "CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116",
    "UNICODE_UNIT_REGEX_OBSERVER_INVALID_STRLENU_20261116",
)


def main(survey, public, candidate, output):
    engines = {"public": public, "candidate": candidate}
    assert all(digest(engine.read_bytes()) == PINS[key] for key, engine in engines.items())
    output.mkdir()
    cases = {}
    with ZipFile(survey) as archive:
        manifest = {row["path"]: row for row in json.loads(archive.read("manifests/public-file-set.json"))["files"]}

        def read(path, pin=None):
            data = archive.read(path)
            assert (len(data), digest(data)) == (manifest[path]["size"], manifest[path]["sha256"])
            assert pin is None or digest(data) == pin
            return data

        def asset(ref):
            data = read(ref["path"], ref["sha256"])
            assert len(data) == ref.get("size", len(data))
            return data

        clicks = json.loads(read("evidence/input239-current-02/index.json"))["cases"]
        followups = json.loads(read("evidence/paired-launch-replays-20261127/index.json"))["cases"]

        def replay(cid, inputs, archived, scope, expected_native):
            results = {}
            for key, engine in engines.items():
                result = launch(engine, inputs)
                fixture = archived[key]
                channel = {"stdout": result.stdout, "stderr": result.stderr}
                assert (result.returncode, list(channel.values())) == (
                    fixture["exit"], [asset(fixture[name]) for name in channel]), (cid, key)
                dest = output / cid / key
                dest.mkdir(parents=True)
                for name, data in channel.items():
                    (dest / (name + ".bin")).write_bytes(data)
                results[key] = {"returncode": result.returncode, "stream_sha256":
                                {name: digest(data) for name, data in channel.items()}}
            cases[cid] = {"input_sha256": {name: digest(data) for name, data in inputs.items()},
                          "scope": scope, "native": expected_native, "results": results}

        for cid, row in clicks.items():
            inputs = {name: asset(ref) for name, ref in row["inputs"].items()}
            archived = {key: {"exit": val["returncode"], **val["streams"]} for key, val in row["cli"].items()}
            replay(cid, inputs, archived, "CLI rejects the GUI input command; archived Native observation followed a click.",
                   row["native"])

        for cid in CORRECTED:
            row = followups[cid]["comparison"]
            prefix = f"evidence/paired-launch-replays-20261127/verified-followups/{cid}/"
            assert all(ref["path"].startswith(prefix) for ref in row["inputs"])
            inputs = {ref["path"][len(prefix):]: asset(ref) for ref in row["inputs"]}
            n = row["runs"]["Emuera1824+v24"]
            log = asset(n["log"])
            assert all(line in log.decode("utf16") for line in n["observations"])
            archived = {side: {"exit": row["runs"][version]["exit_code"],
                               **{key: row["runs"][version][key] for key in ("stdout", "stderr")}}
                        for side, version in (("public", "3.0.0"), ("candidate", "3.1.0.dev1"))}
            replay(cid, inputs, archived, "Replay used the corrected observer: " + row["fixture_edit"], n["observations"])

    assert len(cases) == 4
    report = {"cases": cases, "survey_sha256": digest(survey.read_bytes()), "engines": PINS}
    (output / "readback.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print("4 cases; both CLI streams and statuses exactly reproduced")


if __name__ == "__main__":
    assert __debug__
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
