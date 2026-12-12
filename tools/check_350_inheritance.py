"""Read-only P0 baseline check. No engine execution or change of observations."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "evidence/native-v24/main-review06"
VERSION = ROOT / "evidence/version-comparison-3.2.0"


def read(path):
    return json.loads(path.read_bytes())


def read_pin(ref):
    path = ROOT / ref["path"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == ref["sha256"], path
    return path


def ids(values):
    seq = sorted(values)
    assert len(seq) == len(set(seq))
    digest = hashlib.sha256(("\n".join(seq) + "\n").encode()).hexdigest()
    return {"count": len(seq), "ids_sha256": digest}


def rows(name):
    return [json.loads(line) for line in (ROOT / name).read_bytes().splitlines()]


def check():
    summary = {}
    for name, key, expected in (
        ("targets", lambda r: r["k"] + "/" + r["n"], 694),
        ("requirements", lambda r: r["requirement"]["i"], 3359),
        ("cases", lambda r: r["case_id"], 2898),
        ("syntax", lambda r: r["id"], 114),
        ("supplemental-modes", lambda r: r["id"], 83),
    ):
        summary[name] = ids(map(key, rows(f"cases/{name}.jsonl")))
        assert summary[name]["count"] == expected
    main = {r["case_id"] for r in rows("cases/cases.jsonl")}
    old = rows(VERSION / "fixture-readback/readback.jsonl")
    fixed = [r for r in old if r["status"] not in ("target_site_readback", "case_label_readback")]
    summary["historical_222"] = ids(r["case_id"] for r in fixed)
    assert len(old) == 391 and len(fixed) == 222
    assert sum(r["status"] == "historical_boundary_retained" for r in fixed) == 84
    assert {r["case_id"] for r in fixed} <= main
    ref = read(NATIVE / "summary.json")
    assert ref["native_sha256"] == "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
    detail = rows(read_pin(ref["cases"]))
    by_case = {r["id"]: r for r in detail}
    summary["followup_684"] = ids(r["id"] for r in detail)
    assert len(detail) == 684 and set(by_case) <= main
    summary["overlap"] = len({r["case_id"] for r in fixed} & by_case.keys())
    outcomes = Counter(r["result"] for r in detail)
    assert outcomes == ref["outcomes"] and outcomes["environment_difference"] == 10
    summary["followup_outcomes"] = outcomes
    replay = ref["recomparison"]["archive"]
    with zipfile.ZipFile(read_pin(replay)) as z:
        for os_name in ("linux", "windows"):
            name = os_name + "/cases.jsonl"
            raw = z.read(name)
            assert hashlib.sha256(raw).hexdigest() == replay["members"][name]
            result = [json.loads(line) for line in raw.splitlines()]
            assert len(result) == len(main) and {r["id"] for r in result} == main
            terminal = Counter(r["outcome"] for r in result)
            assert terminal == {"matched_scoped": 2544, "unverified": 354}
            pending = {r["id"] for r in result if r["outcome"] == "unverified"}
            assert pending <= by_case.keys()
            assert all(by_case[r["id"]]["current_replay"][os_name] == r["outcome"]
                       for r in result if r["id"] in by_case)
            summary[os_name] = {"terminal": terminal, "alternate_evidence": ids(pending)}
    # Product-specific regression stays distinct from native expectations.
    formal = read(read_pin(read(VERSION / "review06-latest-formal.json")))
    with zipfile.ZipFile(read_pin(formal["official_archive"])) as z:
        for os_name, passed in (("linux", 4263), ("windows", 4279)):
            results = json.loads(z.read(os_name + ".json"))["results"]
            counts = Counter(v["outcome"] for v in results.values())
            assert len(results) == 4290
            assert counts == Counter(formal["formal_results"][os_name])
            assert counts == {"PASS": passed, "SKIP": 4290 - passed}
            summary[os_name]["product_ids"] = ids(results)
    assert summary["linux"]["product_ids"] == summary["windows"]["product_ids"]
    return summary


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use normal Python without -O")
    print(json.dumps(check(), indent=2))
