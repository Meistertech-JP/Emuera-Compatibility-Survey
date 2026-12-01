"""Verify historical logs and replay the four shared fixtures on both CLI binaries."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
GROUPED = "evidence/grouped-fixture-inputs-178/"
PAIRED = "evidence/paired-launch-replays-20261127/index.json"
NEW = "cb96d06f2aa5c586b4960ce461396bbc6539395ec5aa2b70dd1783f6ed113ceb"

def digest(blob):
    return sha256(blob).hexdigest()

def fragments(value):
    if isinstance(value,str):
        yield value
    else:
        assert isinstance(value,list)
        for item in value:
            yield from fragments(item)

def observes_selection(value,text):
    cursor=0
    for expected in fragments(value):
        found=text.find(expected,cursor)
        if found < 0:
            return False
        cursor=found+len(expected)
    return True

def verify(archive, engines, destination):
    with ZipFile(archive) as package:
        manifest={row["path"]:row for row in json.loads(package.read("manifests/public-file-set.json"))["files"]}
        def checked(path, expected=None):
            raw=package.read(path)
            pin=digest(raw)
            assert pin==manifest[path]["sha256"] and len(raw)==manifest[path]["size"]
            assert expected is None or pin==expected, path
            return raw
        source=json.loads(checked(GROUPED+"index.json"))["cases"]
        paired={cid:row["comparison"] for cid,row in json.loads(checked(PAIRED))["cases"].items()
                if row["family"]=="grouped81_exact_input_replay"}
        assert source.keys()==paired.keys() and len(source)==81
        outputs={}
        used={}
        for cid, compare in paired.items():
            batch=compare["batch"]
            ref=compare["run_record"]
            if batch in used:
                assert used[batch]==ref
                continue
            used[batch]=ref
            launch=json.loads(checked(ref["path"],ref["sha256"]))
            inputs={}
            for name,pin in launch["inputs"].items():
                member=PurePosixPath(name)
                assert not member.is_absolute() and ".." not in member.parts
                inputs[name]=checked(pin["path"],pin["sha256"])
            def read_streams(side):
                return {key:checked(entry["path"],entry["sha256"]) for key,entry in launch["streams"][side].items()}
            refs={side:read_streams(side) for side in ("3.0.0","3.1.0.dev1","native")}
            saved={side:checked(launch["saved_"+side]["path"],launch["saved_"+side]["sha256"]) for side in ("native","public")}
            assert saved["native"]==refs["native"]["outputlog"]
            saved_public_history_exact = saved["public"]==refs["3.0.0"]["outputlog"]
            assert launch["cli_arguments"]==["-I","-X","utf8","<pyz>","--debug","."]
            assert launch["cli_stdin_hex"]==""
            actual={}
            for side,engine in engines.items():
                pin=NEW if side=="3.1.0.dev1" else launch["engine_sha256"][side]
                assert digest(engine.read_bytes())==pin
                folder=destination/batch/side
                folder.mkdir(parents=True)
                (folder/"CSV").mkdir()
                for name,raw in inputs.items():
                    path=folder/name
                    path.parent.mkdir(exist_ok=True,parents=True)
                    path.write_bytes(raw)
                env={k:v for k,v in os.environ.items() if k not in {"PYTHONPATH","PYTHONUTF8","PYTHONIOENCODING"}}
                cp=subprocess.run([sys.executable,"-I","-X","utf8",str(engine),"--debug","."],cwd=folder,
                                  env=env,input=b"",capture_output=True,timeout=30,check=False)
                streams={"stdout":cp.stdout,"stderr":cp.stderr,
                         "outputlog":(folder/".pyemuera/logs/emuera.log").read_bytes()}
                for name,raw in streams.items():
                    (folder/(name+".bin")).write_bytes(raw)
                actual[side]={"streams":streams,"entrypoint":pin,"exit":cp.returncode,
                              "same_as_packaged_prior_bytes":{key:raw==refs[side][key] for key,raw in streams.items()}}
                assert cp.returncode==0
                if side=="3.0.0":
                    assert all(actual[side]["same_as_packaged_prior_bytes"].values())
            outputs[batch]={"saved":saved,"previous":refs,"actual":actual,"inputs":launch["inputs"],
                            "native_natural_exit_observed":launch["native_termination"]=="natural_exit",
                            "saved_public_history_exact":saved_public_history_exact}
        selected={}
        for cid,row in paired.items():
            context=outputs[row["batch"]]
            proofs={}
            for side,key in (("native","saved_native"),("public","saved_public")):
                raw=context["saved"][side]
                encoding = "utf-16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "cp932"
                assert observes_selection(row[key],raw.decode(encoding)), (cid,side)
                rel=source[cid]["inputs"]
                assert all(any(pin["sha256"]==entry["sha256"] for pin in context["inputs"].values()) for entry in rel)
            for side in ("3.0.0","3.1.0.dev1"):
                observation=row["new"][side]
                raw=context["actual"][side]["streams"]["outputlog"]
                assert observes_selection(observation,raw.decode("utf-16")),(cid,side)
                proofs[side]=observation
            selected[cid]={"historical_verdict":source[cid]["historical_verdict"],"batch":row["batch"],
                           "saved_native":row["saved_native"],"saved_public":row["saved_public"],
                           "cli_selected":proofs}
        assert len(outputs)==4 and len(selected)==81
        runs={}
        for batch,entry in outputs.items():
            runs[batch]={"inputs":entry["inputs"],"saved_public_history_exact":entry["saved_public_history_exact"],"native_natural_exit_observed":entry["native_natural_exit_observed"],
                         "cli":{side:{**{k:v for k,v in arm.items() if k!="streams"},
                                      "stream_sha256":{k:digest(raw) for k,raw in arm["streams"].items()}}
                                for side,arm in entry["actual"].items()}}
        return {"survey_sha256":digest(archive.read_bytes()),"cases":selected,"batches":runs,
                "counts":dict(Counter(row["batch"] for row in selected.values())),
                "scope":"Current CLI replays and actual historical Native/CLI selections. Natural Native exit is outside the observations."}

if __name__=="__main__":
    assert __debug__
    archive,public,candidate=map(lambda p:Path(p).resolve(strict=True),sys.argv[1:4])
    placement=Path(sys.argv[4]).resolve()
    placement.mkdir()
    report=verify(archive,{"3.0.0":public,"3.1.0.dev1":candidate},placement)
    (placement/"readback.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(report["counts"])
