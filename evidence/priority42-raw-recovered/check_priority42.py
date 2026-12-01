"""Verify the recovered exact archived bytes and selected 42 comparisons."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import runpy
import sys

GROUP="evidence/priority42-raw-recovered/"
PINNED_CONTEXT="evidence/paired-launch-replays-20261127/index.json"

def digest(raw):
    return sha256(raw).hexdigest()

def text(data):
    encodings=("utf-16",) if data.startswith((b"\xff\xfe",b"\xfe\xff")) else ("utf-8-sig","cp932")
    for encoding in encodings:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    raise UnicodeError("Unsupported stream")

def verify(read, compare):
    index=json.loads(read(GROUP+"index.json"))
    refs=json.loads(read(PINNED_CONTEXT))["cases"]
    counts=Counter()
    for cid, row in index["cases"].items():
        original=refs[cid]
        assert original["family"]=="paired42" and original["historical_verdict"]==row["historical_verdict"]
        pinned={}
        for ref in row["files"]:
            raw=read(ref["path"])
            assert len(raw)==ref["bytes"] and digest(raw)==ref["sha256"]
            pinned[ref["label"]]=raw
        for name,pin in row["public_input_hashes"].items():
            assert digest(pinned[name])==pin
        n=pinned["Native archived display history"]
        assert digest(n)==original["archived_stream_sha256"]["native_log"]
        candidate={}
        for side in ("stdout","stderr"):
            assert digest(pinned[f"PyEmuera 3.0.0 {side}"])==original["archived_stream_sha256"][side]
            raw=pinned[f"PyEmuera replay 806a53a8 {side}"]
            assert digest(raw)==original["candidate_stream_sha256"][side]
            candidate[side]=text(raw).splitlines()
        assert row["replay_engine_sha256"]==original["runs"]["candidate"]["engine_sha256"]
        assert row["replay_returncode"]==original["candidate_returncode"]
        checked=compare(cid,dict(original_native_history=text(n).splitlines(),candidate_streams=candidate,
                                 candidate_returncode=row["replay_returncode"],public_replay_checks=original["public_replay_checks"]))
        assert checked==row["comparison"]==original["comparison"]
        counts[checked["case_kind"]]+=1
    assert counts=={"runtime_diagnostic":11,"normal_archived_history_prefix":31}
    return {"cases":len(index["cases"]),"scope_counts":dict(counts)}

if __name__=="__main__":
    assert __debug__
    script=Path(__file__).resolve().with_name("compare42.py")
    compare=runpy.run_path(str(script))["compare"]
    with ZipFile(Path(sys.argv[1])) as archive:
        print(json.dumps(verify(archive.read,compare)))

