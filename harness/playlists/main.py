"""Compare versions on the main survey recipes."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import stat
import subprocess
import sys
import threading
import time
import uuid
import zipfile


PACK = Path(__file__).resolve().parents[1] / "fixtures/main/playlist.zip"
PACK_SHA = "e53a2620d047ec87c51fca59bb0e64389530ada6f9e57a7832c1888aad6010f4"
MAX_STREAM = 12 * 1024 * 1024
MAX_FILES_BYTES = 64 * 1024 * 1024
LOGS = ".pyemuera/logs/"
META = LOGS + "outputlog-manifest.json"
STAMP = re.compile(r"output-\d{8}-\d{6}-\d{6}\.txt")
BANNER = re.compile(rb"(?m)^PyEmuera \d+(?:\.\d+){1,3}(?:[a-zA-Z0-9.+-]*) (?=\| static scan \+ declarations only; gameplay NOT verified\r?$)")
EQUAL = {"identical", "outputlog_timestamp_only", "version_banner_only"}
SWITCHES = {"--check","--debug","--wait","--no-wait"}
OPTIONS = {"--layout":{"raw"},"--encoding":{"auto","utf-8","cp932"},
           "--save-format":{"json","emuera-binary"},"--seed":{"12345"}}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def path_parts(name):
    parts=name.split("/")
    for part in parts:
        check(part not in ("",".","..") and not re.search(r'[<>:"\\|?*\x00-\x1f]',part)
              and not part.endswith((" ",".")) and not re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",part,re.I),
              f"Invalid game-relative path {name!r}")
    return parts


def recipe_key(r):
    files={n.casefold():h for n,h in r["files"].items()}
    check(len(files)==len(r["files"]), "Case-insensitive fixture collision")
    signature=dict(fixture=files, args=r["arguments"], stdin_hex=r["stdin_hex"],
                   python_flags=r["python_flags"], empty_dirs=r["empty_dirs"])
    if r.get("clock_control"):
        signature["clock_control"]=True
    return digest(encode(signature))


def validate_recipe(key,r):
    check(recipe_key(r)==key, f"Recipe SHA mismatch {key}")
    for path in [*r["files"],*r["empty_dirs"]]:
        path_parts(path)
    check(r["python_flags"] in ([],["-X","utf8"]), "Invalid interpreter flags")
    check(len(bytes.fromhex(r["stdin_hex"]))<=4096,"Unexpected stdin size")
    args=iter(r["arguments"])
    for arg in args:
        if arg=="." or arg in SWITCHES:
            continue
        val=next(args,None)
        if arg=="--inputs":
            check(val in r["files"],"Input tape not in fixture")
        else:
            check(arg in OPTIONS and val in OPTIONS[arg],f"Unsupported recorded option {arg!r}")


def load_package():
    check(digest(PACK.read_bytes())==PACK_SHA,"Main playlist ZIP digest mismatch")
    with zipfile.ZipFile(PACK) as archive:
        plan=json.loads(archive.read("plan.json"))
        fixtures={}
        baseline_bytes={}
        for name in archive.namelist():
            if name=="plan.json":
                continue
            kind,pin=name.split("/",1)
            check(kind in ("inputs","baseline"),name)
            raw=archive.read(name)
            check(digest(raw)==pin,name)
            (fixtures if kind=="inputs" else baseline_bytes)[pin]=raw
    cases,recipes=plan["cases"],plan["recipes"]
    base={r["run_key"] for c in cases.values() for r in c["conditions"]}
    controls={r["run_key"] for c in cases.values() for r in c["controls"]}
    check(plan["format"]==1 and (len(cases),len(base),len(controls))==(2898,2301,6)
          and not base & controls and base|controls==recipes.keys()==plan["baseline"].keys(),"Invalid main playlist membership")
    for c in cases.values():
        check(c["conditions"] and all(r["basis"] in {x["run_key"] for x in c["conditions"]} for r in c["controls"]),
              "Control without assigned original")
    for k,r in recipes.items():
        validate_recipe(k,r)
        check(all(h in fixtures for h in r["files"].values()),k)
    return plan,fixtures,baseline_bytes


def normalized(result, read):
    """Replace only manifest-registered timestamp names; keep ordered content and all metadata."""
    written=result["written"].copy()
    if META not in written:
        return written
    meta=json.loads(read(written[META]))
    if not isinstance(meta,dict) or meta.get("schema")!="pyemuera-outputlog-order-1":
        return written
    for i, rec in enumerate(meta["records"]):
        name=rec["file"]
        check(STAMP.fullmatch(name) and written.pop(LOGS+name,None)=={"sha256":rec["sha256"],"bytes":rec["bytes"]},
              "Invalid OUTPUTLOG snapshot mapping")
        rec["file"]=f"dated-snapshot-{i+1}"
    written[META]=meta
    return written


def classify(a,b,read):
    if a["termination"]!="exit" or b["termination"]!="exit":
        return "incomplete",["termination"]
    diff=[k for k in ("exit","directories","removed") if a[k]!=b[k]]
    diff.extend(n for n in ("stdout","stderr") if a["streams"][n]!=b["streams"][n])
    if a["written"]==b["written"] and not diff:
        return "identical",[]
    try:
        x,y=normalized(a,read),normalized(b,read)
    except (ValueError,KeyError,TypeError,UnicodeError):
        return "requires_review",diff+["invalid_outputlog_manifest"]
    diff.extend("written:"+k for k in sorted(x.keys()|y.keys()) if x.get(k)!=y.get(k))
    if not diff:
        return "outputlog_timestamp_only",[]
    if diff==["stdout"]:
        lines=[BANNER.subn(b"PyEmuera <version> ",read(v["streams"]["stdout"])) for v in (a,b)]
        if lines[0]==lines[1] and lines[0][1]==1:
            return "version_banner_only",diff
    return "requires_review",diff


class BlobStore:
    def __init__(self,path,archived):
        self.path=path
        self.archived=archived
        self.lock=threading.Lock()

    def put(self,raw):
        pin=digest(raw)
        with self.lock:
            path=self.path/pin
            if not path.exists():
                path.write_bytes(raw)
        return {"sha256":pin,"bytes":len(raw)}

    def read(self,ref):
        pin=ref["sha256"]
        data=self.archived.get(pin)
        if data is None:
            data=(self.path/pin).read_bytes()
        check(len(data)==ref["bytes"] and digest(data)==pin,"Observation digest mismatch")
        return data


def clock_bytes(raw, samples):
    # Replace only the value in the exact line shape published for this control.
    enc="utf-16-le" if raw.startswith(b"\xff\xfe") else "latin1"
    text=raw.decode(enc)
    for observation in samples:
        line=observation["3.1.0"]
        token=re.search(r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}|\d{11,17}",line)
        check(token,"Unknown archived clock line")
        value=token.group()
        shape=r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}" if "/" in value else r"\d{"+str(len(value))+"}"
        pattern="(?m)^("+re.escape(line[:token.start()])+")(?:"
        pattern+=shape+")("+re.escape(line[token.end():])+r")(?=\r?$)"
        text=re.sub(pattern,r"\g<1><clock>\g<2>",text)
    return text.encode(enc)


def controlled_shape(result,policy,read):
    written=normalized(result,read)
    streams=dict(result["streams"])
    times=policy["original_stdout_changes"]
    if times:
        streams["stdout"]=digest(clock_bytes(read(streams["stdout"]),times))
        if LOGS+"emuera.log" in written:
            written[LOGS+"emuera.log"]=digest(clock_bytes(read(written[LOGS+"emuera.log"]),times))
        for rec in written.get(META,{}).get("records",[]):
            rec["sha256"]=digest(clock_bytes(read(rec),times))
    for path,fields in policy["original_save_fields"].items():
        raw=read(written[path])
        data=json.loads(raw)
        # Only discount compact JSON in the same serialization as the archived saves.
        compact=lambda obj:json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode()
        check(compact(data)==raw,"Unrecognized save serialization")
        if "/random_state/state" in fields:
            rng=data["random_state"]
            state=rng["state"]
            check(rng["format"]=="PyEmueraRNG1" and rng["algorithm"]=="sfmt19937-emuera1824"
                  and len(state)==625 and all(type(x) is int and 0<=x<=0xffffffff for x in state)
                  and 0<=state[-1]<=624,"Unrecognized saved random state")
            rng["state"]=["controlled_sf_state",state[-1]]
        if "/description" in fields:
            text=data["description"]
            check(re.fullmatch(r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2} ",text),"Unrecognized autosave timestamp")
            data["description"]="<autosave clock>"
        written[path]=digest(compact(data))
    return streams,written


def matches_control_scope(a,b,fields,policy,read):
    if not set(fields)<=set(policy["original_fields"]):
        return False
    try:
        return controlled_shape(a,policy,read)==controlled_shape(b,policy,read)
    except (ValueError,KeyError,TypeError,UnicodeError):
        return False


def fixed_clock(engine,argv):
    # Preserve the original control's import order. OUTPUTLOG keeps its real snapshot clock.
    sys.path.insert(0,str(engine))
    try:
        from pyemuera import outputlog
    except ModuleNotFoundError as exc:
        if exc.name not in ("pyemuera","pyemuera.outputlog"):
            raise
    sys.argv=[str(engine),*argv]
    class FixedDatetime(datetime.datetime):
        @classmethod
        def now(cls,tz=None):
            value=cls(2026,12,3,12,34,56,789000)
            return value if tz is None else value.replace(tzinfo=datetime.timezone.utc).astimezone(tz)
    datetime.datetime=FixedDatetime
    runpy.run_path(str(engine),run_name="__main__")


def stage(game,recipe,fixtures):
    game.mkdir()
    # The recorded Windows host created CSV first, even for a catalog member called csv.
    dirs={():game,("csv",):game/"CSV"}
    dirs[("csv",)].mkdir()
    def directory(parts):
        folded=tuple(p.casefold() for p in parts)
        if folded not in dirs:
            folder=directory(parts[:-1])/parts[-1]
            folder.mkdir()
            dirs[folded]=folder
        return dirs[folded]
    for name,pin in recipe["files"].items():
        parts=path_parts(name)
        (directory(parts[:-1])/parts[-1]).write_bytes(fixtures[pin])
    for name in recipe["empty_dirs"]:
        directory(path_parts(name))


def snapshot(game,recipe,store):
    initial={n.casefold():pin for n,pin in recipe["files"].items()}
    directories=[]
    written={}
    size=0
    for parent,dirs,files in os.walk(game):
        for name in dirs+files:
            p=Path(parent)/name
            info=p.lstat()
            check(not p.is_symlink() and not getattr(info,"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT,
                  "Unexpected link in game output")
            rel=p.relative_to(game).as_posix()
            if stat.S_ISDIR(info.st_mode):
                directories.append(rel)
            else:
                size+=info.st_size
                check(stat.S_ISREG(info.st_mode) and size<=MAX_FILES_BYTES,"Game file limit")
                data=p.read_bytes()
                if initial.pop(rel.casefold(),None)!=digest(data):
                    written[rel]=store.put(data)
    # Match Windows Path sorting, where components are compared individually.
    directories.sort(key=lambda n:tuple(p.casefold() for p in n.split("/")))
    return written,sorted(initial),directories


@contextmanager
def fresh_home(tmp):
    # Inherit the requested output directory's ACL, including a restricted Windows
    # process's access. Never reuse a pre-existing path for a game or its TEMP.
    home=tmp/uuid.uuid4().hex
    home.mkdir()
    try:
        yield home
    finally:
        shutil.rmtree(home)


def run_engine(engine,recipe,fixtures,tmp,store,timeout):
    with fresh_home(tmp) as home:
        path=str(home)
        game=home/"game"
        stage(game,recipe,fixtures)
        env={k:v for k,v in os.environ.items() if k.upper() in {
            "SYSTEMROOT","WINDIR","SYSTEMDRIVE","COMSPEC","PATHEXT","PATH","NUMBER_OF_PROCESSORS","PROCESSOR_ARCHITECTURE"}}
        env.update(USERPROFILE=path,HOME=path,TEMP=path,TMP=path,TMPDIR=path,PYTHONDONTWRITEBYTECODE="1")
        argv=[sys.executable,"-I","-B",*recipe["python_flags"]]
        if recipe.get("clock_control"):
            argv.extend([str(Path(__file__).resolve()),"_clock"])
        argv.extend([str(engine),*recipe["arguments"]])
        files=[home/"stdout",home/"stderr"]
        started=time.monotonic()
        termination="exit"
        with files[0].open("wb") as out,files[1].open("wb") as err:
            with subprocess.Popen(argv,cwd=game,env=env,stdin=subprocess.PIPE,stdout=out,stderr=err,
                                  creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
                try:
                    try:
                        proc.stdin.write(bytes.fromhex(recipe["stdin_hex"]))
                        proc.stdin.close()
                    except BrokenPipeError:
                        pass
                    while proc.poll() is None:
                        if time.monotonic()-started>timeout:
                            termination="timeout"
                        elif any(p.stat().st_size>MAX_STREAM for p in files):
                            termination="output_limit"
                        if termination!="exit":
                            proc.kill()
                            break
                        time.sleep(.05)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                    exit_code=proc.wait()
        streams={}
        for f in files:
            if f.stat().st_size>MAX_STREAM:
                termination="output_limit"
            with f.open("rb") as handle:
                streams[f.name]=store.put(handle.read(MAX_STREAM))
        written,removed,dirs=snapshot(game,recipe,store)
        return dict(termination=termination,exit=exit_code,streams=streams,written=written,removed=removed,
                    directories=dirs,elapsed_s=round(time.monotonic()-started,4))


def check_engine(path):
    p=path.resolve(strict=True)
    with zipfile.ZipFile(p) as z:
        check("__main__.py" in z.namelist(),f"Expected a Python zipapp: {p}")
    return p,digest(p.read_bytes())


def execute(opts):
    plan,fixtures,archive=load_package()
    case_ids=sorted(set(opts.case) or plan["cases"])
    check(set(case_ids)<=plan["cases"].keys(),"Unknown case ID")
    cases={cid:plan["cases"][cid] for cid in case_ids}
    keys=sorted({v["run_key"] for c in cases.values() for v in c["conditions"]+c["controls"]})
    engine,engine_pin=check_engine(opts.engine)
    baseline,base_pin=(check_engine(opts.baseline) if opts.baseline else (None,plan["baseline_sha256"]))
    output=opts.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    tmp,blobs=output/"tmp",output/"blobs"
    tmp.mkdir()
    blobs.mkdir()
    store=BlobStore(blobs,archive)
    variation={p["run_key"]:p for p in plan["variation"]}
    def execute_one(k):
        r=plan["recipes"][k]
        try:
            a=run_engine(baseline,r,fixtures,tmp,store,opts.timeout) if baseline else plan["baseline"][k]
            b=run_engine(engine,r,fixtures,tmp,store,opts.timeout)
            status,fields=classify(a,b,store.read)
            bounded=(status=="requires_review" and k in variation and
                     matches_control_scope(a,b,fields,variation[k],store.read))
            return dict(run_key=k,comparison=status,changed_fields=fields,within_documented_variation=bounded,
                        baseline=a,candidate=b)
        except (OSError,ValueError,KeyError,TypeError,RuntimeError) as exc:
            return dict(run_key=k,comparison="runner_error",error=f"{type(exc).__name__}: {exc}")
    statuses={}
    bounded=set()
    exits=Counter()
    with (output/"runs.jsonl").open("xb") as handle,ThreadPoolExecutor(max_workers=opts.jobs) as pool:
        for row in pool.map(execute_one,keys):
            handle.write(encode(row)+b"\n")
            handle.flush()
            statuses[row["run_key"]]=row["comparison"]
            if row.get("within_documented_variation"):
                bounded.add(row["run_key"])
            if "candidate" in row:
                exits[str(row["candidate"]["exit"])]+=1
    if not any(tmp.iterdir()):
        tmp.rmdir()
    original={r["run_key"] for c in cases.values() for r in c["conditions"]}
    controlled={r["basis"]:r["run_key"] for c in cases.values() for r in c["controls"]}
    explained={k for k in bounded if statuses[controlled[k]] in EQUAL}
    unresolved=sorted(k for k,v in statuses.items() if v not in EQUAL and k not in explained)
    with (output/"cases.jsonl").open("xb") as handle:
        for cid,c in cases.items():
            handle.write(encode(dict(case_id=cid,**c,run_comparisons={r["run_key"]:statuses[r["run_key"]]
                                     for r in c["conditions"]+c["controls"]}))+b"\n")
    changed_engine=digest(engine.read_bytes())!=engine_pin or bool(baseline and digest(baseline.read_bytes())!=base_pin)
    summary=dict(cases=len(cases),original_conditions=len(original),control_conditions=len(keys)-len(original),
                 baseline_source="live_engine" if baseline else "archived_3.1.0",baseline_sha256=base_pin,
                 engine_sha256=engine_pin,playlist_sha256=PACK_SHA,engine_changed_during_run=changed_engine,
                 original_comparisons=dict(Counter(statuses[k] for k in original)),
                 control_comparisons=dict(Counter(statuses[k] for k in set(keys)-original)),
                 controlled_variations=sorted(explained),requires_review=unresolved,
                 controls={k:dict(original=statuses[k],control_key=v,control=statuses[v]) for k,v in controlled.items()},
                 candidate_exit_codes=dict(exits),jobs=opts.jobs,timeout_s=opts.timeout)
    (output/"summary.json").write_bytes(encode(summary)+b"\n")
    print(json.dumps({k:v for k,v in summary.items() if k!="controls"},ensure_ascii=False))
    return int(changed_engine or bool(unresolved))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version-comparison", action="store_true", required=True,
                   help="Explicitly choose the implementation-version comparison")
    p.add_argument("--engine",type=Path,required=True,help="Candidate .pyz")
    p.add_argument("--baseline",type=Path,help="Live baseline .pyz (default: stored 3.1.0)")
    p.add_argument("--output",required=True,type=Path,help="New result directory")
    p.add_argument("--case",action="append",default=[],help="Run just this case, including its controls; repeatable")
    p.add_argument("--jobs",type=int,default=4)
    p.add_argument("--timeout",type=float,default=30)
    opts=p.parse_args()
    if not 1<=opts.jobs<=32 or not 0<opts.timeout<86400:
        p.error("Expected 1..32 jobs and a finite positive timeout below one day")
    try:
        return execute(opts)
    except (OSError,ValueError,zipfile.BadZipFile) as exc:
        p.exit(2,f"{p.prog}: {exc}\n")


if __name__=="__main__":
    if sys.argv[1:2]==["_clock"]:
        fixed_clock(Path(sys.argv[2]).resolve(),sys.argv[3:])
    else:
        raise SystemExit(main())
