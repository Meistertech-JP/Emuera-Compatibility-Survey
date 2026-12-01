"""Verify or show the shared-run receipt from the relocated survey source tree."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from collections import Counter


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(pin, file):
    raw = (HERE / file).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"SHA-256 mismatch: {file}")
    return json.loads(raw)


def lookup(value, pointer):
    for token in pointer.split("/")[1:]:
        value = value[int(token)] if isinstance(value, list) else value[token.replace("~1", "/").replace("~0", "~")]
    return value


def verify(index):
    published = json.loads((ROOT / "results/SURVEY_CASE_EVIDENCE_MAP.json").read_bytes())
    shared = {r["case_id"]: r["verdict"] for r in published["cases"]
              if r["recovered_evidence"]["inputs"]["shared_inputs"]
              and not r["recovered_evidence"]["inputs"]["case_linked_evidence"]}
    if set(shared) != index["cases"].keys() or len(shared) != index["case_count"]:
        raise ValueError("Shared case set changed")
    book = {file: read(pin, file) for file, pin in index["receipt_files"].items()}
    counts = Counter()
    for case, ref in index["cases"].items():
        record = lookup(book[ref["file"]], ref["pointer"])
        verdict = record.get("historical_verdict") or record["verdict"]
        if verdict != ref["verdict"] or verdict != shared[case] or ref["file_sha256"] != index["receipt_files"][ref["file"]]:
            raise ValueError(f"Case or verdict mismatch: {case}")
        if ref["file"] == "grouped-launch-index.json":
            run = ref["replay_ref"]
            replay = lookup(book[run["file"]], run["pointer"])
            expected = "exact_replay" if ref["source_scope"] == "recorded_input_identity_and_raw_replay" else "receipt_has_no_input_pins"
            if replay != expected or run["file_sha256"] != index["receipt_files"][run["file"]]:
                raise ValueError(f"Replay linkage mismatch: {case}")
        if "new_observation" in ref:
            obs = ref["new_observation"]
            fresh = lookup(book[obs["file"]], obs["pointer"])
            if (fresh["historical_verdict"] != verdict or not fresh["candidate_lines_match"]
                    or obs["file_sha256"] != index["receipt_files"][obs["file"]]
                    or ref["source_scope"] != "archived_invocation_without_input_hashes"):
                raise ValueError(f"CLI reobservation mismatch: {case}")
        counts[ref["source_scope"]] += 1
    if counts != index["counts"]:
        raise ValueError("Evidence counts changed")
    return book


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case")
    args = p.parse_args()
    index = json.loads((HERE / "index.json").read_bytes())
    book = verify(index)
    if args.case:
        ref = index["cases"][args.case]
        data = {"case_id": args.case, **ref, "receipt": lookup(book[ref["file"]], ref["pointer"])}
        if "new_observation" in ref:
            obs = ref["new_observation"]
            data["new_observation_record"] = lookup(book[obs["file"]], obs["pointer"])
    else:
        data = {"cases": len(index["cases"]), "verified_receipts": len(book), "source_scopes": index["counts"]}
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
