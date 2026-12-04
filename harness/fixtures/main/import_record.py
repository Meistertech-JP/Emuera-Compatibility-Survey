"""One-time import from the published comparison. Normal playback reads only playlist.zip."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "evidence/version-comparison-3.2.0"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def json_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def collect():
    cases = json_rows(SOURCE / "cases.jsonl")
    catalog = {r["case_id"]:r for r in json_rows(ROOT / "cases/cases.jsonl")}
    coverage = {r["case_id"]:r["evidence_level"] for r in json_rows(SOURCE / "coverage.jsonl")}
    summary = json.loads((SOURCE / "summary.json").read_bytes())
    case_map = {}
    for row in cases:
        cid = row["case_id"]
        if cid in case_map or catalog[cid]["historical_verdict"] != row["historical_verdict"]:
            raise ValueError(f"Invalid case identity {cid}")
        case_map[cid] = {**{k:row[k] for k in ("historical_verdict","observation_basis","conditions","controls")},
                         "archived_evidence_level":coverage[cid]}
    if len(cases) != 2898 or case_map.keys() != catalog.keys():
        raise ValueError("Incomplete case register")
    contents = {}
    @lru_cache(None)
    def fixture(path, pin):
        p=(ROOT/path).resolve(strict=True)
        if not p.is_relative_to(ROOT):
            raise ValueError(f"Invalid fixture source {path}")
        raw=p.read_bytes()
        if digest(raw)!=pin:
            raise ValueError(f"Invalid fixture SHA-256 {path}")
        contents["inputs/"+pin]=raw

    archive=SOURCE/"executions.zip"
    with zipfile.ZipFile(archive) as z:
        if len(z.namelist())!=len(set(z.namelist())):
            raise ValueError("Duplicate source ZIP member")
        recipes=json.loads(z.read("recipes.json"))
        for key, rec in recipes.items():
            names={}
            for name, ref in rec["files"].items():
                fixture(ref["path"],ref["sha256"])
                names[name]=ref["sha256"]
            rec["files"]=names
        baseline={}
        for pair in map(json.loads,z.open("pairs.jsonl")):
            key=pair["run_key"]
            if key in baseline:
                raise ValueError(f"Duplicate run {key}")
            result=dict(pair["results"]["3.1.0"])
            del result["elapsed_s"]
            baseline[key]=result
            for ref in [*result["streams"].values(),*result["written"].values()]:
                member="baseline/"+ref["sha256"]
                if member not in contents:
                    raw=z.read("bytes/"+ref["sha256"])
                    if len(raw)!=ref["bytes"] or digest(raw)!=ref["sha256"]:
                        raise ValueError(member)
                    contents[member]=raw
        if baseline.keys()!=recipes.keys():
            raise ValueError("Missing baseline observations")
    plan=dict(format=1, cases=case_map, recipes=recipes, baseline=baseline,
              baseline_version="3.1.0",baseline_sha256=summary["engines_sha256"]["3.1.0"],
              source_archive_sha256=digest(archive.read_bytes()),
              variation=json.loads((SOURCE/"time-and-rng.json").read_bytes()))
    contents["plan.json"]=canonical(plan)
    return contents


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_zip",type=Path)
    output=parser.parse_args().new_zip
    contents=collect()
    with zipfile.ZipFile(output,"x") as z:
        for name,raw in sorted(contents.items()):
            info=zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644 << 16
            z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(f"{output.name} {digest(output.read_bytes())} ({len(contents)} members)")


if __name__=="__main__":
    main()
