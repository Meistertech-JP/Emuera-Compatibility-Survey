"""Compare the current standalone pyz to the saved isolated PRINTVKW/PRINTVDW observations."""
from hashlib import sha256
import json
from pathlib import Path
from datetime import datetime, timezone
import os
import re
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

def replay(case, fixture, options, stdin, pyz, out):
    # Engine filenames can coincide. Isolate every process in a fresh directory.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(prefix="wait-replay-", dir=out) as work:
        root = Path(work)
        (root / "CSV").mkdir()
        for name, raw in fixture.items():
            path = root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(raw)
        env = {k:v for k,v in os.environ.items() if k not in {"PYTHONHOME","PYTHONUTF8","PYTHONPATH","PYTHONIOENCODING"}}
        start = datetime.now(timezone.utc).isoformat()
        result = subprocess.run([sys.executable,"-I","-B",str(pyz),*options], cwd=root,
                                env=env,input=stdin,capture_output=True,timeout=25,check=False)
        end = datetime.now(timezone.utc).isoformat()
        history = (root / ".pyemuera/logs/emuera.log").read_bytes()
        return result.returncode, {"stdout":result.stdout,"stderr":result.stderr,"history":history}, start, end


GROUP="evidence/printwait-resumption-followup/"
PINS={
    "public":"8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "candidate":"c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff",
}


def digest(raw):
    return sha256(raw).hexdigest()


def markers(text, prompted=False):
    lines=text.splitlines()
    if prompted:
        lines=[line.removeprefix("> ") for line in lines]
    return [line for line in lines if re.match(r"^(?:BEFORE_|AFTER_|FIRST_TERM_)",line)]


def main():
    survey, public, candidate, out = (Path(arg).resolve() for arg in sys.argv[1:])
    paths = {"public": public, "candidate": candidate}
    assert all(digest(p.read_bytes())==PINS[k] for k,p in paths.items())
    out.mkdir()
    result={}
    with ZipFile(survey) as source, ZipFile(out/"raw-streams.zip","x",ZIP_DEFLATED) as records:
        doc=json.loads(source.read(GROUP+"index.json"))
        assert len(doc["cases"])==2

        tracked={row["path"]:row for row in json.loads(source.read("manifests/public-file-set.json"))["files"]}

        def checked(ref):
            path = GROUP+ref["file"]
            raw=source.read(path)
            assert len(raw)==tracked[path]["size"] and digest(raw)==ref["sha256"]==tracked[path]["sha256"]
            return raw

        for case,row in doc["cases"].items():
            inst=row["instrumented_fixture"]
            cfg,= [ref for ref in row["inputs"] if ref["file"].endswith(".config")]
            fixture={f"ERB/{case}.ERB":checked(inst),"emuera.config":checked(cfg)}
            native={name:[] for name in ("before","after")}
            for ref in row["followup_outputs"]["Emuera"]:
                phase=ref["file"].rsplit("-",1)[-1].removesuffix(".log")
                native[phase].append(checked(ref).decode("utf-16"))
            assert all(len(v)==2 and v[0]==v[1] for v in native.values())
            assert len(markers(native["before"][0]))==1
            expected=markers(native["after"][0])
            assert len(expected)==4 and expected[-1]=="FIRST_TERM_SIDE_EFFECT"
            assert f"{case}.ERBの9行目でエラーが発生しました" in native["after"][0]
            results={}
            for side in ("public","candidate"):
                for name,stdin in (("eof",b""),("enter",b"\n")):
                    rc,streams,begin,end=replay(case,fixture,["--debug","."],stdin,paths[side],out)
                    assert rc==1
                    stdout=streams["stdout"].decode("cp932")
                    stderr=streams["stderr"].decode("cp932")
                    if name=="eof":
                        assert markers(stdout,True)==markers(native["before"][0])
                        assert f"{case}.ERB:5: E_INPUT_EOF" in stderr
                    else:
                        assert markers(stdout,True)==expected
                        assert f"{case}.ERB:9: E_ARITH:" in stderr
                    pins={k:digest(v) for k,v in streams.items()}
                    if side=="public":
                        old=row["followup"]["pyemuera_3_0"]["public-"+name]
                        assert rc==old["returncode"]
                        assert pins=={"stdout":old["stdout_sha256"],"stderr":old["stderr_sha256"],
                                      "history":old["saved_log_sha256"]}
                    for channel,raw in streams.items():
                        records.writestr(f"{case}/{side}-{name}/{channel}.bin",raw)
                    results[f"{side}-{name}"]={"exit":rc,"stdout_markers":markers(stdout,True),
                        "stream_sha256":pins,"stdin_hex":stdin.hex(),"start_utc":begin,"end_utc":end}
            result[case]={"historical_verdict":row["historical_verdict"],"native_followup_markers":expected,
                          "native_natural_exit_observed":False,"fixture":inst,"config":cfg,"runs":results}
    report={"survey_sha256":digest(survey.read_bytes()),"engine_sha256":PINS,"cases":result,"raw_streams_sha256":digest((out/"raw-streams.zip").read_bytes())}
    (out/"readback.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("2 cases; 8 CLI runs; archived Native continuation and stop line matched")


if __name__=="__main__":
    main()
