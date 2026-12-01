"""Recalculate observed pre-call values and guard behavior from archived logs."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MARKER=re.compile(r"(?m)^GUARD121 LC=(-?\d+) LEN=(\d+) FIND=(-?\d+) POP=(\d+) STATE=([^\r\n]+)\r?$")


def verify():
    cases=json.loads((HERE/"index.json").read_bytes())["cases"]
    n=0
    diff=0
    for cid,row in cases.items():
        files={}
        for ref in row["files"]:
            path=(ROOT/ref["path"]).resolve()
            if not path.is_relative_to(HERE/cid):
                raise ValueError(f"{cid}: unsafe path")
            raw=path.read_bytes()
            if len(raw)!=ref["size"] or sha256(raw).hexdigest()!=ref["sha256"]:
                raise ValueError(f"{cid}: invalid {path.name}")
            files[ref["path"]]=raw
        assert len(files)==len(row["files"])
        n+=len(files)
        observed={}
        for side,info in row["observations"].items():
            text=files[info["output"]].decode("utf-16" if side=="native" else "utf-8-sig")
            markers=MARKER.findall(text)
            assert len(markers)<=1
            metrics=None
            if markers:
                keys=("linecount_delta","history_length","history_find","pending_length","state")
                metrics=dict(zip(keys,[*(int(k) for k in markers[0][:4]),markers[0][4]],strict=True))
            reached=any(line.startswith(("REVIEW AFTER","REVIEW DONE","AFTER ","DONE ")) for line in text.splitlines())
            assert metrics==info["metrics"] and reached==info["continued"],(cid,side)
            if side=="native":
                assert f'{row["filename"]}の{row["target_line"]}行目でエラー' in text
            if side=="candidate_3_1":
                error,=[b for n,b in files.items() if n.endswith("/candidate_3_1.stderr.txt")]
                assert info["exit_code"]==1 and f'{row["filename"]}:{row["target_line"]}: E_'.encode() in error
            observed[side]=(metrics,reached)
        assert observed["native"]==observed["candidate_3_1"] and observed["native"][0] is not None, cid
        diff += observed["native"]!=observed["public_3_0"]
    assert len(cases)==22
    return {"cases_verified":len(cases),"members_verified":n,"public_3_0_observable_differences":diff}


if __name__=="__main__":
    print(json.dumps(verify()))
