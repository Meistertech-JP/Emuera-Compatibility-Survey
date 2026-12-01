"""Qualify which Native observations are reproduced by the 42 candidate runs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

ERROR_BODY = "エラー内容："
FAULT = re.compile(r"^([A-Z0-9]+\.ERB)の(\d+)行目でエラーが発生しました:Emuera1824\+v24$")
CLI_FAULT = re.compile(r"^ERB/([^:]+):(\d+): (E_[A-Z_]+): (.*)$")


def compare(case, rec):
    native = rec["original_native_history"]
    result = rec["candidate_streams"]
    cli = result["stdout"]
    if not all(rec["public_replay_checks"].values()):
        raise ValueError(f"Public raw reproduction incomplete: {case}")
    native_faults = [(i,m) for i,s in enumerate(native) if (m := FAULT.fullmatch(s))]
    if native_faults:
        [(i, origin)] = native_faults
        [body] = [s[len(ERROR_BODY):] for s in native[i:] if s.startswith(ERROR_BODY)]
        [candidate] = [m for s in result["stderr"] if (m := CLI_FAULT.fullmatch(s))]
        if rec["candidate_returncode"] != 1 or cli != native[:i] or candidate.groups()[:2] != origin.groups() or candidate[4] != body:
            raise ValueError(f"Native fault scope mismatch: {case}")
        return {"case_kind": "runtime_diagnostic", "native_prefix": native[:i],
                "native_error_file": origin[1], "native_error_line": int(origin[2]),
                "native_diagnostic_body": body, "candidate_error_code": candidate[3]}
    if rec["candidate_returncode"] != 0 or cli[:len(native)] != native:
        raise ValueError(f"Native normal observation prefix mismatch: {case}")
    tail = cli[len(native):]
    if len(tail) != 3 or "emuera.log" not in tail[0] or tail[-2:] != ["DONE", "> 0"]:
        raise ValueError(f"Expected harness-only continuation: {case}")
    return {"case_kind": "normal_archived_history_prefix", "native_prefix": native,
            "candidate_terminal_completion": tail[-2:]}


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("out",type=Path)
    a = p.parse_args()
    raw = a.input.read_bytes()
    doc = json.loads(raw)
    cases = {case: compare(case,rec) for case,rec in doc["cases"].items()}
    counts = dict(Counter(r["case_kind"] for r in cases.values()))
    assert counts == {"runtime_diagnostic":11,"normal_archived_history_prefix":31}
    report = {"source_readback_sha256":sha256(raw).hexdigest(),
              "scope": "Native observation prefix and exact diagnostic body/location for stopped runs; no Native natural-exit inference.",
              "counts": counts, "cases": cases}
    with a.out.open("x",encoding="utf-8") as out:
        json.dump(report,out,ensure_ascii=False,indent=2)
        out.write("\n")
    print(counts,sha256(a.out.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
