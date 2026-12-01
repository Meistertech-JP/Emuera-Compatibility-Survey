"""Check the original SAVEVAR parser conditions and exact candidate output."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import re
import sys

INDEX="evidence/savevar-parser-final-replay/index.json"
PRIOR="evidence/paired-launch-replays-20261127/index.json"

def dig(data):
    return sha256(data).hexdigest()

def verify(read):
    data=json.loads(read(INDEX))
    old=json.loads(read(PRIOR))["cases"]
    for cid,row in data["cases"].items():
        original=old[cid]
        assert original["family"]=="savevar_runtime_parser_replay"
        assert original["historical_verdict"]==row["historical_verdict"]
        files={}
        for ref in row["files"]:
            raw=read(ref["path"])
            assert len(raw)==ref["bytes"] and dig(raw)==ref["sha256"]
            files[ref["label"]]=raw
        assert row["original_inputs"]==original["comparison"]["inputs"]
        assert all(dig(files[name])==pin for name,pin in row["original_inputs"].items())
        for side in ("stdout","stderr"):
            assert dig(files[f"PyEmuera 3.0.0 {side}"])==original["comparison"]["runs"]["py30"][side+"_sha256"]
        assert row["candidate_engine_sha256"]==data["candidate_engine_sha256"] and row["candidate_returncode"]==1
        lines=files["Native display history"].decode("utf-16").splitlines()
        stop=lines.index("SEARCHBOUND01.ERBの3行目でエラーが発生しました:Emuera1824+v24")
        evidence=row["case_comparison"]
        assert lines[:stop]==evidence["stdout_before_stop"]==files["PyEmuera cb96d06f stdout"].decode("utf8").splitlines()
        assert len(lines[:stop])==2 and lines[stop-1].startswith("BEFORE_")
        body=evidence["body"]
        assert "エラー内容："+body in lines and evidence["line"]==3
        assert re.fullmatch(r"E_[A-Z_]+",evidence["code"])
        assert f'ERB/SEARCHBOUND01.ERB:3: {evidence["code"]}: {body}' in files["PyEmuera cb96d06f stderr"].decode("utf8").splitlines()
    assert len(data["cases"])==10
    return {"cases":len(data["cases"]),"scope":"Native marker, stop location and diagnostic"}

if __name__=="__main__":
    assert __debug__
    with ZipFile(Path(sys.argv[1])) as z:
        print(json.dumps(verify(z.read)))

