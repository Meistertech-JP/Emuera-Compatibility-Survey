"""Compare exact current and public VM stops against saved Native debugger observations."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
GROUP="evidence/case289-current-03/index.json"
REPLAYER="evidence/case289-exact-replays-188/replay.py"
CURRENT="c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"
PUBLIC="8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"


def digest(raw):
    return sha256(raw).hexdigest()


def main(survey,public,candidate,output_dir):
    output_dir.mkdir()
    engines={"3.0.0":public,"c038bb81":candidate}
    assert {key:digest(x.read_bytes()) for key,x in engines.items()}=={"3.0.0":PUBLIC,"c038bb81":CURRENT}
    results={}
    with ZipFile(survey) as z:
        manifest={row["path"]:row for row in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def read(path,pin=None):
            raw=z.read(path)
            assert (len(raw),digest(raw))==(manifest[path]["size"],manifest[path]["sha256"])
            assert pin is None or digest(raw)==pin
            return raw
        index=json.loads(read(GROUP))
        runner=output_dir/"archived-replayer.py"
        runner.write_bytes(read(REPLAYER))
        for case,row in index["cases"].items():
            folder=output_dir/"runs"/case
            folder.mkdir(parents=True)
            refs={ref["label"]:ref for ref in row["files"]}
            inputs={}
            for name,pin in row["inputs"].items():
                ref=refs[name]
                raw=read(ref["path"],pin)
                target=folder/name
                target.parent.mkdir(exist_ok=True,parents=True)
                target.write_bytes(raw)
                inputs[name]=pin
            native_queries=[]
            for ref in (refs[name] for name in row["native_queries"]):
                raw=read(ref["path"],ref["sha256"])
                for encoding in (("utf-16",) if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else ("utf-8-sig","cp932")):
                    try:
                        text=raw.decode(encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    raise AssertionError(ref)
                for name,val in row["selected_values"].items():
                    assert f"{name}={val}" in text or f"{name}=[{val}]" in text,(case,ref["label"],name)
                native_queries.append({"path":ref["path"],"sha256":digest(raw)})
            runners={}
            for role,engine in engines.items():
                output=subprocess.run([sys.executable,"-I","-B",str(runner),str(engine),str(folder),
                                      json.dumps(row["selected_values"])],capture_output=True,check=True,timeout=20)
                captured=json.loads(output.stdout)
                assert captured["matches_supported_native_values"] and not output.stderr
                assert captured["diagnostic"]["line"]==row["fault_line"]
                assert captured["diagnostic"]["file"]=="REVIEW.ERB"
                reference="3.1.0.dev1" if role=="c038bb81" else role
                assert captured["diagnostic"]==row["runs"][reference]["diagnostic"]
                if role=="c038bb81":
                    assert captured["diagnostic"]["message"]==row["native_diagnostic_body"]
                (folder/(role+".stdout.json")).write_bytes(output.stdout)
                runners[role]={"stdout_sha256":digest(output.stdout),"record":captured}
            results[case]={"historical_verdict":row["historical_verdict"],"stmt":row["fault_statement"],
                           "input_sha256":inputs,"native_query_refs":native_queries,"runs":runners}
            print(case,len(native_queries),runners["c038bb81"]["record"]["diagnostic"]["line"],flush=True)
    assert len(results)==3
    report={"survey_sha256":digest(survey.read_bytes()),"candidate_pyz_sha256":CURRENT,"cases":results,
            "scope":"The archived VM probe exposes post-fault state on both PyEmuera versions. Native references are saved debugger observations; this does not demonstrate the historical raw-text serialization."}
    (output_dir/"readback.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    survey, public, candidate, output_dir = map(Path, sys.argv[1:])
    main(survey.resolve(strict=True), public.resolve(strict=True),candidate.resolve(strict=True),output_dir.resolve())
