"""Check the published C1 recovery index against the archived survey."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

GROUP = "evidence/recovery-260"
INDEX = GROUP + "/index.json"
COUNTS = {
    "historical_output_both_engines": 215,
    "later_replay_on_original_input": 2,
    "adjusted_observer_followup": 43,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(root):
    @lru_cache(maxsize=None)
    def read(relative):
        name = PurePosixPath(relative)
        require(not name.is_absolute() and ".." not in name.parts and "\\" not in relative
                and ":" not in relative, relative)
        path = root.joinpath(*name.parts).resolve()
        require(path.is_relative_to(root), relative)
        return path.read_bytes()

    cases = json.loads(read(INDEX))["cases"]
    scenarios = json.loads(read("results/survey.json"))["main_scenarios"]
    verdicts = {row["case_id"]: row["scenario_verdict"] for row in scenarios}
    require(len(scenarios) == len(verdicts) == 2898, "Scenario registry")
    observed = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", "tools/verify_operator_followups.py"], cwd=root,
    ))["cases"]
    counts = Counter(row["channel"] for row in cases.values())
    require(counts == COUNTS, "Recovery case counts")
    require(observed.keys() == {cid for cid, row in cases.items() if "successor" in row},
            "Observer case membership")
    history_paths = set()
    evidence_paths = set()
    for cid, row in cases.items():
        require(row["historical_verdict"] == verdicts[cid], cid)
        for stream in row["historical_outputs"].values():
            history_paths.update(ref["path"] for ref in stream)
        if row["channel"] == "historical_output_both_engines":
            require(all(row["historical_outputs"][side] for side in ("Emuera", "PyEmuera")), cid)
        if cid in observed:
            require(row["successor"] == observed[cid], cid)
        if "separate_reached_case" in row:
            require(row["separate_reached_case"] in verdicts and
                    observed[cid]["observation_scope"] == "uncalled_body_excluded", cid)
        if row["channel"] == "later_replay_on_original_input":
            require("fixture" in row and "stop_diagnostic" in row, cid)
        for ref in row["files"]:
            raw = read(ref["path"])
            require(len(raw) == ref["bytes"] and sha256(raw).hexdigest() == ref["sha256"], ref["path"])
            evidence_paths.add(ref["path"])
    require(len(history_paths) == 670 and history_paths <= evidence_paths, "Historical stream coverage")
    return {"cases": len(cases), "channels": dict(counts), "historical_stream_assets": len(history_paths),
            "all_evidence_assets": len(evidence_paths), "observer_semantic_checks": len(observed)}


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parents[2]), indent=2))
