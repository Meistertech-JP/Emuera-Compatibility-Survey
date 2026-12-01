"""Run the preserved uninstrumented and instrumented clock fixtures on both PyEmuera builds."""
from datetime import datetime,timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
CASE="P37_LIVE_CLOCK_FORMAT_20261112"
INDEX="evidence/p37-current-clock/index.json"
PINS={"3.0.0":"8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
      "c038bb81":"c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"}
NUMBER=re.compile(r"(?m)^([0-9]{17}),0,0,0,0,0,0\r?$")
FORMATTED=re.compile(r"(?m)^([0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}),\r?$")


def pin(raw):
    return sha256(raw).hexdigest()


def extract(text,before,after):
    raw_number,=NUMBER.findall(text)
    raw_text,=FORMATTED.findall(text)
    numeric=datetime.strptime(raw_number,"%Y%m%d%H%M%S%f")
    formatted=datetime.strptime(raw_text,"%Y/%m/%d %H:%M:%S")
    assert before-timedelta(milliseconds=1)<=numeric<=after
    assert before.replace(microsecond=0)<=formatted<=after.replace(microsecond=0)
    return {"RESULT_0":raw_number,"RESULT_1_to_6":[0]*6,"RESULTS_0":raw_text,"RESULTS_1":"",
            "before_local":before.isoformat(),"after_local":after.isoformat(),
            "each_value_in_own_launch_window":True}


def main(archive, release, candidate,output):
    engines={"3.0.0":release,"c038bb81":candidate}
    assert {k:pin(p.read_bytes()) for k,p in engines.items()}==PINS
    env={k:v for k,v in os.environ.items() if k not in {"PYTHONHOME","PYTHONPATH","PYTHONIOENCODING","PYTHONUTF8"}}
    with ZipFile(archive) as z:
        m={x["path"]:x for x in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def read(name,expected=None):
            raw=z.read(name)
            assert pin(raw)==m[name]["sha256"] and len(raw)==m[name]["size"]
            assert expected is None or pin(raw)==expected
            return raw
        index=json.loads(read(INDEX))
        original=index["cases"][CASE]
        files={k:read(v["path"],v["sha256"]) for k,v in original["files"].items()}
        stored=original["runs"]["Native"]["observation"]
        native=extract(files["Native.log"].decode("utf16"),datetime.fromisoformat(stored["before_local"]),datetime.fromisoformat(stored["after_local"]))
        assert native==stored
    assert files["instrumented"]==files["original"].replace(b"QUIT",b"OUTPUTLOG\r\nQUIT")
    output.mkdir()
    runs={}
    for engine_name,engine in engines.items():
        for source_name in ("original","instrumented"):
            place=output/"runs"/engine_name/source_name
            (place/"ERB").mkdir(parents=True)
            (place/"CSV").mkdir()
            erb=place/"ERB/P37.ERB"
            erb.write_bytes(files[source_name])
            (place/"emuera.config").write_bytes(files["config"])
            start=datetime.now()
            result=subprocess.run([sys.executable,"-I","-B",str(engine),".","--debug"],cwd=place,env=env,
                                  input=b"",capture_output=True,timeout=20,check=False)
            end=datetime.now()
            assert result.returncode==0
            observed=extract(result.stdout.decode("cp932"),start,end)
            if source_name=="instrumented":
                log=(place/".pyemuera/logs/emuera.log").read_bytes()
                assert observed==extract(log.decode("utf16"),start,end)
            else:
                assert not (place/".pyemuera/logs/emuera.log").exists()
            streams={"stdout":result.stdout,"stderr":result.stderr}
            for name,raw in streams.items():
                (place/(name+".bin")).write_bytes(raw)
            assert erb.read_bytes()==files[source_name] and (place/"emuera.config").read_bytes()==files["config"]
            runs[f"{engine_name}/{source_name}"]={"observation":observed,
                                                 "stream_sha256":{name:pin(raw) for name,raw in streams.items()}}
    report={"survey_sha256":pin(archive.read_bytes()),"engines":PINS,"case":CASE,"native_saved":native,"runs":runs,
            "historical_receipt_and_settings_verified":False,
            "scope":"The published fixed configuration was used in the four new CLI runs. Each sample is evaluated against its own run window. Saved Native execution used the separately instrumented input."}
    (output/"readback.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(len(runs),report["scope"])

if __name__=="__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
