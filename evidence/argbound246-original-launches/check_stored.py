"""Check the packaged ARGBOUND246 original log and input bindings."""
from hashlib import sha256
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import json
import re
import sys

INDEX="evidence/argbound246-original-launches/index.json"
STATE=re.compile(r"^STATE246 A=(-?\d+) B=(-?\d+) R=(-?\d+) N=(-?\d+) F=(-?\d+)$")

def digest(data):
    return sha256(data).hexdigest()

def state(raw,encoding):
    lines=raw.decode(encoding).splitlines()
    found=[list(map(int,m.groups())) for text in lines if (m:=STATE.fullmatch(text))]
    assert len(found)<=1
    return found[0] if found else None,"DONE246" in lines

def verify(read):
    data=json.loads(read(INDEX))
    verdicts={row["case_id"]:row["scenario_verdict"] for row in json.loads(read("results/survey.json"))["main_scenarios"]}
    for cid,case in data["cases"].items():
        assert verdicts[cid]==case["historical_verdict"]
        files={}
        for ref in case["files"]:
            raw=read(ref["path"])
            assert len(raw)==ref["bytes"] and digest(raw)==ref["sha256"],ref["path"]
            files[ref["label"]]=raw
        inputs=case["input_hashes_from_original_receipts"]
        assert all(digest(files[name])==sha for name,sha in inputs.items())
        n,done=state(files["Native archive log"],"utf-16")
        p,finish=state(files["public stdout"],"cp932")
        assert done and n==case["native_state"] and p==case["public_state"]
        runs=case["runs"]
        assert all(runs[label]["history_sha256"]==digest(files["Native archive log"])
                   for label in ("native-01","native-02"))
        assert all(runs["public"][f"{stream}_sha256"]==digest(files[f"public {stream}"])
                   for stream in ("stdout","stderr"))
        err=case["public_diagnostic"]
        if err:
            expected=f'ERB/SEARCHBOUND01.ERB:{err["line"]}: {err["code"]}: {err["body"]}'
            assert expected in files["public stderr"].decode("cp932")
            assert p is None and not finish and runs["public"]["exit"]==1
            assert case["historical_verdict"]=="different_scoped"
        else:
            assert p==n and finish and runs["public"]["exit"]==0
            assert case["historical_verdict"]=="matched_scoped"
    counts=Counter(row["historical_verdict"] for row in data["cases"].values())
    assert dict(counts)==data["verdict_counts"]=={"matched_scoped":5,"different_scoped":3}
    return {"cases":len(data["cases"]),"verdicts":dict(counts),"scope":"Archived evidence readback"}

if __name__=="__main__":
    assert __debug__
    with ZipFile(Path(sys.argv[1])) as archive:
        print(json.dumps(verify(archive.read)))

