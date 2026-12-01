"""Replay the isolated corrected-observer cases from the pinned archived fixture."""
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent
GROUP="evidence/opretry267-historical/index.json"


def sha(raw):
    return sha256(raw).hexdigest()


def decode(raw):
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "cp932")


def markers(raw):
    return [line for line in decode(raw).splitlines() if line.startswith(("REVIEW ","EVENT "))]


def replay(survey, public, candidate, output):
    native_pin="14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
    public_pin="8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"
    candidate_pin="c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"
    assert sha(public.read_bytes())==public_pin and sha(candidate.read_bytes())==candidate_pin
    output.mkdir()
    records={}
    with ZipFile(survey) as z:
        assets={row["path"]:row for row in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def read(ref):
            path=ref["path"]
            raw=z.read(path)
            assert len(raw)==assets[path]["size"] and sha(raw)==ref["sha256"]==assets[path]["sha256"]
            return raw
        cases=json.loads(z.read(GROUP))["cases"]
        for cid,row in cases.items():
            native1,native2,old=[row["runs"][role] for role in ("native-01","native-02","public-01")]
            assert native1["engine_sha256"]==native2["engine_sha256"]==native_pin and old["engine_sha256"]==public_pin
            original=read(native1["outputs"]["emuera.log"])
            assert original==read(native2["outputs"]["emuera.log"])
            expected=row["comparison"]
            assert markers(original)==expected["native_markers"]
            archived_public={ch:read(old["outputs"][f"verified.{ch}.bin"]) for ch in ("stdout","stderr")}
            inputs={name:read(ref) for name,ref in row["inputs"].items()}
            assert set(inputs)=={"emuera.config","ERB/REVIEW.ERB","ERB/REVIEW.ERH"}
            env={k:v for k,v in os.environ.items() if k not in {"PYTHONPATH","PYTHONUTF8","PYTHONHOME","PYTHONIOENCODING"}}
            observed={}
            for label,engine in (("public",public),("candidate",candidate)):
                folder=output/cid/label
                (folder/"CSV").mkdir(parents=True)
                for name,raw in inputs.items():
                    path=PurePosixPath(name)
                    assert not path.is_absolute() and ".." not in path.parts
                    target=folder/path
                    target.parent.mkdir(exist_ok=True,parents=True)
                    target.write_bytes(raw)
                result=subprocess.run([sys.executable,"-B","-I",str(engine),".","--debug"],cwd=folder,env=env,input=b"",
                                      capture_output=True,timeout=45,check=False)
                streams={"stdout":result.stdout,"stderr":result.stderr}
                for key,buf in streams.items():
                    (folder/(key+".bin")).write_bytes(buf)
                assert all((folder/name).read_bytes()==raw for name,raw in inputs.items())
                err=re.search(r"(?m)^(?:ERB/)?REVIEW\.ERB:(\d+): (\w+): ([^\r\n]+)",decode(result.stderr))
                observed[label]={"markers":markers(result.stdout),"exit_code":result.returncode,
                                 "stopline":int(err[1]) if err else None,
                                 "diagnostic":err[3] if err else None,
                                 "stream_sha256":{key:sha(buf) for key,buf in streams.items()},
                                 "archived_public_streams_equal":streams==archived_public}
            current=observed["candidate"]
            line=expected["native_first_fault_line"]
            native_diag=re.search(r"(?m)^エラー内容：([^\r\n]+)",decode(original))
            observations_eq={"markers":current["markers"]==expected["native_markers"],
                             "stopline":current["stopline"]==line,
                             "diagnostic_body":current["diagnostic"]==(native_diag[1] if native_diag else None),
                             "exit_consistent_with_markers":current["exit_code"]==(1 if line else 0)}
            records[cid]={"original_id":row["original_case_id"],"historical_verdict":row["original_verdict"],
                          "corrected_observer_verdict":row["historical_verdict"],"native":expected,"observed":observed,
                          "current_comparisons":observations_eq,
                          "native_diagnostic":native_diag[1] if native_diag else None}
            print(cid,observed["public"]["archived_public_streams_equal"], observations_eq)
    assert len(records)==10
    report={"survey_sha256":sha(survey.read_bytes()),"candidate_pyz_sha256":candidate_pin,"cases":records}
    (output/"readback.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    replay(*[Path(p).resolve() for p in sys.argv[1:]])
