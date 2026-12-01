"""Replay the one preserved PRINTKD212 fixture on both sealed PyEmuera engines."""
from hashlib import sha256
import json,os
from pathlib import Path
import subprocess,sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
GROUP="evidence/print-kd-shared-82-20261117/"
LEGACY="evidence/printkd212-c212-historical/"
ENGINE_PINS={"public":"8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
             "candidate":"c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"}
NATIVE="14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"


def sha(raw):
    return sha256(raw).hexdigest()


def main(survey,public,candidate,output):
    engines={"public":public,"candidate":candidate}
    assert {key:sha(p.read_bytes()) for key,p in engines.items()}==ENGINE_PINS
    output.mkdir()
    with ZipFile(survey) as z:
        manifest={r["path"]:r for r in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def member(path,reference=None):
            data=z.read(path)
            assert (sha(data),len(data))==(manifest[path]["sha256"],manifest[path]["size"])
            if reference is not None:
                assert sha(data)==reference["sha256"] and len(data)==reference["size"]
            return data
        def get(ref):
            return member(GROUP+ref["path"],ref)
        batch,=json.loads(member(GROUP+"index.json"))["batches"]
        archival=json.loads(member(LEGACY+"index.json"))
        indexed={m["mode"]:m for m in batch["modes"]}
        assert set(indexed)=={"native-01","native-02","py"}
        fixture = {name:get(indexed["py"][key]) for name,key in (("ERB/SEARCHBOUND01.ERB","fixture"),("emuera.config","config"))}
        expected_inputs={name:sha(data) for name,data in fixture.items()}
        native_logs=[]
        for key in ("native-01","native-02"):
            mode=indexed[key]
            receipt=json.loads(get(mode["receipt"]))
            assert receipt["native_exe_sha256"]==NATIVE and not receipt["process_exited_after_5s"]
            assert get(mode["fixture"])==fixture["ERB/SEARCHBOUND01.ERB"] and get(mode["config"])==fixture["emuera.config"]
            assert (receipt["fixture_sha256"],receipt["config_sha256"])==tuple(expected_inputs.values())
            native=get(mode["outputs"]["history"])
            assert sha(native)==receipt["history_sha256"]
            native_logs.append(native)
        assert native_logs[0]==native_logs[1]
        old=indexed["py"]
        receipt=json.loads(get(old["receipt"]))
        assert receipt["public_pyz_sha256_before"]==receipt["public_pyz_sha256_after"]==ENGINE_PINS["public"]
        assert receipt["inputs_before"]==receipt["inputs_after"]==expected_inputs
        saved={key:get(ref) for key,ref in old["outputs"].items()}
        assert all(sha(data)==receipt[key+"_sha256"] for key,data in saved.items())
        err=next(ref for ref in next(iter(archival["cases"].values()))["outputs"]["PyEmuera"] if ref["file"].endswith("stderr.bin"))
        saved["stderr"]=member(LEGACY+err["file"])
        assert sha(saved["stderr"])==err["sha256"]
        runs={}
        env={k:v for k,v in os.environ.items() if k not in {"PYTHONPATH","PYTHONHOME","PYTHONUTF8","PYTHONIOENCODING"}}
        for role,engine in engines.items():
            folder=output/role
            (folder/"CSV").mkdir(parents=True)
            for name,raw in fixture.items():
                dst=folder/name
                dst.parent.mkdir(exist_ok=True,parents=True)
                dst.write_bytes(raw)
            proc=subprocess.run([sys.executable,"-I","-B",str(engine),".","--debug"],cwd=folder,env=env,
                                input=b"",capture_output=True,timeout=45,check=False)
            history=folder/".pyemuera/logs/emuera.log"
            assert history.is_file()
            streams={"stdout":proc.stdout,"stderr":proc.stderr,"history":history.read_bytes()}
            for key,raw in streams.items():
                (folder/(key+".bin")).write_bytes(raw)
            assert all((folder/name).read_bytes()==raw for name,raw in fixture.items())
            runs[role]={"exit_code":proc.returncode,"stream_sha256":{k:sha(raw) for k,raw in streams.items()},
                        "public_3_0_stream_matches":{k:raw==saved[k] for k,raw in streams.items()}}
        report={"survey_sha256":sha(survey.read_bytes()),"engines":ENGINE_PINS,"native_log_sha256":sha(native_logs[0]),
                "fixture_sha256":expected_inputs,"cases_in_grouped_historical_record":len(archival["cases"]),
                "runs":runs,"public_archived_exit":receipt["verified_returncode"]}
    (output/"replay.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(json.dumps(report))


if __name__=="__main__":
    assert __debug__
    main(*(Path(p).resolve() for p in sys.argv[1:]))
