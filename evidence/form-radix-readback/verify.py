"""Check dynamic-call and radix observations in a clean extracted survey."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MARKER = re.compile(r"(?m)^RADIX121 LC=(-?\d+) LEN=(\d+) EQ=([01]) FIND=(-?\d+) POP=(\d+) PE=([01]) A=(\d+) B=(\d+) KEPT=([01])\s*$")
FIELDS = ("linecount_delta", "length", "equals", "search_index", "pop_length", "pop_is_empty",
          "argument_count", "argument_order", "destinations_preserved")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    counts = Counter()
    cases = json.loads((HERE/"index.json").read_bytes())["cases"]
    checked = set()
    for cid, row in cases.items():
        assets = {}
        for ref in row["files"]:
            path = (ROOT / ref["path"]).resolve()
            require(path.is_relative_to(ROOT) and ref["path"] not in assets, f"{cid}: invalid path")
            raw = path.read_bytes()
            require(len(raw)==ref["size"] and sha256(raw).hexdigest()==ref["sha256"], f"{cid}: invalid {path.name}")
            assets[ref["path"]] = raw
            checked.add(ref["path"])
        actual = {}
        for side, recording in row["observations"].items():
            raw = assets[recording["output"]]
            native = side == "native"
            output = raw.decode("utf-16" if native else "utf-8-sig")
            if row["family"] == "form":
                value = [part for part in output.splitlines() if re.match(r"^(?:BEFORE_|AFTER_|INSIDE_|B=)",part)]
                require(value == recording["markers"], f"{cid} {side}: order marker differs")
            else:
                metrics, = MARKER.findall(output)
                value = dict(zip(FIELDS,map(int,metrics),strict=True))
                order = [int(m) for m in re.findall(r"(?m)^ARG([12]) COUNT=",output)]
                require(value==recording["metrics"] and order==recording["argument_order"], f"{cid} {side}: radix marker differs")
                require(not re.search(r"(?m)^AFTER CONVERT_",output), f"{cid} {side}: unexpected continuation")
                line = row["target_line"]
                if native:
                    require(f"SLICE_RADIX.ERBの{line}行目でエラー" in output, f"{cid} {side}: wrong stop")
                else:
                    error, = [v for k,v in assets.items() if k.endswith(f"/{side}.stderr.txt")]
                    require(recording["exit_code"]==1 and f"SLICE_RADIX.ERB:{line}".encode() in error, f"{cid} {side}: wrong stop")
            actual[side] = value
        require(actual["native"] == actual["candidate_3_1"], f"{cid}: candidate differs")
        counts[row["family"]] += 1
        if actual["public_3_0"] != actual["native"]:
            counts["public_differs"] += 1
    require(counts["form"]==12 and counts["radix"]==4, "Wrong case membership")
    return {**counts, "unique_files_verified":len(checked)}


if __name__=="__main__":
    print(json.dumps(verify()))
