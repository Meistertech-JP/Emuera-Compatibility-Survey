"""Read back a portable index of saved case observations and priority comparisons."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys

GROUP = "evidence/saved-comparisons-486"
INDEX = GROUP + "/index.json"


def digest(raw):
    return sha256(raw).hexdigest()


def pointer(document, address):
    if not address.startswith("/"):
        raise ValueError(address)
    for segment in address[1:].split("/"):
        key = segment.replace("~1", "/").replace("~0", "~")
        document = document[int(key)] if isinstance(document, list) else document[key]
    return document


def verify(read):
    reviewed = set()

    @lru_cache(maxsize=None)
    def bytes_at(name):
        member = PurePosixPath(name)
        if not member.parts or member.is_absolute() or ".." in member.parts or "\\" in name or ":" in name:
            raise ValueError(name)
        return read(name)

    @lru_cache(maxsize=None)
    def hash_at(name):
        return digest(bytes_at(name))

    @lru_cache(maxsize=None)
    def doc_at(name):
        return json.loads(bytes_at(name))

    def checked(ref):
        name = ref["path"]
        if hash_at(name) != ref["sha256"] or len(bytes_at(name)) != ref["bytes"]:
            raise ValueError(f"Evidence integrity: {name}")
        reviewed.add(name)
        return pointer(doc_at(name), ref["pointer"]) if "pointer" in ref else None

    data = doc_at(INDEX)
    counters = Counter()
    scenarios = doc_at("results/survey.json")
    for cid, row in data["cases"].items():
        scenario = pointer(scenarios, row["scenario_pointer"])
        if scenario["case_id"] != cid or scenario["scenario_verdict"] != row["historical_verdict"]:
            raise ValueError(cid)
        counters["saved_cases"] += 1
        assets = row["archived_assets"]
        for refs in assets.values():
            for ref in refs:
                checked(ref)
        if assets.get("Emuera") and assets.get("PyEmuera"):
            counters["both_output_reference_sides"] += 1
        linked_sides = sum(any(ref["assignment"] == "case_linked_output" for ref in assets[engine])
                           for engine in ("Emuera", "PyEmuera"))
        label = ("no_case_linked_output_sides", "one_case_linked_output_side",
                 "both_case_linked_output_sides")[linked_sides]
        counters[label] += 1
        if row["saved_observation"]:
            obs = checked(row["saved_observation"])
            if obs["id"] != cid or obs["verdict"] != row["historical_verdict"]:
                raise ValueError(cid)
            counters["saved_observation_entries"] += 1
        priority = row.get("priority_difference")
        if priority:
            comparison = checked(priority["comparison"])
            if (not comparison or row["historical_verdict"] != "different_scoped"
                    or (comparison.get("historical_verdict", row["historical_verdict"])
                        != row["historical_verdict"])):
                raise ValueError(cid)
            for ref in priority["related_records"]:
                if checked(ref) is None:
                    raise ValueError(cid)
            counters["priority_differences"] += 1
    if counters["saved_cases"] != 486 or counters["priority_differences"] != 182:
        raise ValueError("Unexpected case population")
    if dict(counters) != data["counts"]:
        raise ValueError("Coverage counts differ from the index")
    return {**counters, "assets_rehashed": len(reviewed)}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]

    def read(name):
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError(name)
        return path.read_bytes()

    print(json.dumps(verify(read), indent=2))
