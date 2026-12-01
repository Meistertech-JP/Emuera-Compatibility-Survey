"""Read back the public migration from two survey archives."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

BASELINE_SHA256 = "ad0eb8fe495aecfcf92574a0522c6a64882b212a5c240cf9ad59346395d33a12"
FIXED_FIELDS = (
    "cases/targets.jsonl", "cases/requirements.jsonl", "cases/cases.jsonl",
    "cases/artifacts.jsonl", "cases/reader-layout.json", "cases/reader-projections.jsonl",
    "compatibility/engines.json", "compatibility/runs.jsonl",
    "results/survey.json", "results/related-case-observations.json",
)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def array(z, name):
    return [json.loads(row) for row in z.read(name).splitlines()]


def members(zipfile):
    return {member.filename: member for member in zipfile.infolist() if not member.is_dir()}


def verify(before, after):
    need(sha256(before.read_bytes()).hexdigest() == BASELINE_SHA256, "starting candidate SHA-256 mismatch")
    with ZipFile(before) as old, ZipFile(after) as new:
        a, b = members(old), members(new)
        need(not a.keys() - b.keys(), f"missing members: {sorted(a.keys()-b.keys())[:8]}")
        evidence = [p for p in a if p.startswith(("evidence/", "vendor/", "archive/", "reference/", "harness/"))]
        for rel in (*FIXED_FIELDS, *evidence):
            need(old.read(rel) == new.read(rel), f"changed preserved member: {rel}")
        changed = sorted(p for p in a.keys() & b.keys() if old.read(p) != new.read(p))
        case_rows = array(new, "cases/cases.jsonl")
        case_ids = {row["case_id"] for row in case_rows}
        verdicts = Counter(row["historical_verdict"] for row in case_rows)
        need(len(case_rows) == len(case_ids) == 2898, "historical case identity changed")
        need(verdicts == {"matched_scoped": 1711, "different_scoped": 1071,
                          "unverified": 99, "blocked": 17}, "historical verdicts changed")
        catalog = json.loads(new.read("results/survey.json"))
        return {
            "before_sha256": BASELINE_SHA256, "after_sha256": sha256(after.read_bytes()).hexdigest(),
            "old_member_count": len(a), "new_member_count": len(b), "missing_members": [],
            "changed_members": changed, "added_members": sorted(b.keys()-a.keys()),
            "exact_preserved_files": len(evidence) + len(FIXED_FIELDS),
            "counts": {
                "targets": len(array(new, "cases/targets.jsonl")),
                "requirements": len(array(new, "cases/requirements.jsonl")),
                "historical_cases": len(case_rows), "historical_verdicts": dict(verdicts),
                "grammar": len(catalog["grammar_cases"]),
                "supplemental": len(catalog["supplemental_items"]),
                "supplemental_modes": len(catalog["supplemental_modes"]),
                "historical_attributed_run_rows": len(array(new, "compatibility/runs.jsonl")),
                "legacy_artifact_rows": len(array(new, "cases/artifacts.jsonl")),
                "case_comparison_tickets": sum(
                    name.startswith("evidence/case-condition-comparisons/cases/") for name in b),
            },
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.baseline, args.candidate), indent=2))


if __name__ == "__main__":
    main()
