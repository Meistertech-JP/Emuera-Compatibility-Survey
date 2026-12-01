"""Check the archived range fixtures and the original error boundaries."""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIELDS = ("linecount_delta","length","equals","search_index","pop_length","result_preserved","chara_count","data")
PATTERN = re.compile(r"(?m)^RANGE121 LC=(-?\d+) LEN=(\d+) EQ=([01]) FIND=(-?\d+) POP=(\d+) KEEP=([01]) CH=(\d+) DATA=([0-9,]+)\s*$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    cases = json.loads((HERE/"index.json").read_bytes())["cases"]
    matches = {}
    archived = runpy.run_path(str(HERE/"archived_basis.py"))["collect"](ROOT)
    assert archived == {k:v for k,v in cases.items() if v["family"]=="archived-basis"}
    verified = set()
    for case,record in cases.items():
        if record["family"] == "archived-basis":
            continue
        cache = {}
        for ref in record["files"]:
            path = (ROOT/ref["path"]).resolve()
            require(path.is_relative_to(HERE/case) and ref["path"] not in cache,f"{case}: invalid member path")
            raw = path.read_bytes()
            require(len(raw)==ref["size"] and sha256(raw).hexdigest()==ref["sha256"],f"{case}: invalid {path.name}")
            cache[ref["path"]] = raw
            verified.add(ref["path"])
        actual = {}
        for side,row in record["observations"].items():
            native = side=="native"
            log = cache[row["output"]].decode("utf-16" if native else "utf-8-sig")
            marker, = PATTERN.findall(log)
            observed = dict(zip(FIELDS,[*(int(v) for v in marker[:-1]),[int(v) for v in marker[-1].split(",")]], strict=True))
            require(observed==row["metrics"], f"{case} {side}: marker mismatch")
            require(not any(s.startswith(("TARGET_AFTER ","DONE ")) for s in log.splitlines()),f"{case} {side}: unexpected continuation")
            target_line=record["target_line"]
            if native:
                require(f"INRANGEFOLLOWUP.ERBの{target_line}行目でエラー" in log,f"{case} native: wrong stop")
            else:
                err,=[v for n,v in cache.items() if n.endswith(f"/{side}.stderr.txt")]
                require(row["exit_code"]==1 and f"INRANGEFOLLOWUP.ERB:{target_line}".encode() in err,f"{case} {side}: wrong stop")
            actual[side]=observed
        require(actual["native"]==actual["candidate_3_1"]==actual["public_3_0"],f"{case}: mismatched metrics")
        matches[case] = actual["native"]
    require(len(matches)==8 and len(verified)==60,"Wrong case or asset count")
    return {"cases_verified":len(matches),"members_verified":len(verified),"archived_basis_verified":len(archived)}


if __name__=="__main__":
    print(json.dumps(verify()))
