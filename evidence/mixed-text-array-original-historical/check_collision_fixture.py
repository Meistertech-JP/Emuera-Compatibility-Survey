"""Check the public replay fixture for all four text-file collision cases."""
from pathlib import Path
import json
import runpy
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REPLAY = ROOT / "evidence/direct-conditions-and-bounded-routes/replay_additional.py"
api = runpy.run_path(str(REPLAY))
case_ids = api["COLLISION_CASES"]
prepare = api["prepare_collision_directories"]
expected = ("txt07.txt", ".pyemuera/text-root/txt07.txt")
additional_groups = api["GROUPS"]
indexes = {
    group: json.loads((ROOT / "evidence" / group / "index.json").read_bytes())["cases"]
    for group in additional_groups
}
selected = api["select_additional_conditions"](indexes)
verifier = runpy.run_path(str(REPLAY.with_name("verify_additional.py")))
golden = json.loads(REPLAY.with_name("additional-replay-expected.json").read_bytes())["scopes"]
sample_label, sample_expected = next(iter(golden["additional"]["cases"].items()))
sample_run = {"case": sample_expected["case_id"],
              "candidate_exit": sample_expected["candidate_exit"],
              "route": sample_expected["route"],
              "candidate_stream_sha256": dict(sample_expected["candidate_stream_sha256"])}
verifier["assert_expected_run"](sample_label, sample_run, sample_expected)
sample_run["candidate_stream_sha256"]["stdout.bin"] = "0" * 64
try:
    verifier["assert_expected_run"](sample_label, sample_run, sample_expected)
except AssertionError:
    pass
else:
    raise AssertionError("verification accepted a changed candidate response hash")
original_capture = api["api"]["capture"]
original_run = original_capture.__globals__["run"]
isolated_run = lambda *args: (0, {})
cloned_capture = api["capture_with_run"](isolated_run)
assert cloned_capture.__globals__ is not original_capture.__globals__
assert cloned_capture.__globals__["run"] is isolated_run
assert original_capture.__globals__["run"] is original_run

assert len(case_ids) == 4
assert tuple(api["COLLISION_DIRECTORIES"]) == expected
assert sum(additional_groups.values()) == 58
assert len(selected) == 54
assert len({row[1] for row in selected}) == 54
assert not ({row[1] for row in selected} & case_ids)
for case_id in sorted(case_ids):
    with TemporaryDirectory(prefix="collision-fixture-check-") as temp:
        root = Path(temp)
        assert case_id in case_ids
        prepare(root)
        assert all((root / name).is_dir() for name in expected)

with TemporaryDirectory(prefix="noncollision-fixture-check-") as temp:
    root = Path(temp)
    assert not (root / "txt07.txt").exists()
    assert not (root / ".pyemuera/text-root/txt07.txt").exists()

print("Replay scope: 54 non-collision cases exclude all four collision cases.")
print("Collision fixture: four cases create both directories; unrelated cases create neither.")
