"""Recompute the array-range comparisons from a survey archive."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

GROUP = "evidence/array-range-current-20"
INDEX = f"{GROUP}/index.json"


def verify(archive):
    data = json.loads(archive.read(INDEX))
    assert len(data["cases"]) == 20
    old = json.loads(archive.read(data["historical_index"]))["cases"]
    known = {entry["case_id"]: entry["scenario_verdict"]
             for entry in json.loads(archive.read("results/survey.json"))["main_scenarios"]}

    def asset(ref):
        raw = archive.read(ref["path"])
        assert len(raw) == ref["bytes"] and sha256(raw).hexdigest() == ref["sha256"], ref["path"]
        return raw

    for case_id, row in data["cases"].items():
        assert row["historical_verdict"] == known[case_id] == "different_scoped"
        original = {ref["label"]: ref for ref in old[case_id]["files"]}
        files = {ref["label"]: ref for ref in row["files"]}
        assert len(files) == len(row["files"])
        assert all(files[name] == ref for name, ref in original.items())
        raw = {key: asset(ref) for key, ref in files.items()}
        native = raw["Emuera1824+v24 OUTPUTLOG"]
        current = raw["Current CLI stdout"].decode("utf-8").splitlines()
        value, = [line for line in native.decode("utf-16").splitlines() if line.startswith("VALUE=")]
        assert [line for line in current if line.startswith("VALUE=")] == [value] == row["native_values"]
        assert "DONE" in current and row["runs"]["current"]["exit"] == 0
        assert raw["Current CLI OUTPUTLOG"] == native
        assert raw["Replayed 3.0.0 stdout"] == raw["PyEmuera 3.0.0 stdout"]
        assert raw["Replayed 3.0.0 stderr"] == raw["PyEmuera 3.0.0 stderr"]
        for side, label in (("current", "Current CLI"), ("public", "Replayed 3.0.0")):
            receipt = row["runs"][side]
            assert receipt["fixture_sha256"] == files["ERB"]["sha256"]
            assert receipt["config_sha256"] == files["Emuera1824+v24 config"]["sha256"]
            assert receipt["engine_sha256"] == data["engine_sha256"][side]
            for channel in ("stdout", "stderr"):
                assert receipt[channel + "_sha256"] == files[label + " " + channel]["sha256"]
        assert row["runs"]["public"]["exit"] == 1
        assert row["runs"]["current"]["outputlog_sha256"] == files["Current CLI OUTPUTLOG"]["sha256"]
    return {"cases": len(data["cases"]), "public_stream_pairs_reproduced": 20, "current_native_logs_equal": 20}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with ZipFile(args.archive) as archive:
        print(json.dumps(verify(archive)))


if __name__ == "__main__":
    main()
