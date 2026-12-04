"""Reproduce case-specific readback from the published ERBs and execution ZIP."""
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import base64
import json
import os
from pathlib import Path
import re
from urllib.parse import quote
from zipfile import ZipFile

OUT = Path(__file__).resolve().parent
EVIDENCE = OUT.parent
SURVEY = EVIDENCE.parents[1]
VERSIONS = ("3.1.0", "3.2.0")
CHANNELS = ("stdout", ".pyemuera/logs/emuera.log")
PRINT = re.compile(r"^(PRINT(?:FORM)?(?:K|S)?[LW])\s+(.+)$", re.I)
FIELD = re.compile(r"\{([^{}]+)\}|%([^%]+)%")
WORD = re.compile(r"^[A-Z_][A-Z_0-9]*", re.I)
ASSIGN = re.compile(r"^[A-Z_][\w:]*(?:\s*(?:\+=|-=|\*=|/=|=|'=))", re.I)
STOP = re.compile(r"\b(?:not reached|unreached|unexecuted|not executed|no result was recorded)\b", re.I)
BEFORE = re.compile(r"(?:^|[ _])(?:BEFORE|BEGIN|START|TRACE)(?:$|[ _:=])", re.I)
OPERATORS = re.compile(r"<<=|>>=|\+\+|--|&&|\|\||\^\^|!&|!\||<<|>>|<=|>=|==|!=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|[~&|^+*/%<>!-]")
PARENT = {"IF":"ENDIF", "SELECTCASE":"ENDSELECT", "REPEAT":"REND", "FOR":"NEXT",
          "WHILE":"WEND", "DO":"LOOP"}
IDENT = re.compile(r"(?=[A-Z0-9_-]*(?:\d|_[A-Z]))[A-Z][A-Z0-9_-]{1,60}$")
HIST_FIELDS = {"case_marker", "case_markers", "conditions", "compared_markers",
               "selected_markers", "condition_markers_by_run", "compared_conditions",
               "case_reachability"}
MARKER_FIELDS = {"case_marker", "marker", "marker_id", "case_markers", "conditions",
                 "compared_markers", "selected_markers", "native", "pyemuera", "public",
                 "raw_output_line_all_routes", "condition", "marker_utf8_base64"}


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def link(path):
    return quote(Path(os.path.relpath(path, OUT)).as_posix(), safe="/-._~")


def checked(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"SHA-256 mismatch in {path.name}")
    return raw


def decode(raw):
    encodings = ("utf-16",) if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "cp932")
    for enc in encodings:
        try:
            text = raw.decode(enc)
        except UnicodeError:
            continue
        if "\0" not in text:
            return text.replace("\r\n","\n").replace("\r","\n").split("\n"), enc
    return [], None


@lru_cache(None)
def doc(path):
    return json.loads((SURVEY/path).read_bytes())


def field_values(node, key, ptr, free=False):
    if isinstance(node, dict):
        for k, v in node.items():
            sub = ptr+"/"+k.replace("~","~0").replace("/","~1")
            yield from field_values(v, k.lower(), sub, free)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from field_values(v, key, ptr+f"/{i}", free)
    elif isinstance(node, str) and (free or key in MARKER_FIELDS):
        if key == "marker_utf8_base64":
            node = base64.b64decode(node, validate=True).decode("utf-8")
        yield node, ptr


def selectors(cid, refs):
    results = {}
    for ref in refs:
        path = ref.get("record_path") or ref.get("path")
        ptr = ref.get("record_pointer") or ref.get("pointer","")
        if not path or not path.endswith(".json") or not ptr.startswith("/"):
            continue
        node = doc(path)
        try:
            for part in ptr[1:].split("/"):
                part = part.replace("~1","/").replace("~0","~")
                node = node[int(part)] if isinstance(node,list) else node[part]
        except (TypeError, KeyError, IndexError, ValueError):
            continue
        if not isinstance(node,dict) or node.get("case_id",cid)!=cid:
            continue
        if cid not in ptr.split("/") and node.get("case_id")!=cid:
            continue
        for field in sorted(HIST_FIELDS.intersection(node)):
            free = field in {"condition_markers_by_run", "compared_conditions"}
            for value, where in field_values(node[field], field, ptr+"/"+field, free):
                if 2 <= len(value) <= 500 and "\n" not in value and "\r" not in value:
                    results.setdefault(value, {"path":link(SURVEY/path), "pointer":where})
    return results


def mask_literals(text):
    return re.sub(r'"(?:\\.|[^"\\])*"', '""', text)


def identify(code, target):
    kind, name = target["kind"], target["name"].upper()
    op = WORD.match(code)
    head = op.group().upper() if op else ""
    printing = PRINT.fullmatch(code)
    if kind in {"method_as_command","command_or_syntax","structural_syntax"}:
        return name == head
    if printing:
        if "FORM" not in head:
            return False
        expr = " ".join(m[1] or m[2] for m in FIELD.finditer(printing[2]))
    elif ASSIGN.match(code):
        expr = code
    elif head in {"IF","SIF","ELSEIF","RETURNF"}:
        expr = code[len(head):]
    else:
        return False
    expr = mask_literals(expr)
    if any(t in expr for t in ("?", "\\@")):
        return False
    if kind == "expression_function":
        if any(t in expr for t in ("&&", "||", "!&", "!|")):
            return False
        return re.search(r"(?<![\w])"+re.escape(name)+r"\s*\(",expr,re.I) is not None
    if kind == "operator" and name not in {"+","-","*","%"}:
        return name in OPERATORS.findall(expr)
    return False


def template(code):
    m = PRINT.fullmatch(code)
    if not m:
        return None
    arg = m[2]
    fields = list(FIELD.finditer(arg)) if "FORM" in m[1].upper() else []
    pieces, static, pos = [], [], 0
    for field in fields:
        lit = arg[pos:field.start()]
        pieces.extend([re.escape(lit), r"[^\r\n]*?"])
        static.append(lit)
        pos = field.end()
    pieces.append(re.escape(arg[pos:]))
    static.append(arg[pos:])
    if not static[0] or not re.search(r"[A-Za-z\u0080-\uffff]{2}", "".join(static)):
        return None
    if any(c in s for s in static for c in ("{", "}", "%", "\\@")):
        return None
    return static[0], re.compile("".join(pieces))


@lru_cache(None)
def parse_source(path, pin):
    lines, enc = decode(checked(SURVEY/path,pin))
    if not enc:
        raise ValueError(f"Unreadable ERB {path}")
    items, stack, label, function = [], [], None, None
    pending_sif = False
    for n, raw in enumerate(lines,1):
        code = raw.strip()
        if not code or code.startswith(";"):
            continue
        op = WORD.match(code)
        head = op.group().upper() if op else ""
        loc = {"line":n,"code":code}
        if code.startswith("@"):
            stack.clear()
            function, label = loc, None
        if code.startswith("$"):
            label = loc
        if stack and head == stack[-1][0]:
            stack.pop()
        if stack and head in {"ELSE","ELSEIF","CASE","CASEELSE"}:
            stack[-1] = (stack[-1][0],loc)
        if head in PARENT:
            stack.append((PARENT[head],loc))
        items.append({"line":n, "code":code, "head":head, "format":template(code),
                      "guarded":pending_sif, "context":[x for x in (function,label) if x]+[x[1] for x in stack]})
        pending_sif = head=="SIF"
    return items, enc


def reachable_markers(items, i):
    """A literal emitter at the target or later in the same straight-line block."""
    first = items[i]
    if first["guarded"]:
        return
    if first["format"]:
        yield i
        return
    for j in range(i+1, len(items)):
        row = items[j]
        if row["context"] != first["context"]:
            break
        if row["format"]:
            yield j
            # BAR can append its value to the numbered TAIL. Its static END
            # emitter immediately following that tail has the same condition ID.
            prefix=row["format"][0]
            if prefix.endswith("_TAIL") and j+1<len(items):
                after=items[j+1]["format"]
                if after and after[0].startswith(prefix[:-5]+"_END"):
                    yield j+1
            break
        if row["head"]!="OUTPUTLOG" and not re.fullmatch(r"[A-Z_][A-Z0-9_:]*\s*(?:=|\+=|-=)\s*-?\d+",row["code"],re.I):
            break


def encoded_json(obj):
    return json.dumps(obj, ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")


def opcont_boundaries(records, recipes, pairs, stream):
    groups=defaultdict(list)
    for r in records:
        if r["case_id"].startswith("OPCONT262_"):
            assert r["status"]=="historical_boundary_retained" and not r["observations"]
            for k in r["run_keys"]:
                groups[k].append(r)
    output=[]
    for k,group in sorted(groups.items()):
        files=recipes[k]["files"]
        ref=files["ERB/REVIEW.ERB"]
        src,enc=decode(checked(SURVEY/ref["path"],ref["sha256"]))
        pair_line,pair=pairs[k]
        detail={"run_key":k,"archive":link(EVIDENCE/"executions.zip"),"pair_line":pair_line,
                "source":link(SURVEY/ref["path"]),"source_sha256":ref["sha256"],"source_encoding":enc,
                "fixture_files":sorted(files),"assigned_cases":[r["case_id"] for r in group],
                "historical_verdicts":dict(Counter(r["historical_verdict"] for r in group)),"versions":{}}
        for v in VERSIONS:
            side=pair["results"][v]
            def channel(name):
                b=side["streams"][name]
                lines,encoding=stream(b["sha256"],b["bytes"])
                return lines,{"member":"bytes/"+b["sha256"],"encoding":encoding}
            stdout,out_ref=channel("stdout")
            stderr,err_ref=channel("stderr")
            diagnostics=[(i,m) for i,line in enumerate(stderr,1)
                         if (m:=re.fullmatch(r"ERB/REVIEW\.ERB:(\d+): (E_[A-Z_]+): (.+)",line))]
            (i,m),=diagnostics
            n=int(m[1])
            numbered=[{"line":j,"text":line} for j,line in enumerate(stdout,1)
                      if re.fullmatch(r"C262 \d\d (?:BEFORE|DONE)",line)]
            has_header="ERB/REVIEW.ERH" in files
            assert (n,m[2])==((56,"E_FUNCTION") if has_header else (7,"E_VARIABLE"))
            expected=["C262 01 BEFORE","C262 01 DONE","C262 02 BEFORE","C262 02 DONE","C262 03 BEFORE"] if has_header else []
            assert [row["text"] for row in numbered]==expected and side["exit"]==1
            detail["versions"][v]={"stdout":{**out_ref,"numbered_checkpoints":numbered},
                  "stderr":{**err_ref,"line":i,"text":m.group()},"exit":side["exit"],
                  "source_line":n,"source_statement":src[n-1]}
        output.append(detail)
    (OUT/"opcont-boundaries.json").write_bytes(json.dumps(output,ensure_ascii=False,indent=2).encode()+b"\n")


def main():
    coverage = rows(EVIDENCE/"coverage.jsonl")
    cases = {r["case_id"]:(n,r) for n,r in enumerate(rows(EVIDENCE/"cases.jsonl"),1)}
    register_path = SURVEY/"evidence/case-register-2898-20261117/cases.jsonl"
    history = {r["case_id"]:(n,r["fields"]) for n,r in enumerate(rows(register_path),1)}
    catalog = {r["case_id"]:r for r in rows(SURVEY/"cases/cases.jsonl")}
    work = [(n,r) for n,r in enumerate(coverage,1) if r["evidence_level"]=="fixture_observation_only"]
    assert len({r["case_id"] for _,r in work}) == len(work)
    with ZipFile(EVIDENCE/"executions.zip") as z:
        recipes = json.loads(z.read("recipes.json"))
        pairs = {r["run_key"]:(n,r) for n,r in enumerate(map(json.loads,z.read("pairs.jsonl").splitlines()),1)}
        owners = defaultdict(set)
        for record in coverage:
            for k in record["run_keys"]:
                for name,ref in recipes[k]["files"].items():
                    if name.lower().endswith(".erb"):
                        owners[ref["sha256"]].add(record["case_id"])

        @lru_cache(None)
        def case_labels(cid):
            return selectors(cid,catalog[cid]["evidence"]["supplemental_links"])

        @lru_cache(None)
        def tag_pattern(tag):
            return re.compile(r"(?<![A-Za-z0-9_])"+re.escape(tag)+r"(?=$|[^A-Za-z0-9_]|_(?:END|TAIL|AFTER)\b)")

        def selected(labels,text):
            if text in labels:
                return text, labels[text]
            for tag,src in labels.items():
                if IDENT.fullmatch(tag) and tag_pattern(tag).search(text):
                    return tag,src
            return None,None

        @lru_cache(None)
        def stream(pin, size):
            raw=z.read("bytes/"+pin)
            assert sha256(raw).hexdigest()==pin and len(raw)==size
            return decode(raw)

        @lru_cache(None)
        def pair_labels(key):
            pair_line,pair=pairs[key]
            srcs=[]
            for name,ref in recipes[key]["files"].items():
                if name.lower().endswith(".erb"):
                    srcs.append((name,ref,*parse_source(ref["path"],ref["sha256"])))
            hits=defaultdict(list)
            if any(pair["results"][v]["termination"]!="exit" for v in VERSIONS):
                return srcs,hits
            for channel in CHANNELS:
                locations=[]
                for v in VERSIONS:
                    side=pair["results"][v]
                    ref=(side["streams"] if channel=="stdout" else side["written"]).get(channel)
                    if not ref:
                        break
                    lines,enc=stream(ref["sha256"],ref["bytes"])
                    by_text={}
                    for n,line in enumerate(lines,1):
                        if 1<len(line)<=500:
                            by_text.setdefault(line,n)
                    locations.append((by_text,{"member":"bytes/"+ref["sha256"],"encoding":enc,"exit":side["exit"]}))
                if len(locations)!=2:
                    continue
                common=locations[0][0].keys() & locations[1][0].keys()
                emitters=defaultdict(list)
                for f,(_,_,items,_) in enumerate(srcs):
                    for j,item in enumerate(items):
                        if not item["format"]:
                            continue
                        prefix,rx=item["format"]
                        for line in common:
                            if line.startswith(prefix) and rx.fullmatch(line):
                                emitters[line].append((f,j))
                for line,sites in sorted(emitters.items()):
                    if len(sites)==1 and not BEFORE.search(line) and line.upper() not in {"DONE","END","OK","PASS","FINISH","AFTER","QUIT"}:
                        hits[sites[0]].append({"text":line,"channel":channel,"versions":{
                            v:{**meta,"line":by_text[line]} for v,(by_text,meta) in zip(VERSIONS,locations)}})
            return srcs,hits

        records=[]
        for coverage_n,entry in work:
            cid=entry["case_id"]
            case_n,case=cases[cid]
            hist_n,hist=history[cid]
            original=case["historical_verdict"]
            record={"case_id":cid,"historical_verdict":original,"historical_register":link(register_path)+f"#L{hist_n}",
                    "coverage":link(EVIDENCE/"coverage.jsonl")+f"#L{coverage_n}",
                    "comparison_case":link(EVIDENCE/"cases.jsonl")+f"#L{case_n}",
                    "targets":case["targets"],"run_keys":entry["run_keys"],"observations":[]}
            point=str(hist.get("observation_points_and_comparison",""))
            protected = original!="matched_scoped" or STOP.search(point) or hist.get("comparison_class")=="PREFIX_SELECTED_MATCH_ONLY"
            reason=None
            if protected:
                reason="historical_boundary_retained"
            else:
                target=case["targets"][0] if len(case["targets"])==1 else None
                labels=case_labels(cid)
                found_site=False
                for k in entry["run_keys"]:
                    srcs,hits=pair_labels(k)
                    for f,(name,ref,items,enc) in enumerate(srcs):
                        others=owners[ref["sha256"]]-{cid}
                        unique=all(target not in cases[other][1]["targets"] for other in others)
                        for i,item in enumerate(items):
                            if not target or not identify(item["code"],target):
                                continue
                            found_site=True
                            for j in reachable_markers(items,i):
                                for hit in hits.get((f,j),[]):
                                    text=hit["text"]
                                    tag,origin=selected(labels,text)
                                    if not unique and not origin:
                                        continue
                                    pr=items[j]
                                    obs={"run_key":k,"pair_member":"pairs.jsonl","pair_line":pairs[k][0],
                                         "archive":link(EVIDENCE/"executions.zip"),"fixture_path":name,
                                         "source":link(SURVEY/ref["path"]),"source_sha256":ref["sha256"],"source_encoding":enc,
                                         "target_line":item["line"],"target_statement":item["code"],
                                         "print_line":pr["line"],"print_statement":pr["code"],"context":item["context"],
                                         "binding":"case_record" if origin else "sole_registered_target_owner_in_erb",
                                         **hit}
                                    if origin:
                                        obs["case_marker_reference"]=origin
                                    record["observations"].append(obs)
                if not record["observations"]:
                    reason=("multiple_registered_targets" if target is None else
                            "no_bound_post_target_output_in_both_versions" if found_site else "no_supported_target_site")
                    # A case-numbered PRINT can provide a checkpoint even when
                    # separate target statements have no adjacent emitter.
                    for k in entry["run_keys"]:
                        srcs,hits=pair_labels(k)
                        for (f,j),points in hits.items():
                            name,ref,items,enc=srcs[f]
                            peers=owners[ref["sha256"]]-{cid}
                            pr=items[j]
                            named={t["name"].upper() for t in case["targets"]}
                            expressions=[mask_literals(m[1] or m[2]) for m in FIELD.finditer(pr["code"])]
                            calls={fn.upper() for expr in expressions for fn in re.findall(r"\b([A-Z_][\w]*)\s*\(",expr,re.I)}
                            peer_functions={t["name"].upper() for peer in peers for t in cases[peer][1]["targets"] if t["kind"]=="expression_function"}
                            if calls & peer_functions and not calls & named:
                                continue
                            for hit in points:
                                text=hit["text"]
                                tag,origin=selected(labels,text)
                                if not origin or not any(IDENT.fullmatch(t) for t in re.findall(r"[A-Za-z][A-Za-z_0-9-]*",text)):
                                    continue
                                if any(selected(case_labels(peer),text)[1] for peer in peers):
                                    continue
                                record["observations"].append({
                                    "run_key":k,"pair_member":"pairs.jsonl","pair_line":pairs[k][0],
                                    "archive":link(EVIDENCE/"executions.zip"),"fixture_path":name,
                                    "source":link(SURVEY/ref["path"]),"source_sha256":ref["sha256"],"source_encoding":enc,
                                    "print_line":pr["line"],"print_statement":pr["code"],"context":pr["context"],
                                    "binding":"case_record_label","case_marker_reference":origin,**hit})
                    if record["observations"]:
                        reason="case_label_readback"
            record["status"]=reason or "target_site_readback"
            records.append(record)
        opcont_boundaries(records,recipes,pairs,stream)
    (OUT/"readback.jsonl").write_bytes(b"".join(encoded_json(x)+b"\n" for x in records))
    summary={"evaluated_cases":len(records),"case_counts":dict(Counter(r["status"] for r in records)),
             "distinct_assigned_pairs":len({k for r in records for k in r["run_keys"]}),
             "pairs_with_readback":len({o["run_key"] for r in records for o in r["observations"]}),
             "source_target_sites":len({(o["source_sha256"],o["target_line"]) for r in records for o in r["observations"] if "target_line" in o}),
             "unchanged_historical_verdicts":len(records),"new_game_executions":0,
             "input_pins":{link(p):sha256(p.read_bytes()).hexdigest() for p in (EVIDENCE/"coverage.jsonl",EVIDENCE/"cases.jsonl",EVIDENCE/"executions.zip",register_path)}}
    (OUT/"summary.json").write_bytes(json.dumps(summary,ensure_ascii=False,indent=2).encode()+b"\n")
    index=["# 固定ERBと両版の出力を照合できたケース","",
           "対象箇所の最初の観測を各行に示します。ケースIDを開くと、同じケースの他の観測と両版の元バイト位置を確認できます。","",
           "| ケース | 帰属 | 固定ERB | 両版の出力例 |","|---|---|---|---|"]
    for i,r in enumerate(records,1):
        if not r["observations"]:
            continue
        o=r["observations"][0]
        n=o.get("target_line",o["print_line"])
        sample=o["text"].replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("|","&#124;")
        kind="対象箇所" if "target_line" in o else "ケースラベル"
        index.append(f'| [{r["case_id"]}](readback.jsonl#L{i}) | {kind} | [{o["fixture_path"]} L{n}]({o["source"]}#L{n}) | <code>{sample}</code> |')
    (OUT/"cases.md").write_bytes(("\n".join(index)+"\n").encode())
    print(json.dumps(summary["case_counts"]))


if __name__=="__main__":
    main()

