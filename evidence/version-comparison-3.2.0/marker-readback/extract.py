"""Read case-specific historical observations and the completed comparison ZIP."""
import argparse
import gzip
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import time
import zipfile

VERSIONS = ("3.1.0", "3.2.0")
CHANNELS = ("stdout", "stderr", ".pyemuera/logs/emuera.log")
SEMANTIC = re.compile(r"(marker|selected|observed|outputlog|stdout|stderr|display|transcript|history|(?:^|_)lines?$|comparison_values|native_expected|screen_text|^preview$|^native$|^candidate$|^public$|^release$|^current$|^3\.\d|^values$)",re.I)
METADATA = re.compile(r"(sha256|(?:_|^)path$|^file$|^files$|size|bytes|encoding|role|source|pointer|scope|limit|fixture|verdict|command|argument|options|stdin|expected_sha|exit_code|timestamp|^note|^diagnostic_body$|inputs|explanation|engine|^(checks|targets|controls|conditions_metadata)$)",re.I)
NOISE = re.compile(r"(?:now loading|pyemuera[ :\[]|\[pyemuera|python traceback|traceback \(|[?]: |.*(?:\.ER[HB]:\d+:|ログファイルを.*出力しました|\.ER[HB]の\d+行目|\.pyemuera[/\\]|[A-Z]:\\|File \".*\", line \d+)|ERROR:|WARNING:|SYSTEM_TITLE$|(?:select|press|enter) (?:a |the |any )?(?:key|number|choice)|^[>？?]|^※|^エラーが発生|^ロード中)",re.I)
GENERIC = re.compile(r"(?:(?:before|after|done|begin|end|pass|start|finish|ok|quit|select|return|test|run|input|success|failed|error)(?:[\s_.:-]*\d+)?|(?:result|value|return|count|state|order|flag)\s*[=:]\s*[+-]?\d+|[+-]?[\d\s:,.=+\-/]+|[A-Za-z]:|[0-9a-f]{32,})",re.I)
KEYED = re.compile(r"(marker|selected|observed|comparison_values|native_expected|selected_output|native_values)",re.I)
FORMAT = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def split(text):
    return text.replace("\r\n","\n").replace("\r","\n").split("\n")


def decode(raw):
    if raw.startswith((b"\xff\xfe",b"\xfe\xff")):
        encs = ["utf-16"]
    else:
        encs = ["utf-8-sig","cp932"]
    for enc in encs:
        try:
            text = raw.decode(enc)
        except UnicodeError:
            continue
        if not FORMAT.search(text.replace("\r","").replace("\n","")):
            return split(text),enc
    return [],None


def specific(line):
    clean = line.strip()
    return (4 <= len(clean) <= 450 and not FORMAT.search(clean)
            and any(c.isalpha() for c in clean)
            and not NOISE.match(clean) and not GENERIC.fullmatch(clean)
            and not re.match(r"^at\s+@|^(?:BREAK|CONTINUE|DATALIST|ENDLIST|ENDDATA|ENDSELECT|ENDTRY|ENDIF|RETURN|REPEAT|CASE)(?:\s+[-+]?\d+)?$",clean,re.I)
            and not clean.startswith(("<","http://","https://","evidence/"))
            and not re.fullmatch(r"(?:\[\s*\d+\s*\]\s*)+",clean))


def escape(part):
    return str(part).replace("~","~0").replace("/","~1")


def pointer(obj,path):
    if not path:
        return obj
    if not path.startswith("/"):
        raise KeyError(path)
    for segment in path[1:].split("/"):
        k = segment.replace("~1","/").replace("~0","~")
        obj = obj[int(k)] if isinstance(obj,list) else obj[k]
    return obj


def semantic_strings(obj,cid,ids,ptr="",field="",selected=False):
    if isinstance(obj,dict):
        for k,v in obj.items():
            if k in ids and k != cid or METADATA.search(k):
                continue
            yield from semantic_strings(v,cid,ids,ptr+"/"+escape(k),k,selected or bool(KEYED.search(k)))
    elif isinstance(obj,list):
        for i,v in enumerate(obj):
            if isinstance(v,dict) and v.get("case_id",cid)!=cid:
                continue
            yield from semantic_strings(v,cid,ids,ptr+"/"+str(i),field,selected)
    elif isinstance(obj,str) and SEMANTIC.search(field):
        for i,line in enumerate(split(obj),1):
            if specific(line):
                yield line,ptr,i,selected


def anchor_tokens(cid):
    tokens = {cid}
    for token in re.findall(r"(?<![A-Za-z0-9])(?:[A-Za-z]{1,15}\d+(?:[_-]\d+)*|[A-Za-z]{2,}[_-]\d+)(?![A-Za-z0-9])",cid):
        if len(token)>=3:
            tokens.add(token)
    return {x.upper() for x in tokens}


def main(survey,out,cohort_path=None):
    started = time.perf_counter()
    evidence = survey/"evidence/version-comparison-3.2.0"
    catalog = {r["case_id"]:r for r in map(json.loads,(survey/"cases/cases.jsonl").open("rb"))}
    arts = {r["id"]:r for r in map(json.loads,(survey/"cases/artifacts.jsonl").open("rb"))}
    casepath = evidence/"cases.jsonl"
    casebytes = casepath.read_bytes()
    current = {r["case_id"]:r for r in map(json.loads,casebytes.splitlines())}
    targets = {cid for cid,r in current.items() if r["observation_basis"]=="fixture_observation_only"}
    all_ids = set(catalog)
    keys = {cid:{r["run_key"] for r in c["conditions"]} for cid,c in current.items()}
    if cohort_path is not None:
        frozen=json.loads(gzip.decompress(cohort_path.read_bytes()))
        assert all(set(v)==keys[c] for c,v in frozen.items())
        targets=set(frozen)
    key_owners, token_owners = defaultdict(set),defaultdict(set)
    for cid,ks in keys.items():
        for k in ks:
            key_owners[k].add(cid)
        for token in anchor_tokens(cid):
            token_owners[token].add(cid)
    art_owners, ptr_owners = defaultdict(set),defaultdict(set)
    def locator(x):
        return x.get("record_path") or x.get("path"),x.get("record_pointer",x.get("pointer","")) or ""
    for cid,c in catalog.items():
        for group in c["evidence"]["outputs"].values():
            for aid in group:
                art_owners[arts[aid]["sha256"]].add(cid)
        for ref in c["evidence"]["supplemental_links"]:
            ptr_owners[locator(ref)].add(cid)

    @lru_cache(None)
    def doc(path):
        return json.loads((survey/path).read_bytes())
    @lru_cache(None)
    def asset(path,pin):
        raw = (survey/path).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=pin:
            raise ValueError("Historical asset SHA mismatch "+path)
        return raw

    archive=evidence/"executions.zip"
    with zipfile.ZipFile(archive) as z:
        pairs = {p["run_key"]:p for p in map(json.loads,z.open("pairs.jsonl"))}
        recipes = json.loads(z.read("recipes.json"))
        @lru_cache(None)
        def lines_from_blob(sha,sz):
            raw=z.read("bytes/"+sha)
            assert len(raw)==sz and hashlib.sha256(raw).hexdigest()==sha
            return decode(raw)
        seen, blocks, fixture_owners=defaultdict(set),{},defaultdict(set)
        for k,r in recipes.items():
            sig=tuple(sorted(f["sha256"] for name,f in r["files"].items() if name.lower().endswith(".erb")))
            fixture_owners[sig].update(key_owners[k])
            blocks[k]=sig
        bykey={}
        for k,pair in pairs.items():
            if k not in key_owners or not key_owners[k] or pair["pair_status"]=="not_completed":
                continue
            locs={}
            for version in VERSIONS:
                r=pair["results"][version]
                locs[version]=defaultdict(list)
                for name in CHANNELS:
                    ref=(r["streams"] if name in ("stdout","stderr") else r["written"]).get(name)
                    if not ref:
                        continue
                    lines,enc=lines_from_blob(ref["sha256"],ref["bytes"])
                    for n,line in enumerate(lines,1):
                        if specific(line):
                            locs[version][line].append((name,n,ref["sha256"],enc))
            both=locs[VERSIONS[0]].keys() & locs[VERSIONS[1]].keys()
            for line in both:
                seen[line].add(blocks[k])
            bykey[k]=(both,locs)
        # Record claims from all register IDs, so siblings also constrain admission.
        # Keep only claims for exact whole lines that occurred in both members of
        # at least one of the case's assigned, completed pairs.
        claims=defaultdict(lambda:defaultdict(list))
        owners=defaultdict(set)
        skipped=Counter()
        def save(cid,line,record):
            owners[line].add(cid)
            if cid in targets:
                saved=claims[cid][line]
                if record not in saved:
                    saved.append(record)
        for cid,c in catalog.items():
            wanted=set().union(*(bykey[k][0] for k in keys[cid] if k in bykey))
            if not wanted:
                continue
            def structured(node,path,ptr,direct,kind,catalog_pointer):
                for line,sub,n,selected in semantic_strings(node,cid,all_ids):
                    if line in wanted:
                        save(cid,line,(kind,path,ptr+sub,n,None,bool(direct),bool(selected),catalog_pointer))
            specific_path=f"evidence/case-condition-comparisons/cases/{cid}.json"
            if (survey/specific_path).is_file():
                own=doc(specific_path)
                assert own["case_id"]==cid
                structured(own["observations"],specific_path,"/observations",True,"case_comparison",None)
            for j,ref in enumerate(c["evidence"]["supplemental_links"]):
                path,ptr=locator(ref)
                if not path or path.startswith("evidence/version-comparison-3.2.0/") or not path.endswith(".json") or not (survey/path).is_file():
                    skipped["non_json_or_absent_link"]+=1
                    continue
                try:
                    obj=pointer(doc(path),ptr)
                except (IndexError,KeyError,TypeError,ValueError):
                    skipped["unresolved_source_pointer"]+=1
                    continue
                if not ptr:
                    sub=obj.get("cases") if isinstance(obj,dict) else None
                    if isinstance(sub,dict) and cid in sub:
                        ptr="/cases/"+escape(cid)
                        obj=sub[cid]
                    elif not isinstance(obj,dict) or obj.get("case_id")!=cid:
                        skipped["uncased_root"]+=1
                        continue
                if isinstance(obj,dict) and obj.get("case_id",cid)!=cid:
                    skipped["different_case_id"]+=1
                    continue
                direct=(cid in [v.replace("~1","/").replace("~0","~") for v in ptr.split("/")]
                        or isinstance(obj,dict) and obj.get("case_id")==cid)
                if ptr_owners[(path,ptr)]-{cid} and not direct:
                    skipped["shared_pointer_without_case_selector"]+=1
                    continue
                structured(obj,path,ptr,direct,"supplemental",f"/evidence/supplemental_links/{j}")
            for side,group in c["evidence"]["outputs"].items():
                for j,aid in enumerate(group):
                    a=arts[aid]; path=a["path"]
                    if path.startswith("evidence/version-comparison-3.2.0/"):
                        continue
                    if Path(path).suffix.lower() not in ("",".txt",".bin",".log",".stderr",".stdout",".json"):
                        continue
                    own=art_owners[a["sha256"]]=={cid}
                    catptr=f"/evidence/outputs/{escape(side)}/{j}"
                    raw=asset(path,a["sha256"])
                    if path.endswith(".json"):
                        try:
                            obj=json.loads(raw)
                        except (ValueError,UnicodeError):
                            continue
                        structured(obj,path,"",own,"catalog_output_json",catptr)
                        continue
                    lines,enc=decode(raw)
                    for n,line in enumerate(lines,1):
                        if line in wanted:
                            save(cid,line,("catalog_output",path,"",n,enc,own,False,catptr))

        results=[]
        for cid in sorted(targets):
            for k in sorted(keys[cid] & bykey.keys()):
                both,locs=bykey[k]
                peers=key_owners[k] | fixture_owners[blocks[k]]
                markers=[]
                for line in sorted(both & claims[cid].keys()):
                    if len(seen[line])>1:
                        continue
                    anchored=any(not (token_owners[t] & (peers-{cid})) and
                                 re.search(r"(?<![A-Za-z0-9])"+re.escape(t)+r"(?![A-Za-z0-9])",line,re.I)
                                 for t in anchor_tokens(cid))
                    if not anchored and owners[line]-{cid}:
                        continue
                    for kind,path,ptr,n,enc,direct,selected,catptr in claims[cid][line]:
                        if anchored:
                            reason="case_token_unique_within_shared_fixture"
                        elif direct and selected:
                            reason="unique_case_selected_observation"
                        elif direct and len(peers)==1:
                            reason="unique_case_record_and_single_case_fixture"
                        else:
                            continue
                        phase=("interpreter_diagnostic" if re.match(r"(?:警告|エラー|warning|error)",line.strip(),re.I)
                               else "before_or_start" if re.search(r"(?<![A-Za-z])(?:before|begin|arm|ready|start)(?![A-Za-z])",line,re.I)
                               else "observed_output")
                        record=dict(line=line,observation_type=phase,source_kind=kind,source_path=path,source_pointer=ptr,source_line=n,
                                    catalog_pointer=catptr,source_encoding=enc,reason=reason,
                                    hits={v:[dict(channel=c,line_number=i,sha256=h,encoding=e) for c,i,h,e in locs[v][line]]
                                          for v in VERSIONS})
                        markers.append(record)
                        break
                if markers:
                    results.append(dict(case_id=cid,run_key=k,matches=markers,markers=[m["line"] for m in markers]))
        raw=b"".join(json.dumps(row,ensure_ascii=False,separators=(",",":")).encode()+b"\n" for row in results)
        summary=dict(target_ids=len(targets),matched_ids=len({r["case_id"] for r in results}),case_run_rows=len(results),
                     exact_line_matches=sum(len(r["matches"]) for r in results),unmatched_ids=len(targets-{r["case_id"] for r in results}),
                     historical_source_kinds=dict(Counter(m["source_kind"] for r in results for m in r["matches"])),
                     reasons=dict(Counter(m["reason"] for r in results for m in r["matches"])),
                     diagnostic_or_before_only_ids=len({r["case_id"] for r in results}-{r["case_id"] for r in results if any(m["observation_type"]=="observed_output" for m in r["matches"])}),
                     skipped_source_links=dict(skipped),cases_sha256=hashlib.sha256(casebytes).hexdigest(),
                     executions_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),extra_markers_sha256=hashlib.sha256(raw).hexdigest(),
                     elapsed_s=round(time.perf_counter()-started,3))
        (out/"extra-markers.jsonl").write_bytes(raw)
        (out/"extra-markers-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("survey",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--cohort",type=Path,help="Published original cohort.json.gz")
    args=parser.parse_args()
    main(args.survey,args.output,args.cohort)
