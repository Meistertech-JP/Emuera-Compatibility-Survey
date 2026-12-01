"""Compare current results with the historically recorded observation boundaries."""
import json
from pathlib import Path
import re
import sys

from runpy import run_path

load_jobs = run_path(str(Path(__file__).with_name("replay.py")))["load_jobs"]


def lines(raw):
    return raw.decode("cp932").splitlines()


def markers(line_set, prefix, name):
    start = f"{prefix} {name}"
    return [line for line in line_set if line == start or line.startswith(start + " ")]


def verify(survey, run_dir):
    receipt = json.loads((run_dir / "replay.json").read_text(encoding="utf-8"))["batches"]
    results = {}
    for group, batch, cases, _, streams in load_jobs(survey):
        rec = receipt[batch]["observations"]
        folder = run_dir / batch
        current = lines((folder / "candidate/stdout.bin").read_bytes())
        old = lines((folder / "public/stdout.bin").read_bytes())
        stderr = lines((folder / "candidate/stderr.bin").read_bytes())
        historical = [raw for _, raw in streams["Emuera"]]
        for key, row in cases.items():
            if batch == "CLASSIC243":
                assert row["run_receipts"]["public-01"]["inherited_console"]
                assert rec["public"]["exit"] == rec["candidate"]["exit"] == 1
                assert any("E_PLATFORM:" in line for line in stderr)
                results[key] = {"batch": batch, "result": "host_precondition_not_met",
                                "observed": "E_PLATFORM at ERB/SEARCHBOUND01.ERB:6",
                                "required": "inherited visible classic Windows console"}
                continue
            assert all(rec["public"]["matches_archived_public"].values())
            details = {}
            if group == "matcharray-parent":
                obs = row["observations_by_run"]
                native = obs["native-01"]
                assert native == obs["native-02"]
                name = native["before"].removeprefix("BEFORE ")
                assert current.count(native["before"]) == 1
                assert markers(current, "ARG", name) == native["args"]
                observed = [line for prefix in ("AFTER", "DATA", "DATASTR")
                            for line in markers(current, prefix, name)]
                assert len(observed) == len(native["after"])
                # Native history may truncate the end of a rendered line.
                assert all(actual.startswith(expected)
                           for actual, expected in zip(observed, native["after"]))
                assert bool(markers(current, "FOLLOW", name)) == native["follow"]
                assert markers(old, "ARG", name) == obs["public-01"]["args"]
                details = {"helper_order": native["helper_order"],
                           "after_line_truncated_in_native": observed != native["after"],
                           "outcome": native["outcome"], "follow": native["follow"]}
                if native["outcome"] == "range_error":
                    line_number, = re.findall(r"の(\d+)行目", native["diagnostic_prefix"])
                    assert rec["candidate"]["exit"] == 1
                    assert any(line.startswith(f"ERB/MAIN.ERB:{line_number}: E_INDEX:") for line in stderr)
                    details["fatal_line"] = int(line_number)
                else:
                    assert rec["candidate"]["exit"] == 0
                    details["return_value"] = native["return_value"]
            elif group == "config-lookup-method-original":
                assert rec["candidate"]["exit"] == 0
                for marker in row["case_markers"]:
                    prefix = marker["condition"]["marker"] + " "
                    assert [line for line in current if line.startswith(prefix)] == [marker["Native"]]
                    assert [line for line in old if line.startswith(prefix)] == [marker["PyEmuera"]]
                details["markers"] = len(row["case_markers"])
            else:
                assert rec["candidate"]["exit"] == 0
                assert all(rec["candidate"]["matches_archived_public"].values())
                assert historical[0] == historical[1]
                assert all(line in current for line in row["native_marker_lines"])
                details["markers"] = len(row["native_marker_lines"])
            results[key] = {"batch": batch, "result": "native_observation_matched", **details}
    assert len(results) == 82
    (run_dir / "scoped-readback.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("matched", sum(row["result"] == "native_observation_matched" for row in results.values()),
          "host_precondition_not_met", sum(row["result"] == "host_precondition_not_met" for row in results.values()))


if __name__ == "__main__":
    assert __debug__
    verify(*(Path(arg) for arg in sys.argv[1:]))
