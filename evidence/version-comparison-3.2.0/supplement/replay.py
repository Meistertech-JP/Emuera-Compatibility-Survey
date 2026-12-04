"""Replay the public subset locally using the two pinned engines. Python 3.12/Windows."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--survey",type=Path,default=Path(__file__).resolve().parents[3])
    parser.add_argument("--engine310",type=Path,required=True)
    parser.add_argument("--engine320",type=Path,required=True)
    parser.add_argument("--runtime-zip",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--only",choices=("cli","gui","all"),default="all")
    a=parser.parse_args()
    pins={"310":"0774be7754c861ad67930548a8cbb3746b7a41dfa7b12a362f9928b770ac9d1c","320":"2e06e83a32eb12425c58f04f552d41ec2a02de3eb7ada7079168f59616d32bca"}
    engines={"310":a.engine310.resolve(strict=True),"320":a.engine320.resolve(strict=True)}
    for ver,engine in engines.items():
        if hashlib.sha256(engine.read_bytes()).hexdigest()!=pins[ver]:parser.error("Wrong engine for "+ver)
    if os.name!="nt":parser.error("The recorded host and redirected output use Windows")
    if a.output.exists():parser.error("Choose a new output directory")
    work=a.output.resolve();work.mkdir(parents=True)
    survey=a.survey.resolve(strict=True)
    source=Path(__file__).resolve().parent/"harness"
    for script in source.glob("*.py"):shutil.copyfile(script,work/script.name)
    options=dict(survey=str(survey),engines={v:str(p) for v,p in engines.items()})
    (work/"settings.json").write_text(json.dumps(options),encoding="utf8")
    temp=work/"temp";temp.mkdir()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",TEMP=str(temp),TMP=str(temp),TMPDIR=str(temp))
    def command(args):
        subprocess.run([sys.executable,"-B","-S",*args],cwd=work,env=env,check=True)
    if a.only in ("all","cli"):
        bundle=source.parent
        recipes={};sources={}
        blobs=work/"blobs";blobs.mkdir()
        with zipfile.ZipFile(bundle/"fixtures.zip") as archive:
            for line in (bundle/"supplemental-modes.jsonl").read_bytes().splitlines():
                mode=json.loads(line)
                if mode["status"]!="both_cli_observed":continue
                files=recipes[mode["mode"]]={}
                for name,f in mode["frozen_inputs"].items():
                    h=f["sha256"];data=archive.read(h)
                    if hashlib.sha256(data).hexdigest()!=h or len(data)!=f["size"]:raise ValueError(name)
                    if not (work/name).resolve().is_relative_to(work):raise ValueError(name)
                    (blobs/h).write_bytes(data);files[name]={"input":True,"sha256":h};sources[h]=h
        (work/"recovered.json").write_text(json.dumps(sources),encoding="utf8")
        (work/"frozen-recipes.json").write_text(json.dumps(recipes),encoding="utf8")
        command(["cli_probe.py","supplement"])
        command(["cli_probe.py","controls"])
    if a.only in ("all","gui"):
        if hashlib.sha256(a.runtime_zip.read_bytes()).hexdigest()!="059a328dfd47ce46d975c3670ca5cd3c942fbe278014c0fa7de0687d4a83d478":raise ValueError("Wrong runtime ZIP")
        with zipfile.ZipFile(a.runtime_zip) as z:
            if hashlib.sha256(z.read("PyEmuera.pyz")).hexdigest()!=pins["320"]:raise ValueError("Wrong runtime ZIP")
            for name in z.namelist():
                if name=="tools/__init__.py" or (name.startswith("tools/reference_gui/") and name.endswith(".py")):
                    target=(work/"host"/name).resolve()
                    if not target.is_relative_to(work/"host"):raise ValueError(name)
                    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(name))
        command(["private_desktop.py","suites"])

if __name__=="__main__":main()
