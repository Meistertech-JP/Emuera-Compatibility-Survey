"""Resolve the public playlists to portable, content-addressed reader data."""
from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

VERSIONS = ("3.1.0", "3.2.0")
COMPARISON = "evidence/version-comparison-3.2.0"
MAIN_FIXTURE = "harness/fixtures/main/playlist.zip"
MAIN_CAPTURE = COMPARISON + "/executions.zip"
DIAGNOSTIC = re.compile(r"^(.+?\.(?:erb|erh|csv)):(\d+): (E_[A-Z_0-9]+): (.*)$", re.I | re.M)


def read_rows(raw):
    return [json.loads(line) for line in raw.splitlines()]


def decode(raw, encoding=None):
    if not raw:
        return "empty", ""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        choices = ["utf-16"]
    elif encoding:
        choices = [encoding]
    else:
        choices = ["utf-8-sig", "cp932"]
    for enc in choices:
        try:
            text = raw.decode(enc)
        except UnicodeError:
            continue
        if all(c in "\t\n\r" or ord(c) >= 32 for c in text):
            return enc, text
    return "hex", "\n".join(raw[i:i+32].hex(" ") for i in range(0,len(raw),32))


def comparison_view(replay, *, include_regression=False):
    """Project only the Emuera-comparable playlists into the case reader."""
    if replay is None:
        return None
    playlists = {}
    bases = replay.get("platform_results_basis", {})
    suites = ("main", "syntax", "supplemental")
    if include_regression:
        suites += ("regression",)
    for name in suites:
        rows = replay["playlists"][name]
        # The Native comparison already shows per-platform outcomes.
        if name != "regression" and bases.get(name) == "native_compatibility":
            rows = {case: {key: value for key, value in row.items() if key != "platforms"}
                    for case, row in rows.items()}
        playlists[name] = rows
    return {key: replay[key] for key in ("engine_sha256", "source_zip_sha256", "directory")} | {
        "playlists": playlists,
    }


def build(root, suites):
    from survey_suites import (
        GUI_PERFORMANCE_REPLAY, load_final_replay, load_latest_review05_formal,
        load_native_playlist_replay, load_preferred_review05,
    )
    root=root.resolve()
    replay = comparison_view(load_final_replay(root))
    optimized = comparison_view(load_final_replay(root, GUI_PERFORMANCE_REPLAY))
    review05 = comparison_view(load_preferred_review05(root), include_regression=True)
    formal = load_latest_review05_formal(root)
    supplemental_native = load_native_playlist_replay(root, 'supplemental')
    blobs={}
    with ExitStack() as stack:
        @lru_cache(None)
        def local(path):
            result=(root/path).resolve()
            if not result.is_relative_to(root) or not result.is_file():
                raise ValueError(f"Missing or invalid playlist source: {path}")
            return result

        @lru_cache(None)
        def archive(path):
            return stack.enter_context(ZipFile(local(path)))

        @lru_cache(None)
        def resolve(path, member, pin, encoding):
            raw=archive(path).read(member) if member else local(path).read_bytes()
            if sha256(raw).hexdigest()!=pin:
                raise ValueError(f"Playlist source digest mismatch: {path} {member or ''}")
            enc,text=decode(raw,encoding)
            key=pin+"/"+enc
            blobs.setdefault(key,text)
            return key

        def asset(name, path, pin, member=None, encoding=None):
            entry={"name":name,"path":path,"blob":resolve(path,member,pin,encoding)}
            if member:
                entry["member"]=member
            return entry

        def fixture_view(fixture, files):
            view={k:v for k,v in fixture.items() if k!="files"}|{"files":files}
            if fixture["stdin_hex"]:
                enc,text=decode(bytes.fromhex(fixture["stdin_hex"]))
                if enc!="hex":
                    view["stdin_text"]={"encoding":enc,"text":text}
            return view

        @lru_cache(None)
        def syntax_receipts(path):
            return {r["case_id"]:r for r in read_rows(local(path).read_bytes())}

        def augment(row, syntax):
            fixture=row["fixture"]
            references=fixture["files"]
            files=references.items() if isinstance(references,dict) else ((r["destination"],r) for r in references)
            inputs=[asset(name,r["path"],r["sha256"]) for name,r in files]
            obs=row["observations"]
            versions={}
            if syntax:
                raw=syntax_receipts(obs["records"])[obs["case_id"]]
                if raw["case_id"]!=row["id"] or raw["files"].keys()!=references.keys() or any(
                        raw["files"][name]["sha256"]!=r["sha256"] for name,r in references.items()):
                    raise ValueError(f"Syntax receipt input mismatch: {row['id']}")
                for ver in VERSIONS:
                    run=raw["observations"][ver]
                    fields=dict(run["streams"])
                    if run["outputlog_latest"]:
                        fields["emuera.log"]=run["outputlog_latest"]
                    for i,r in enumerate(run["outputlog_snapshots"],1):
                        fields[f"OUTPUTLOG #{i}"]=r
                    versions[ver]={"exit":run["exit_code"],"timeout":run["timeout"],"diagnostic":run["diagnostic"],
                                   "last_case_output":run["last_case_output"],"reach":run["reach"],
                                   "absent":run["literal_printl_lines_absent_from_stdout"],
                                   "outputs":[asset(n,obs["archive"],r["sha256"],r["member"]) for n,r in fields.items()]}
            else:
                for ver in VERSIONS:
                    run=obs["versions"][ver]
                    fields={k:run[k] for k in ("stdout","stderr","analysis_log","emuera_log") if run[k]}
                    for i,r in enumerate(run["outputlog_snapshots"],1):
                        fields[f"OUTPUTLOG #{i}"]=r
                    outputs=[]
                    for n,r in fields.items():
                        entry=asset(n,r["path"],r["sha256"],r["member"],r["encoding"])
                        if r["raw_sha256"]!=r["sha256"]:
                            entry["raw_sha256"]=r["raw_sha256"]
                        outputs.append(entry)
                    versions[ver]={"exit":run["exit_code"],"diagnostic":run["stop"],"outputs":outputs}
            view = {k:row[k] for k in ("id","title_ja","title_en","evidence")}|{
                "fixture":fixture_view(fixture,inputs),
                "versions":versions,"item_ids":row.get("item_ids",[]),
                "historical_markers":obs.get("historical_markers",{})}
            if native := obs.get("native_readback"):
                view["native_readback"] = {
                    "output":asset("outputlog",native["path"],native["sha256"],encoding="utf-16"),
                    "run_key":native["run_key"], "native_sha256":native["native_sha256"],
                    "receipt":native["receipt"],
                }
            if followup := obs.get("transcript_followup"):
                native = followup["native"]
                view["transcript_followup"] = {
                    **followup, "output": asset(followup["channel"], native["path"], native["sha256"],
                                               native["member"], native["encoding"]),
                }
            comparison = obs.get("native_comparison") if syntax else supplemental_native.get(row['id'])
            if comparison:
                view["native_comparison"] = comparison
            return view

        main_plan=json.loads(archive(MAIN_FIXTURE).read("plan.json"))
        if main_plan["source_archive_sha256"]!=sha256(local(MAIN_CAPTURE).read_bytes()).hexdigest():
            raise ValueError("Main playlist and paired execution archive differ")
        receipts={r["run_key"]:r for r in read_rows(archive(MAIN_CAPTURE).read("pairs.jsonl"))}
        for case_id, result in load_native_playlist_replay(root, 'main').items():
            main_plan["cases"][case_id]["native_comparison"] = result
        main_runs={}
        for key,recipe in main_plan["recipes"].items():
            pair=receipts[key]
            inputs=[asset(n,MAIN_FIXTURE,pin,"inputs/"+pin) for n,pin in recipe["files"].items()]
            versions={}
            for ver in VERSIONS:
                run=pair["results"][ver]
                outputs=[]
                for name,r in [*run["streams"].items(), *run["written"].items()]:
                    pin=r["sha256"]
                    entry=asset(name,MAIN_CAPTURE,pin,"bytes/"+pin)
                    outputs.append(entry)
                stderr=next(x for x in outputs if x["name"]=="stderr")
                match=DIAGNOSTIC.search(blobs[stderr["blob"]])
                diag=None
                if match:
                    diag=dict(file=match[1],line=int(match[2]),code=match[3],message=match[4].rstrip("\r"))
                versions[ver]={"exit":run["exit"],"termination":run["termination"],"diagnostic":diag,
                               "outputs":outputs,"removed":run["removed"]}
            main_runs[key]={"fixture":fixture_view(recipe,inputs),
                            "versions":versions,"comparison":pair["comparison"]}
        return {"final_replay":replay,"optimized_replay":optimized,"review05":review05,"formal":formal,
                "bodies":blobs,"main":main_plan["cases"],"runs":main_runs,
                "syntax":{r["id"]:augment(r,True) for r in suites["syntax"]},
                "items":{r["id"]:r for r in suites["supplemental-items"]},
                "modes":{r["id"]:augment(r,False) for r in suites["supplemental-modes"]}}
