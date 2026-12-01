"""Verify saved argument-fault evidence from an extracted survey archive."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIELDS = ("linecount_delta", "length", "equals", "search_index", "pop_length", "pop_is_empty",
          "argument_count", "argument_order", "destinations_preserved")
MARKER = re.compile(
    r"^(?:SLICE121|CFG121) LC=(-?\d+) LEN=(\d+) EQ=([01]) FIND=(-?\d+) POP=(\d+) PE=([01]) "
    r"A=(\d+) B=(\d+) KEPT=([01])\s*$", re.M
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    cases = json.loads((HERE / "index.json").read_bytes())["cases"]
    require(len(cases) == 28, "Expected 28 case records")
    matches = {"public_3_0": 0, "candidate_3_1": 0}
    seen = set()
    for cid, record in cases.items():
        files = {}
        for ref in record["files"]:
            path = (ROOT / ref["path"]).resolve()
            require(path.is_relative_to(HERE / cid) and path not in seen, f"{cid}: unexpected evidence path")
            data = path.read_bytes()
            require(len(data) == ref["size"] and sha256(data).hexdigest() == ref["sha256"], f"{cid}: invalid {path.name}")
            files[path.name] = data
            seen.add(path)
        metrics = {}
        for side, observation in record["observations"].items():
            native = side == "native"
            log = files["native.log"].decode("utf-16") if native else files[side + ".stdout.txt"].decode("utf-8")
            values = MARKER.findall(log)
            require(len(values) == 1, f"{cid}: missing or ambiguous measurement on {side}")
            measured = dict(zip(FIELDS, map(int, values[0]), strict=True))
            require(measured == observation["metrics"], f"{cid}: marker differs on {side}")
            filename, line = record["fixture"], record["target_line"]
            if native:
                require(f"{filename}の{line}行目でエラー" in log, f"{cid}: native stop missing")
            else:
                stderr = files[side + ".stderr.txt"].decode("utf-8")
                require(f"{filename}:{line}" in stderr and observation["exit_code"] == 1, f"{cid}: CLI stop missing")
            if cid.startswith("SUBSTRING"):
                failed = int(cid[-1])
                order = [int(s) for s in re.findall(r"^ARG([123]) COUNT=", log, re.M)]
                valid_flow = order == list(range(1, failed + 1)) and f"AFTER {cid}" not in log
            else:
                helper = [line for line in log.splitlines() if line.startswith("HELPER COUNT=")]
                valid_flow = helper == ["HELPER COUNT=1 ORDER=1 I=777 S=[SENTINEL]"]
                valid_flow = valid_flow and "AFTER TARGET" not in log and "EFFECT COUNT=" not in log
            require(valid_flow and observation["target_continuation_reached"] is False, f"{cid}: invalid continuation on {side}")
            metrics[side] = measured
        require(set(metrics) == {"native", "public_3_0", "candidate_3_1"}, f"{cid}: missing engine")
        for side in matches:
            matches[side] += metrics[side] == metrics["native"]
    return {"cases_verified": len(cases), "unique_files_verified": len(seen), "matches_native": matches}


if __name__ == "__main__":
    print(json.dumps(verify()))
