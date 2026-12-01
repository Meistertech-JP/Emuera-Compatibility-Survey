"""Verify the packaged EVENTDECL fixtures, raw streams and history comparisons."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import sys

GROUP="evidence/eventdecl-raw-readback/"
INDEX=GROUP+"index.json"

def dig(raw):
    return sha256(raw).hexdigest()

def verify(read):
    data=json.loads(read(INDEX))
    archive=json.loads(read("evidence/paired-launch-replays-20261127/index.json"))["cases"]
    for cid,row in data["cases"].items():
        prior=archive[cid]["comparison"]
        assert row["historical_verdict"]==archive[cid]["historical_verdict"]
        files={}
        for f in row["files"]:
            raw=read(f["path"])
            assert len(raw)==f["bytes"] and dig(raw)==f["sha256"]
            files[f["label"]]=raw
        assert all(dig(files[name])==pin for name,pin in row["input_hashes"].items())
        native=files["Native 1 display history"]
        assert native==files["Native 2 display history"]==files["PyEmuera replay 806a53a8 exported history"]
        assert dig(native)==prior["candidate_history_sha256"]
        public=files["PyEmuera 3.0.0 exported history"]
        assert native!=public and dig(public)==prior["exact_archive_history_sha256"]
        for source in (native,public):
            core=[line for line in source.decode("utf-16").splitlines() if line=="BEFORE" or line.startswith("AFTER A=")]
            assert core==row["selected_state"]==prior["comparison_window"]
        assert all(dig(files[f"PyEmuera 3.0.0 {stream}"])==prior["exact_archive_stream_sha256"][stream]
                   for stream in ("stdout","stderr"))
        assert row["replay_warning"] in files["PyEmuera replay 806a53a8 stdout"].decode("cp932").splitlines()
    assert len(data["cases"])==10
    return {"cases":len(data["cases"]),"scope":"Archived display histories and selected state"}

if __name__=="__main__":
    assert __debug__
    with ZipFile(Path(sys.argv[1])) as archive:
        print(json.dumps(verify(archive.read)))

