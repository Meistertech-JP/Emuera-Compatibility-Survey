"""Verify the saved comparison coverage, verdicts and available evidence."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from sys import argv

root = Path(argv[1]).resolve()
assert __debug__


def read(name):
    relative = PurePosixPath(name)
    assert not relative.is_absolute() and ".." not in relative.parts
    assert ":" not in name and "\\" not in name
    path = (root / relative).resolve(strict=True)
    assert path.is_relative_to(root)
    return path.read_bytes()


registry = json.loads(read("results/survey.json"))["main_scenarios"]
verdicts = {row["case_id"]:row["scenario_verdict"] for row in registry}
saved = json.loads(read("evidence/saved-comparisons-486/index.json"))["cases"]
data = json.loads(read("evidence/saved-comparison-predicates/index.json"))
files = {}
direct = set()
assert len(verdicts) == 2898 and len(saved) == data["saved_comparison_cases"] == 486
assert sum(data["saved_comparison_counts"].values()) == 486
assert data["saved_comparison_counts"]["further_predicate_review"] == 0
for cid, row in data["cases"].items():
    assert row["historical_verdict"] == verdicts[cid]
    if "direct_condition_replays" in row["checks"]:
        direct.add(cid)
    assert row["files"], cid
    for ref in row["files"]:
        path = ref["path"]
        if path not in files:
            raw = read(path)
            files[path] = (sha256(raw).hexdigest(),len(raw))
        assert files[path] == (ref["sha256"],ref["bytes"]), path
assert len(direct) == data["direct_cases"] == 58
assert set(data["cases"]) == set(saved) | direct
print(f"Verified 486 saved cases, 58 direct cases, {len(files)} evidence members.")
