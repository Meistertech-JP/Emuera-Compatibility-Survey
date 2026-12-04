from pathlib import Path
import hashlib, json, os, shutil, sys, zipfile
HERE=Path(__file__).resolve().parent
SETTINGS=json.loads((HERE/"settings.json").read_bytes())
SURVEY=Path(SETTINGS["survey"])
ENG={k:Path(v) for k,v in SETTINGS["engines"].items()}
PINS={'310': '0774be7754c861ad67930548a8cbb3746b7a41dfa7b12a362f9928b770ac9d1c', '320': '2e06e83a32eb12425c58f04f552d41ec2a02de3eb7ada7079168f59616d32bca'}
GUI=SURVEY/"evidence/graphics-gui-observations-20261117"
def sha(b): return hashlib.sha256(b).hexdigest()
def dump(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding="utf-8")
def load(p): return json.loads(p.read_bytes())
def pins():
    for v,p in ENG.items(): assert sha(p.read_bytes())==PINS[v]
def prepare(case,game):
    for role,dest in [("fixture","ERB/SEARCHBOUND01.ERB"),("config","emuera.config")]:
        source=case[role];raw=(GUI/source["path"]).read_bytes();assert sha(raw)==source["sha256"]
        p=game/dest;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(raw)
    (game/"CSV").mkdir(exist_ok=True)
def env():
    v=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",TMP=str(HERE/"temp"),TEMP=str(HERE/"temp"),TMPDIR=str(HERE/"temp"))
    for k in list(v):
        if k.startswith("PYEMUERA_") or k in ("PYTHONIOENCODING","PYTHONUTF8"):v.pop(k)
    return v
