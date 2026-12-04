"""Execute identical, hash-checked fixture recipes on two pinned zipapps."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import threading
import time

PINS = {"3.1.0": "0774be7754c861ad67930548a8cbb3746b7a41dfa7b12a362f9928b770ac9d1c",
        "3.2.0": "2e06e83a32eb12425c58f04f552d41ec2a02de3eb7ada7079168f59616d32bca"}
MAX_OUTPUT = 12 * 1024 * 1024
lock = threading.Lock()


def safe(root, name):
    parts = PurePosixPath(name).parts
    if not parts or ".." in parts or ":" in name or "\\" in name or PurePosixPath(name).is_absolute():
        raise ValueError(f"Unsafe relative path {name!r}")
    path = root.joinpath(*parts)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Path escapes root")
    return path


def digest(data):
    return sha256(data).hexdigest()


def blob(store, raw):
    pin=digest(raw)
    path=store/(pin+".gz")
    with lock:
        if not path.exists():
            path.write_bytes(gzip.compress(raw, compresslevel=4, mtime=0))
    return {"sha256":pin,"bytes":len(raw)}


def invoke(game, scratch, side, app, recipe, data, args):
    game.mkdir()
    (game/"CSV").mkdir()
    for name,raw in data.items():
        target=safe(game,name)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
    for name in recipe["empty_dirs"]:
        safe(game,name).mkdir(parents=True,exist_ok=True)
    env={k:v for k,v in os.environ.items() if k.upper() in
         {"SYSTEMROOT","WINDIR","SYSTEMDRIVE","COMSPEC","PATHEXT","PATH","TEMP","TMP","NUMBER_OF_PROCESSORS","PROCESSOR_ARCHITECTURE"}}
    env.update(USERPROFILE=str(scratch), HOME=str(scratch), PYTHONDONTWRITEBYTECODE="1")
    argv=recipe["arguments"]
    flags=recipe['python_flags']
    if flags not in ([], ['-X','utf8']) or any(a.startswith('--') and a not in
            {'--debug','--inputs','--check','--no-wait','--wait','--layout','--encoding','--save-format','--seed','--max-steps'} for a in argv):
        raise ValueError("Unknown CLI option in recipe")
    wrapper=[str(Path(__file__).with_name("fixed_clock.py").resolve())] if recipe.get("clock_control") else []
    command=[sys.executable,"-I","-B",*flags,*wrapper,str(app),*argv]
    files=[scratch/(side+"-"+n) for n in ("stdout","stderr")]
    state="exit"
    t0=time.monotonic()
    with files[0].open("wb") as stdout, files[1].open("wb") as stderr:
        payload=bytes.fromhex(recipe['stdin_hex'])
        if len(payload)>4096: raise ValueError("Large staged input requires its own controller")
        with subprocess.Popen(command,cwd=game, stdin=subprocess.PIPE,stdout=stdout,stderr=stderr,env=env) as proc:
            try:
                proc.stdin.write(payload)
                proc.stdin.close()
            except BrokenPipeError:
                pass
            while proc.poll() is None:
                if time.monotonic()-t0>args.timeout or any(f.stat().st_size>MAX_OUTPUT for f in files):
                    state="timeout" if time.monotonic()-t0>args.timeout else "output_limit"
                    proc.kill()
                    break
                time.sleep(.12)
            code=proc.wait()
    streams={}
    for name,path in zip(("stdout","stderr"),files):
        with path.open("rb") as f:
            raw=f.read(MAX_OUTPUT)
        streams[name]=blob(args.out/"blobs",raw)
        if path.stat().st_size>MAX_OUTPUT:state="output_limit"
    changed={}
    lowered={n.lower():digest(d) for n,d in data.items()}
    directories=[]
    for p in sorted(game.rglob("*")):
        name=p.relative_to(game).as_posix()
        if p.is_dir():
            directories.append(name)
        elif p.is_file():
            raw=p.read_bytes()
            if lowered.get(name.lower())!=digest(raw):
                changed[name]=blob(args.out/"blobs",raw)
            lowered.pop(name.lower(),None)
    return {"termination":state,"exit":code,"streams":streams,"written":changed,"removed":sorted(lowered),
            "directories":directories,"elapsed_s":round(time.monotonic()-t0,3)}


def comparable(result):
    return {k:v for k,v in result.items() if k!='elapsed_s'}


def run_pair(key,recipe,args,apps):
    receipt=args.out/'pairs'/(key+'.json')
    if receipt.exists():return json.loads(receipt.read_bytes())
    data={}
    for name,ref in recipe['files'].items():
        raw=safe(args.survey,ref['path']).read_bytes()
        if digest(raw)!=ref['sha256']:raise ValueError(f"Source digest mismatch: {ref['path']}")
        data[name]=raw
    both={}
    with tempfile.TemporaryDirectory(dir=args.out/"tmp") as tmp:
        scratch=Path(tmp)
        for side,app in apps.items():
            game=scratch/"game"
            both[side]=invoke(game,scratch,side,app,recipe,data,args)
            if side=="3.1.0":game.rename(scratch/"finished-310")
    a,b=both.values()
    state="not_completed" if any(v["termination"]!="exit" for v in (a,b)) else (
        "identical" if comparable(a)==comparable(b) else "differs")
    report={"run_key":key,"pair_status":state,"results":both}
    tmpfile=receipt.with_suffix('.tmp')
    tmpfile.write_text(json.dumps(report,ensure_ascii=False,separators=(",",":")), encoding="utf8")
    tmpfile.replace(receipt)
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('survey','recipes','baseline','candidate','out'):
        p.add_argument(n,type=Path)
    p.add_argument('--workers',type=int,default=8)
    p.add_argument('--timeout',type=int,default=15)
    args=p.parse_args()
    args.out=args.out.resolve()
    apps={k:path.resolve() for k,path in zip(PINS,(args.baseline,args.candidate))}
    for side,app in apps.items():
        if digest(app.read_bytes())!=PINS[side]:raise ValueError(f"{side} SHA mismatch")
    for d in ('tmp','pairs','blobs'):
        (args.out/d).mkdir(parents=True,exist_ok=True)
    plan=json.loads(args.recipes.read_bytes())
    import collections
    count=collections.Counter()
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs={pool.submit(run_pair,k,v,args,apps):k for k,v in plan.items()}
        for i,f in enumerate(as_completed(jobs),1):
            try:count[f.result()['pair_status']]+=1
            except Exception as exc:
                count['runner_error']+=1
                print(jobs[f],str(exc),flush=True)
            if i%100==0 or i==len(jobs):
                print(i,len(jobs),dict(count),flush=True)
    if count['runner_error']:raise SystemExit(1)


if __name__=='__main__':
    main()


