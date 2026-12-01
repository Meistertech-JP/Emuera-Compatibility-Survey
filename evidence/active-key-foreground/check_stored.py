"""Verify pinned input/output and foreground key-release evidence."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

GROUP = "evidence/active-key-foreground"
INDEX = GROUP + "/index.json"


def verify(read):
    data = json.loads(read(INDEX))
    registry = json.loads(read("results/survey.json"))["main_scenarios"]
    verdicts = {row["case_id"]: row["scenario_verdict"] for row in registry}
    cases = data["cases"]
    assert len(cases) == 4 and Counter(row["fixture"] for row in cases.values()) == {
        "GETKEY": 2, "GETKEYTRIGGERED": 2}
    register = json.loads(read("evidence/register-run-input-links-183/index.json"))["cases"]
    receipts = {}
    for fixture in ("GETKEY", "GETKEYTRIGGERED"):
        members = {cid for cid, row in cases.items() if row["fixture"] == fixture}
        raw = read(f"{GROUP}/receipts/{fixture}.json")
        assert {row["source_receipt_sha256"] for cid, row in cases.items() if cid in members} == {
            sha256(raw).hexdigest()}
        receipt = json.loads(raw)
        assert set(receipt["runs"]) == {fixture}
        assert set(receipt["runs"][fixture]["cases"]) == members
        receipts[fixture] = receipt
    runs = set()
    for cid, row in cases.items():
        assert verdicts[cid] == row["historical_verdict"]
        receipt = receipts[row["fixture"]]
        assert receipt["engine_sha256"] == row["engine_sha256"]
        assert all(receipt[k] == row[k] for k in ("restored_desktop", "sent_keys", "switch_utc", "restored_utc"))
        begin = datetime.fromisoformat(receipt["switch_utc"])
        finish = datetime.fromisoformat(receipt["restored_utc"])
        assert {item["relative_name"]: item["sha256"] for item in register[cid]["inputs"]} == {
            ref["label"]: ref["sha256"] for ref in row["files"] if ref["label"] != "Shared identical output"}
        for ref in row["files"]:
            raw = read(ref["path"])
            assert len(raw) == ref["bytes"] and sha256(raw).hexdigest() == ref["sha256"], ref["path"]
        log = next(ref for ref in row["files"] if ref["label"] == "Shared identical output")
        raw = read(log["path"]).decode("utf-16")
        assert all(marker in raw.splitlines() for marker in row["observed_lines"])
        assert len(row["observed_lines"]) == (5 if "_BOUNDS_" in cid else 3)
        assert row["restored_desktop"] == "Default" and row["sent_keys"] is False
        group = receipt["runs"][row["fixture"]]
        sides = {"native", "public", "candidate"}
        assert set(row["runs"]) == sides
        assert group["expected"] == [line for line in raw.splitlines()
                                    if line.startswith(("ACTIVATION ", "BEFORE ", "AFTER ", "DONE "))]
        historical_runs = register[cid]["runs"]
        assert len(historical_runs) == 2
        assert all(run["outputs"][0]["sha256"] == log["sha256"] for run in historical_runs)
        last_end = begin
        for side in ("native", "public", "candidate"):
            run = row["runs"][side]
            archival = group[side]
            assert all(archival[key] == value for key, value in run.items())
            assert archival["observed"] == group["expected"]
            assert archival["fixture_unchanged"]
            assert archival["fixture_sha256"] == {ref["label"]: ref["sha256"] for ref in row["files"]
                                                  if ref["label"] != "Shared identical output"}
            start, end = (datetime.fromisoformat(run[key]) for key in ("start_utc", "end_utc"))
            assert last_end <= start < end <= finish
            last_end = end
            runs.add((row["fixture"], side, start))
            assert run["log_sha256"] == log["sha256"]
            if side == "native":
                assert run["forced_cleanup"] and run["return_code"] is None
            else:
                assert archival["owned_engine_terminal"] and not run["forced_cleanup"]
                assert run["foreground_before_engine"] and run["foreground_samples"] > 0
                assert run["foreground_key65_states"] == [0] and run["engine_exit_code"] == 0
    assert len(runs) == 6
    return {"case_count": len(cases), "runs": len(runs), "source_receipts": len(receipts),
            "mode": "archived comparison readback"}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python's optimization flags.")
    root = Path(__file__).resolve().parents[2]

    def read(name):
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError(name)
        return path.read_bytes()

    print(json.dumps(verify(read)))
