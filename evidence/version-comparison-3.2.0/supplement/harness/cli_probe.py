"""Run pinned CLIs from individual working copies. Raw streams and timings stay separate."""
import json, os, re, subprocess, sys, time
from pathlib import Path
from common import *
pins()
def run(ver,folder,game,args,stdin,limit=12,*,analysis=False,isolated=False):
    folder.mkdir(parents=True,exist_ok=True)
    prefix=["-I"] if isolated else []
    tail=args if analysis else [("." if isolated else str(game)),*args]
    cmd=[sys.executable,*prefix,"-B","-S",str(ENG[ver]),*tail]
    begin=time.monotonic()
    with (folder/"stdout.bin").open("wb") as stdout,(folder/"stderr.bin").open("wb") as stderr:
        child=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=stdout,stderr=stderr,cwd=game,env=env())
        timed_out=False
        try:child.communicate(stdin,timeout=limit)
        except subprocess.TimeoutExpired:
            timed_out=True;child.kill();child.communicate()
    rec=dict(version=ver,pin=PINS[ver],python_flags=prefix+["-B","-S"],args=[arg.replace(str(game),"{game}") for arg in tail],stdin_hex=stdin.hex(),seconds=round(time.monotonic()-begin,4),
             exit=child.returncode,timeout=timed_out,limit_seconds=limit)
    for label in ("stdout","stderr"):
        data=(folder/(label+".bin")).read_bytes()
        rec[label]=dict(bytes=len(data),sha256=sha(data))
    if analysis:
        path=game/"Analysis.log"
        rec["analysis_log"] = dict(bytes=path.stat().st_size,sha256=sha(path.read_bytes())) if path.exists() else None
    dump(folder/"run.json",rec)
    return rec
def supplemental():
    inventory=load(HERE/"frozen-recipes.json");sources=load(HERE/"recovered.json")
    for case,files in sorted(inventory.items()):
        if not all(f["sha256"] in sources for f in files.values() if f["input"]): continue
        for ver in ENG:
            d=HERE/"cli"/case/ver
            if (d/"run.json").exists():continue
            game=d/"game";(game/"csv").mkdir(parents=True)
            for name,spec in files.items():
                if spec["input"]:
                    raw=(HERE/"blobs"/spec["sha256"]).read_bytes();assert sha(raw)==spec["sha256"]
                    p=game/name;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(raw)
            analysis="_ANALYSIS_" in case
            args=["--analysis",str(game/"ERB/MAIN.ERB"),"--analysis-root",str(game),"--analysis-log",str(game/"Analysis.log")] if analysis else []
            if case.startswith("SUP_PP_DEBUG_BOTH_ON_"):args.append("--debug")
            run(ver,d,game,args,b"",analysis=analysis,isolated=case.startswith("SUP_MACRO_"))
def controls():
    cases=load(GUI/"cases.json")["cases"]
    for c in cases:
        cid=c["case_id"]
        for ver in ENG:
            d=HERE/"gui-cli"/cid/ver
            if (d/"run.json").exists():continue
            game=d/"game";prepare(c,game)
            tape=b"0\n0\n0\n" if cid in ("gui-background-clear-01","gui-button-clear-01","gui-sprite-position-01") else b"23\n0\n" if cid=="gui-button-01" else b"0\n"
            run(ver,d,game,[],tape,8)
        d=HERE/"gui-v2-310"/cid
        if not (d/"run.json").exists():
            game=d/"game";prepare(c,game)
            run("310",d,game,["--jsonl-api","--jsonl-version","2"],b"",6)
if __name__=="__main__":
    if sys.argv[1]=="controls":controls()
    else:supplemental()
