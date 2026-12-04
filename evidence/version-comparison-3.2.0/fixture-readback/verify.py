"""Independently check public links, source sites, receipts and exact stream lines."""
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
SURVEY=HERE.parents[2]
VERSIONS=("3.1.0","3.2.0")


def public_path(url):
    path=(HERE/unquote(url.partition("#")[0])).resolve()
    assert path.is_relative_to(SURVEY)
    return path


def rows(path):
    return [json.loads(x) for x in path.read_bytes().splitlines()]


@lru_cache(None)
def file_bytes(path):
    return path.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def line(data,enc,n):
    return data.decode(enc).replace("\r\n","\n").replace("\r","\n").split("\n")[n-1]


def main():
    records=rows(HERE/"readback.jsonl")
    summary=json.loads((HERE/"summary.json").read_bytes())
    for url,pin in summary["input_pins"].items():
        assert sha(file_bytes(public_path(url)))==pin
    coverage=rows(HERE.parent/"coverage.jsonl")
    compare=rows(HERE.parent/"cases.jsonl")
    assert [r["case_id"] for r in records]==[r["case_id"] for r in coverage if r["evidence_level"]=="fixture_observation_only"]
    assert len(records)==len({r["case_id"] for r in records})==summary["evaluated_cases"]
    assert Counter(r["status"] for r in records)==summary["case_counts"]
    with ZipFile(HERE.parent/"executions.zip") as z:
        pairs=list(map(json.loads,z.read("pairs.jsonl").splitlines()))
        recipes=json.loads(z.read("recipes.json"))
        @lru_cache(None)
        def blob(member):
            raw=z.read(member)
            assert member=="bytes/"+sha(raw)
            return raw
        for r in records:
            cid=r["case_id"]
            a=coverage[int(r["coverage"].split("#L")[1])-1]
            b=compare[int(r["comparison_case"].split("#L")[1])-1]
            assert a["case_id"]==b["case_id"]==cid and a["run_keys"]==r["run_keys"]
            assert b["historical_verdict"]==r["historical_verdict"]
            historic=json.loads(file_bytes(public_path(r["historical_register"])).splitlines()[int(r["historical_register"].split("#L")[1])-1])
            assert historic["case_id"]==cid
            assert bool(r["observations"])==(r["status"] in ("case_label_readback","target_site_readback"))
            for o in r["observations"]:
                assert r["historical_verdict"]=="matched_scoped" and not cid.startswith("OPCONT262_")
                assert o["run_key"] in a["run_keys"]
                recipe=recipes[o["run_key"]]
                source_ref=recipe["files"][o["fixture_path"]]
                assert public_path(o["source"])==(SURVEY/source_ref["path"]).resolve()
                raw=file_bytes(public_path(o["source"]))
                assert sha(raw)==source_ref["sha256"]==o["source_sha256"]
                assert line(raw,o["source_encoding"],o["print_line"]).strip()==o["print_statement"]
                if r["status"]=="target_site_readback":
                    assert b["targets"]==r["targets"] and len(r["targets"])==1
                    assert line(raw,o["source_encoding"],o["target_line"]).strip()==o["target_statement"]
                else:
                    assert "target_line" not in o and o["binding"]=="case_record_label"
                for ctx in o["context"]:
                    assert line(raw,o["source_encoding"],ctx["line"]).strip()==ctx["code"]
                if "case_marker_reference" in o:
                    ref=o["case_marker_reference"]
                    value=json.loads(file_bytes(public_path(ref["path"])))
                    for segment in ref["pointer"][1:].split("/"):
                        key=segment.replace("~1","/").replace("~0","~")
                        value=value[int(key)] if isinstance(value,list) else value[key]
                    assert isinstance(value,str)
                assert public_path(o["archive"])==HERE.parent/"executions.zip" and o["pair_member"]=="pairs.jsonl"
                pair=pairs[o["pair_line"]-1]
                assert pair["run_key"]==o["run_key"]
                for v in VERSIONS:
                    side=pair["results"][v]
                    loc=o["versions"][v]
                    ref=(side["streams"] if o["channel"]=="stdout" else side["written"])[o["channel"]]
                    assert loc["member"]=="bytes/"+ref["sha256"] and side["exit"]==loc["exit"]
                    raw=blob(loc["member"])
                    assert ref["bytes"]==len(raw) and line(raw,loc["encoding"],loc["line"])==o["text"]
        groups=json.loads((HERE/"opcont-boundaries.json").read_bytes())
        assert {cid for g in groups for cid in g["assigned_cases"]}=={r["case_id"] for r in records if r["case_id"].startswith("OPCONT262_")}
        for g in groups:
            pair=pairs[g["pair_line"]-1]
            assert pair["run_key"]==g["run_key"]
            for v,d in g["versions"].items():
                for channel in ("stdout","stderr"):
                    raw=blob(d[channel]["member"])
                    assert d[channel]["member"]=="bytes/"+pair["results"][v]["streams"][channel]["sha256"]
                    points=d[channel].get("numbered_checkpoints",[d[channel]])
                    for x in points:
                        assert line(raw,d[channel]["encoding"],x["line"])==x["text"]
                assert line(file_bytes(public_path(g["source"])),g["source_encoding"],d["source_line"])==d["source_statement"]
    print("Verified",len(records),"cases and",sum(len(r["observations"]) for r in records),"two-version stream observations")


if __name__=="__main__":
    main()

