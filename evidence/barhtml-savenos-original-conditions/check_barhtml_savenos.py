"""Verify original adapter inputs and case-bound output from the sealed archive."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

INDEX = "evidence/barhtml-savenos-original-conditions/index.json"
ADAPTER = "evidence/adapter-input-links-180/index.json"
PAIRED = "evidence/paired-launch-replays-20261127/index.json"
RAW = "evidence/scoped-cli-raw-comparison-103/index.json"


def digest(raw):
    return sha256(raw).hexdigest()


def verify(read):
    index = json.loads(read(INDEX))
    documents = {}
    for name in (ADAPTER, PAIRED, RAW):
        data = read(name)
        assert digest(data) == index["checked_index_sha256"][name]
        documents[name] = json.loads(data)["cases"]
    counts = Counter()
    receipts = set()
    for cid, row in index["cases"].items():
        old, fixed, raw = (documents[p][cid] for p in (ADAPTER, PAIRED, RAW))
        assert row["historical_verdict"] == old["historical_verdict"] == fixed["historical_verdict"] == raw["original_verdict"]
        left = {}
        for f in row["files"]:
            data = read(f["path"])
            assert digest(data) == f["sha256"] and len(data) == f["bytes"]
            left[f["path"]] = data
        inputs = {ref["relative_name"]:digest(left[ref["file"]]) for ref in old["inputs"]}
        assert inputs == row["inputs"] == {ref["relative_name"]:ref["sha256"] for ref in fixed["comparison"]["inputs"]}
        launch_hashes = set()
        for mode, proof in old["runs"].items():
            launch = json.loads(left[proof["receipt_path"]])
            record = row["archived_launches"][mode]
            assert launch["mode"] == mode and launch == record["launch"]
            assert launch["inputs_before"] == launch["inputs_after"] == proof["input_sha256"] == inputs
            receipts.add(proof["receipt_sha256"])
            history = left[proof["output_path"]]
            tag = "stdout.bin" if mode == "public-01" else "emuera.log"
            assert launch["selected_output"] == {tag:digest(history)}
            if mode != "public-01":
                assert launch["helper_returncode_is_not_native_natural_exit"]
                assert record["stderr_sha256"] == digest(b"")
                lines = history.decode("utf-16").splitlines()
                positions = raw["native_raw_bindings"][proof["output_path"]]["marker_lines"]
                assert [lines[pos-1] for pos in positions] == row["native_markers"]
                launch_hashes.add(digest(history))
        assert len(launch_hashes) == 1
        assert raw == row["stream_comparison"]
        public = row["archived_launches"]["public-01"]
        for version, side in (("3.0.0", "public"), ("3.1.0.dev1", "candidate")):
            run = fixed["comparison"]["runs"][version]
            for kind, ref in run["outputs"].items():
                stream_hash = digest(left[ref["path"]])
                assert stream_hash == ref["sha256"] == raw[side]["stream_sha256"][kind]
                if side == "public":
                    old_hash = public["launch"]["selected_output"].get(kind+".bin",public["stderr_sha256"])
                    assert stream_hash == old_hash
            assert raw[side]["markers_match"]
        if cid.startswith("BARHTML_GUARDS_20261116_"):
            counts["bar_html"] += 1
        else:
            assert cid == "SAVENOS_DEST_CONFIG_20261116_SN_DYNAMIC37"
            counts["savenos"] += 1
    assert counts == {"bar_html":14,"savenos":1} and len(receipts) == 30
    return {"case_count":sum(counts.values()),"family_counts":dict(counts),"distinct_launch_receipts":len(receipts)}


if __name__ == "__main__":
    assert __debug__
    [archive] = map(Path, sys.argv[1:])
    with ZipFile(archive) as survey:
        print(json.dumps(verify(survey.read)))
