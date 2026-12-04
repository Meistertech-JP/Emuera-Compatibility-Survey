"""Verify every published marker against its historical source and both CLI archives."""
import argparse
from collections import Counter
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
import zipfile

VERSIONS = ("3.1.0", "3.2.0")
CATEGORIES = {"case_comparison","supplemental","catalog_output","catalog_output_json"}


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pointer(obj, path):
    if path:
        require(path.startswith("/"), path)
        for part in path[1:].split("/"):
            key = part.replace("~1", "/").replace("~0", "~")
            obj = obj[int(key)] if isinstance(obj,list) else obj[key]
    return obj


def line_at(text, number):
    lines = text.replace("\r\n","\n").replace("\r","\n").split("\n")
    require(type(number) is int and 1 <= number <= len(lines), f"line {number}")
    return lines[number-1]


def verify(root):
    root = root.resolve(strict=True)
    pack = Path(__file__).resolve().parent
    comparison = root/"evidence/version-comparison-3.2.0"
    manifest = json.loads((pack/"manifest.json").read_bytes())
    def packaged(name):
        raw = (pack/name).read_bytes()
        require(sha(raw)==manifest["files_sha256"][name],name)
        return gzip.decompress(raw)
    cohort = json.loads(packaged("cohort.json.gz"))
    raw = packaged("extra-markers.jsonl.gz")
    require(sha(raw)==manifest["jsonl_sha256"],"uncompressed markers")
    catalog = {x["case_id"]:x for x in map(json.loads,(root/"cases/cases.jsonl").open("rb"))}
    arts = {x["id"]:x for x in map(json.loads,(root/"cases/artifacts.jsonl").open("rb"))}
    current = {x["case_id"]:x for x in map(json.loads,(comparison/"cases.jsonl").open("rb"))}
    require(len(cohort)==manifest["counts"]["cohort_ids"],"cohort size")
    for cid, keys in cohort.items():
        require(set(keys)=={r["run_key"] for r in current[cid]["conditions"]},f"assigned keys {cid}")
    require(json.loads((comparison/"summary.json").read_bytes())["engines_sha256"]==manifest["engines_sha256"],"engine identity")
    @lru_cache(None)
    def historical(path):
        p = (root/path).resolve(strict=True)
        require(p.is_relative_to(root) and not p.is_relative_to(comparison),path)
        blob=p.read_bytes()
        require(sha(blob)==manifest["source_sha256"][path],path)
        return blob
    @lru_cache(None)
    def hist_json(path):
        return json.loads(historical(path))
    @lru_cache(None)
    def hist_text(path,enc):
        return historical(path).decode(enc)
    with zipfile.ZipFile(comparison/"executions.zip") as archive:
        pair_bytes = archive.read("pairs.jsonl")
        require(sha(pair_bytes)==manifest["pairs_jsonl_sha256"],"execution receipts")
        pairs = {x["run_key"]:x for x in map(json.loads,pair_bytes.splitlines())}
        @lru_cache(None)
        def stream(digest,size,enc):
            blob=archive.read("bytes/"+digest)
            require(len(blob)==size and sha(blob)==digest,digest)
            return blob.decode(enc)
        ids=set()
        id_keys=set()
        output_ids=set()
        count=0
        reasons=Counter()
        for row in map(json.loads,raw.splitlines()):
            cid, k = row["case_id"], row["run_key"]
            require(k in cohort[cid] and (cid,k) not in id_keys,cid)
            require(pairs[k]["pair_status"]!="not_completed",k)
            id_keys.add((cid,k))
            ids.add(cid)
            texts=row["markers"]
            require(texts and texts==[m["line"] for m in row["matches"]] and len(set(texts))==len(texts),cid)
            for m in row["matches"]:
                text,path,src=m["line"],m["source_path"],m["source_kind"]
                proof=f"{cid} {k} {path} {m['source_pointer']}"
                require(src in CATEGORIES,proof)
                if src=="case_comparison":
                    require(path==f"evidence/case-condition-comparisons/cases/{cid}.json" and hist_json(path)["case_id"]==cid,proof)
                else:
                    ref=pointer(catalog[cid],m["catalog_pointer"])
                    if src=="supplemental":
                        require((ref.get("record_path") or ref["path"])==path,proof)
                        rel=ref.get("record_pointer",ref.get("pointer","")) or ""
                        require(not rel or m["source_pointer"]==rel or m["source_pointer"].startswith(rel+"/"),proof)
                    else:
                        require(arts[ref]["path"]==path and arts[ref]["sha256"]==manifest["source_sha256"][path],proof)
                original=(hist_text(path,m["source_encoding"]) if src=="catalog_output"
                          else pointer(hist_json(path),m["source_pointer"]))
                require(line_at(original,m["source_line"])==text,proof)
                channel_sets=[]
                for version in VERSIONS:
                    result=pairs[k]["results"][version]
                    channels=set()
                    for hit in m["hits"][version]:
                        name=hit["channel"]
                        require(name in ("stdout","stderr",".pyemuera/logs/emuera.log"),proof)
                        ref=(result["written"] if name.startswith(".") else result["streams"])[name]
                        require(ref["sha256"]==hit["sha256"],proof)
                        require(line_at(stream(ref["sha256"],ref["bytes"],hit["encoding"]),hit["line_number"])==text,proof)
                        channels.add(name)
                    require(channels,proof)
                    channel_sets.append(channels)
                require(bool(channel_sets[0] & channel_sets[1]),proof+" common channel")
                count+=1
                reasons[m["reason"]]+=1
                if m["observation_type"]=="observed_output":
                    output_ids.add(cid)
    result=dict(cohort_ids=len(cohort),matched_ids=len(ids),unmatched_ids=len(cohort.keys()-ids),
                case_run_pairs=len(id_keys),matched_lines=count,diagnostic_or_before_only_ids=len(ids-output_ids))
    require(result==manifest["counts"],"published totals")
    require(dict(reasons)==manifest["reasons"],"attribution totals")
    print(json.dumps(result,sort_keys=True))
    print("Verified historical sources and both archived CLI receipts.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey",nargs="?",type=Path,default=Path(__file__).resolve().parents[3])
    verify(parser.parse_args().survey)
