"""Replay five sealed display/data and training/character fixtures in parallel."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
GROUPS = ("display-data-html-batches-historical", "training-chara-batches-historical")
PINS = {"native": "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964",
        "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
        "candidate": "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"}


def sha(data):
    return sha256(data).hexdigest()


def checked_rel(name):
    rel=PurePosixPath(name)
    assert not rel.is_absolute() and ".." not in rel.parts and "\\" not in name and ":" not in name
    return rel


def staged_runs(survey):
    with ZipFile(survey) as z:
        manifest={row["path"]:row for row in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def source(path,pin=None):
            data=z.read(path)
            assert len(data)==manifest[path]["size"] and sha(data)==manifest[path]["sha256"]
            assert pin is None or sha(data)==pin
            return data

        for group in GROUPS:
            prefix=f"evidence/{group}/"
            grouped=defaultdict(dict)
            for cid,row in json.loads(source(prefix+"index.json"))["cases"].items():
                cohort=row["inputs"][0]["file"].split("/")[0]
                grouped[cohort][cid]=row
            for cohort,table in grouped.items():
                first=next(iter(table.values()))
                assert all(all(row[k]==first[k] for k in ("inputs","outputs","runs")) for row in table.values())
                assert len(first["runs"])==3
                assert all(row["engine_sha256"] == PINS["native"] and row["native_natural_exit_observed"] is False
                           for row in first["runs"][:2])
                assert first["runs"][2]["engine_sha256"]==PINS["public"]
                def fetch(item):
                    path=prefix+item["file"]
                    return source(path,item["sha256"])
                inputs={item["file"].removeprefix(cohort+"/"):fetch(item) for item in first["inputs"]}
                assert len(inputs)==len(first["inputs"])
                n1,n2=map(fetch,first["outputs"]["Emuera"])
                saved_public,=map(fetch,first["outputs"]["PyEmuera"])
                assert n1==n2
                yield cohort,group,table,inputs,n1,saved_public


def run(engine,inputs,folder):
    (folder/"CSV").mkdir(parents=True)
    for name,raw in inputs.items():
        target=folder/checked_rel(name)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
    env={key:val for key,val in os.environ.items() if key not in {"PYTHONHOME","PYTHONUTF8","PYTHONPATH","PYTHONIOENCODING"}}
    result=subprocess.run([sys.executable,"-I","-B",str(engine),".","--debug"],cwd=folder,env=env,
                          input=b"",capture_output=True,timeout=45,check=False)
    log=folder/".pyemuera/logs/emuera.log"
    observed={"stdout":result.stdout,"stderr":result.stderr}
    if log.is_file():
        observed["history"]=log.read_bytes()
    for name,raw in observed.items():
        (folder/(name+".bin")).write_bytes(raw)
    assert all((folder/checked_rel(name)).read_bytes()==raw for name,raw in inputs.items())
    return result.returncode,observed


def capture(job,public,candidate,output):
    cohort,group,table,inputs,native,saved_public=job
    trials={}
    for role,engine in (("public",public),("candidate",candidate)):
        code,streams=run(engine,inputs,output/cohort/role)
        log=streams.get("history")
        trials[role]={"exit":code,"streams":{k:sha(v) for k,v in streams.items()},
                      "history_matches_saved_public":log==saved_public,"history_matches_native":log==native}
    print(cohort,len(table),trials,flush=True)
    return cohort,{"source_group":group,"cases":list(table),"native_history_sha256":sha(native),
                   "archived_public_history_sha256":sha(saved_public),
                   "input_sha256":{name:sha(data) for name,data in inputs.items()},"trials":trials}


def main(survey,public,candidate,output):
    assert sha(public.read_bytes())==PINS["public"] and sha(candidate.read_bytes())==PINS["candidate"]
    output.mkdir()
    jobs=list(staged_runs(survey))
    assert len(jobs)==5 and sum(len(job[2]) for job in jobs)==100
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=dict(pool.map(lambda job:capture(job,public,candidate,output),jobs))
    report={"survey_sha256":sha(survey.read_bytes()),"engine_sha256":PINS,"launch_batches":results}
    (output/"replay.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    assert __debug__
    main(*(Path(name).resolve() for name in sys.argv[1:]))
