"""Verify the exact evidence links and re-read the observed flow and marker values."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
INDEX_FIELDS=("call_count","order","index","destination","element0","element1","linecount_delta","history_matches","search_index","pending_length")
EDGE_FIELDS=("linecount_delta","length","equals","search_index","pending_length","count","order","slots_kept","probe_value")
INDEX=r"(?m)^INDEX121 A=(\d+) B=(\d+) IDX=(\d+) C=(\d+) D0=(\d+) D1=(\d+) LC=(-?\d+) EQ=([01]) FIND=(-?\d+) POP=(\d+)\s*$"
EDGE=r"(?m)^EDGE121 LC=(-?\d+) LEN=(\d+) EQ=([01]) FIND=(-?\d+) POP=(\d+) COUNT=(\d+) ORDER=(\d+) KEPT=([01]) VALUE=(\d+)\s*$"


def verify():
    cases=json.loads((HERE/"index.json").read_bytes())["cases"]
    count=0
    members=set()
    for cid,row in cases.items():
        checked={}
        for ref in row["files"]:
            path=(ROOT/ref["path"]).resolve()
            if not path.is_relative_to(HERE/cid):
                raise ValueError(f"{cid}: invalid path")
            raw=path.read_bytes()
            if len(raw)!=ref["size"] or sha256(raw).hexdigest()!=ref["sha256"]:
                raise ValueError(f"{cid}: invalid {path.name}")
            checked[ref["path"]]=raw
            members.add(ref["path"])
        observed={}
        for side,v in row["observations"].items():
            body=checked[v["output"]].decode("utf-16" if side=="native" else "utf-8-sig")
            if row["family"]=="index":
                observations=re.findall(INDEX,body)
                fields=INDEX_FIELDS
                flow={"index_calls":body.splitlines().count("EVENT INDEX A=1")}
            else:
                observations=re.findall(EDGE,body)
                fields=EDGE_FIELDS
                flow=dict(helpers=[int(n) for n in re.findall(r"(?m)^HELP \S+ STEP=(\d+)",body)],
                    value_helper=sum(l.startswith("VALUE_EVAL ") for l in body.splitlines()),
                    continued=any(l.startswith(("AFTER","DONE ")) for l in body.splitlines()))
            value=dict(zip(fields,map(int,observations[0]),strict=True)) if observations else None
            assert len(observations)<=1 and [value,flow]==[v["metrics"],v["flow"]], (cid,side)
            if side=="native":
                assert f'{row["filename"]}の{row["target_line"]}行目でエラー' in body
            if side=="candidate_3_1":
                err,=[p for n,p in checked.items() if n.endswith("/candidate_3_1.stderr.txt")]
                assert v["exit_code"]==1 and f'{row["filename"]}:{row["target_line"]}: E_'.encode() in err
            observed[side]=[value,flow]
        assert observed["native"]==observed["candidate_3_1"]
        count+=observed["public_3_0"]!=observed["native"]
    assert len(cases)==9 and count==6
    return {"cases_verified":len(cases),"public_3_0_observable_differences":count,"unique_members":len(members)}


if __name__=="__main__":
    print(json.dumps(verify()))
