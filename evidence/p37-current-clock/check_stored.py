"""Check the P37 clock captures, fixtures, and independent launch windows."""
import json
import re
import sys
from datetime import datetime
from functools import cache
from hashlib import sha256
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

GROUP = "evidence/p37-current-clock"
INDEX = GROUP + "/index.json"
CASE = "P37_LIVE_CLOCK_FORMAT_20261112"


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(z):
    raw = z.read
    manifest = {r["path"]:(r["size"],r["sha256"]) for r in json.loads(raw("manifests/public-file-set.json"))["files"]}

    @cache
    def checked(path,pin,size):
        p = PurePosixPath(path)
        require(not p.is_absolute() and ".." not in p.parts and ":" not in path and "\\" not in path,path)
        data=raw(path)
        require((len(data),digest(data))==(size,pin)==manifest[path],path)
        return data

    def get(ref):
        return checked(ref["path"],ref["sha256"],manifest[ref["path"]][0])

    record=json.loads(raw(INDEX))
    require(set(record["cases"])=={CASE},"Case ID")
    row=record["cases"][CASE]
    observations=row["historical"]["public_observation"]
    historic=json.loads(get(observations))["records"][103]
    require(observations["pointer"]=="/records/103" and historic["id"]==CASE and historic["verdict"]==row["historical_verdict"],CASE)
    registry=json.loads(raw("results/survey.json"))["main_scenarios"][132]
    require(registry["case_id"]==CASE and registry["scenario_verdict"]==historic["verdict"],CASE)
    historical=row["historical"]
    require(historical["historical_process_receipt_available"] is False and
            historical["historical_cli_configuration_confirmed"] is False, "Historical launch scope")
    for ref in historical["archived_configuration"].values():
        checked(ref["comparison_fixture"],ref["sha256"],ref["bytes"])
    files={key:get(ref) for key,ref in row["files"].items()}
    quit_marker=b"QUIT\r\n"
    require(files["original"].endswith(b"\r\n"+quit_marker),"Original ERB")
    require(files["instrumented"]==files["original"][:-len(quit_marker)]+b"OUTPUTLOG\r\n"+quit_marker,
            "Derived ERB")
    require(set(row["runs"])=={"Native","PyEmuera-3.0.0","PyEmuera-3.1.0"},"Run inventory")
    for side,run in row["runs"].items():
        reading=run["observation"]
        lines=files[side+".log"].decode("utf-16").splitlines()
        n,=[line for line in lines if re.fullmatch(r"[0-9]{17},0,0,0,0,0,0",line)]
        t,=[line for line in lines if re.fullmatch(r"[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2},",line)]
        require(n.split(",")[0]==reading["RESULT_0"] and t[:-1]==reading["RESULTS_0"],side)
        require(reading["RESULT_1_to_6"]==[0]*6 and reading["RESULTS_1"]=="",side)
        begin,end=(datetime.fromisoformat(reading[k]) for k in ("before_local","after_local"))
        number=datetime.strptime(reading["RESULT_0"],"%Y%m%d%H%M%S%f")
        string=datetime.strptime(reading["RESULTS_0"],"%Y/%m/%d %H:%M:%S")
        require(begin.replace(microsecond=begin.microsecond//1000*1000)<=number<=end,side)
        require(begin.replace(microsecond=0)<=string<=end,side)
        if side!="Native":
            require(run["process"]["returncode"]==0,side)
            require(digest(files[side+".stdout"])==run["process"]["stdout_sha256"] and
                    digest(files[side+".stderr"])==run["process"]["stderr_sha256"],side)
        else:
            require(run["process"]["input_sent"] is False and run["process"]["desktop_closed"],side)
    return {"cases":1,"launch_windows_verified":3,"assets_rehashed":checked.cache_info().currsize,
            "same_instant_comparison":False,"historical_cli_configuration_confirmed":False}


if __name__=="__main__":
    with ZipFile(Path(sys.argv[1])) as z:
        print(json.dumps(verify(z)))
