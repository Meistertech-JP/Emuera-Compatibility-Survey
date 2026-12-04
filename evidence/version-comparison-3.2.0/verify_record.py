"""Validate archived run bytes and case membership; optionally show a single case."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def rows(data):
    return [json.loads(line) for line in data.splitlines() if line]

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def main(case_id=None, show_output=False):
    cases = rows((HERE / "cases.jsonl").read_bytes())
    master = rows((ROOT / "cases/cases.jsonl").read_bytes())
    population = {r["case_id"]: (r["targets"], r["historical_verdict"]) for r in master}
    assert len(cases) == len(population) == len({r["case_id"] for r in cases}) == 2898
    assert all(population[r["case_id"]] == (r["targets"], r["historical_verdict"]) for r in cases)
    counts = json.loads((HERE / "summary.json").read_bytes())
    with ZipFile(HERE / "executions.zip") as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(set(archive.namelist()))
        recipes = json.loads(archive.read("recipes.json"))
        receipts = rows(archive.read("pairs.jsonl"))
        runs = {r["run_key"]: r for r in receipts}
        base = {c["run_key"] for r in cases for c in r["conditions"]}
        controls = {c["run_key"] for r in cases for c in r["controls"]}
        assert set(runs) == set(recipes) == base | controls
        assert len(receipts) == len(runs)
        assert len(base) == counts["original_pairs"]
        assert len(controls - base) == counts["control_pairs"]
        required = {}
        for r in receipts:
            assert set(r["results"]) == set(counts["engines_sha256"])
            for side in r["results"].values():
                for ref in list(side["streams"].values()) + list(side["written"].values()):
                    required[ref["sha256"]] = ref["bytes"]
        assert set(archive.namelist()) == {"pairs.jsonl","recipes.json"} | {"bytes/"+h for h in required}
        for h,n in required.items():
            raw=archive.read("bytes/"+h)
            assert len(raw)==n and digest(raw)==h
        fixtures={}
        for key,recipe in recipes.items():
            ident={"fixture":{k.casefold():v["sha256"] for k,v in recipe["files"].items()},"args":recipe["arguments"],
                   "stdin_hex":recipe["stdin_hex"],"python_flags":recipe["python_flags"],"empty_dirs":recipe["empty_dirs"]}
            if recipe.get("clock_control"):ident["clock_control"]=True
            assert digest(json.dumps(ident,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode())==key
            for ref in recipe["files"].values():
                rel=ref["path"]
                p=(ROOT/rel).resolve()
                assert p.is_relative_to(ROOT) and p.is_file()
                if rel not in fixtures:fixtures[rel]=digest(p.read_bytes())
                assert fixtures[rel]==ref["sha256"]
        if case_id:
            case=next((r for r in cases if r["case_id"]==case_id),None)
            if not case:raise SystemExit("Unknown case ID")
            print(json.dumps(case,ensure_ascii=False,indent=2))
            for k in dict.fromkeys(c["run_key"] for c in case["conditions"]+case["controls"]):
                print(json.dumps(runs[k],ensure_ascii=False))
                if show_output:
                    for side,obs in runs[k]["results"].items():
                        for stream,ref in obs["streams"].items():
                            b=archive.read("bytes/"+ref["sha256"])
                            for enc in ("utf-8-sig","cp932"):
                                try:
                                    text=b.decode(enc)
                                    break
                                except UnicodeError:
                                    text=b.hex()
                            print(side,stream,text)
        print(f"Verified {len(cases)} cases, {len(runs)} paired conditions, {len(required)} archived byte streams and {len(fixtures)} source files.")
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id",nargs="?")
    parser.add_argument("--output",action="store_true")
    opts=parser.parse_args()
    main(opts.case_id,opts.output)
