"""Verify the evidence linked from both launch collections in a survey ZIP."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

GROUPS = {"display-data-and-training-current":100, "csv-slice-and-unicode-current":96}

def check(archive):
    with ZipFile(archive) as package:
        registry = {r["case_id"]:r["scenario_verdict"]
                    for r in json.loads(package.read("results/survey.json"))["main_scenarios"]}
        manifest = {r["path"]:r for r in json.loads(package.read("manifests/public-file-set.json"))["files"]}
        assert len(registry) == 2898
        tested = set()
        for group, count in GROUPS.items():
            path = f"evidence/{group}/index.json"
            raw = package.read(path)
            assert sha256(raw).hexdigest() == manifest[path]["sha256"]
            index = json.loads(raw)
            assert len(index["cases"]) == count
            for cid, row in index["cases"].items():
                assert row["historical_verdict"] == registry[cid] and row["files"]
                for ref in row["files"]:
                    key = ref["path"]
                    raw = package.read(key)
                    assert sha256(raw).hexdigest() == ref["sha256"] == manifest[key]["sha256"]
                    assert len(raw) == ref["bytes"] == manifest[key]["size"]
                    tested.add(key)
        print(json.dumps({"cases":sum(GROUPS.values()), "unique_assets_validated":len(tested)}))

if __name__ == "__main__":
    assert __debug__
    check(Path(sys.argv[1]))
