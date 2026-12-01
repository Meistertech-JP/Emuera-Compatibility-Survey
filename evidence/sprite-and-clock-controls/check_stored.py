"""Recalculate the sprite observations and per-run clock samples from the sealed logs."""
from argparse import ArgumentParser
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

PREFIX="evidence/sprite-and-clock-controls/"
P37="P37_LIVE_CLOCK_FORMAT_20261112"
ENGINES={"Native":"14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964",
         "PyEmuera-3.0.0":"8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
         "PyEmuera-3.1.0":"4f6dad82316f79f63569fad823b6a615c799374609e1b105cdff8fe05b0e68b5"}


def digest(raw):
    return sha256(raw).hexdigest()


def marks(text):
    return [line for line in text.splitlines() if line.startswith("OBS230 ") or line=="DONE230"]


def verify_clock(raw, record):
    obs=record["observation"]
    lines=raw.decode("utf-16").splitlines()
    [numeric]=[m for line in lines if (m:=re.fullmatch(r"(\d{17})((?:,\d+){6})",line))]
    [string]=[m for line in lines if (m:=re.fullmatch(r"(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}),(.*)",line))]
    assert numeric[1]==obs["RESULT_0"] and numeric[2]==",0,0,0,0,0,0" and obs["RESULT_1_to_6"]==[0]*6
    assert string[1]==obs["RESULTS_0"] and string[2]==obs["RESULTS_1"]==""
    b,a=(datetime.fromisoformat(obs[n]) for n in ("before_local","after_local"))
    milliseconds=datetime.strptime(numeric[1],"%Y%m%d%H%M%S%f")
    seconds=datetime.strptime(string[1],"%Y/%m/%d %H:%M:%S")
    assert b.replace(microsecond=b.microsecond//1000*1000)<=milliseconds<=a
    assert b.replace(microsecond=0)<=seconds<=a


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("survey",type=Path)
    a=p.parse_args()
    local=Path(__file__).resolve().parents[2]
    with ZipFile(a.survey) as arc:
        manifest={r["path"]:(r["size"],r["sha256"]) for r in
                  json.loads(arc.read("manifests/public-file-set.json"))["files"]}
        def read(name):
            raw=arc.read(name)
            assert manifest[name]==(len(raw),digest(raw)),name
            if name.startswith(PREFIX):
                assert raw==(local/name).read_bytes(),name
            return raw
        def asset(ref):
            raw=read(ref["path"])
            assert (len(raw),digest(raw))==(ref["size"],ref["sha256"])
            return raw
        rows=json.loads(read(PREFIX+"index.json"))["cases"]
        registry={r["case_id"]:r["scenario_verdict"] for r in json.loads(read("results/survey.json"))["main_scenarios"]}
        old=json.loads(read("evidence/historical-shared-149/verified.json"))
        former=json.loads(read("evidence/shared-run-readback-20261127/grouped-launch-index.json"))
        assert set(rows)=={P37,"GQUERY230_sprite-expression-existing","GQUERY230_sprite-method-existing"}
        for cid,row in rows.items():
            assert row["historical_verdict"]==registry[cid]
            refs={ref["path"]:asset(ref) for ref in row["files"]}
            if cid==P37:
                assert not row["historical_configuration_verified"] and row["runs"].keys()==ENGINES.keys()
                orig=next(ref for ref in row["files"] if ref["role"]=="Historical ERB")
                derived=next(ref for ref in row["files"] if ref["role"]=="Measured ERB")
                assert refs[derived["path"]]==refs[orig["path"]].replace(b"\r\nQUIT\r\n",b"\r\nOUTPUTLOG\r\nQUIT\r\n")
                for label, values in row["runs"].items():
                    assert values["engine_sha256"]==ENGINES[label]
                    if label=="Native":
                        assert values["process"]["desktop_closed"] and not values["process"]["input_sent"]
                    else:
                        assert values["process"]["returncode"]==0
                    verify_clock(asset(values["output"]),values)
                continue
            historical=old["cases"][cid]
            asset_group=old["batches"][historical["batch"]]
            archived_run=asset_group["runs"][asset_group["native_modes"][0]]
            assert not asset_group["inputs_identical"]
            native=row["native"]
            assert native["engine_sha256"]==ENGINES["Native"] and native["process"]["desktop_closed"]
            assert not native["process"]["input_sent"]
            assert asset(row["archived_native"])==asset(native["log"])
            assert row["archived_native"]["path"]==archived_run["history"]
            selected=marks(asset(native["log"]).decode("utf-16"))
            assert len(selected)==6 and selected==row["markers"]
            origins={k:r["sha256"] for k,r in archived_run["inputs"].items()}
            assert native["inputs_sha256"]==origins
            [public_ref]=[r for r in former["batches"][historical["batch"]]["modes"]
                          if r["receipt_kind"]=="verified_public_receipt"]
            for label,run in row["runs"].items():
                reference=ENGINES["PyEmuera-3.1.0" if label=="candidate_matched_inputs" else "PyEmuera-3.0.0"]
                assert run["engine_sha256"]==reference
                pair={key:asset(ref) for key,ref in run["outputs"].items()}
                assert set(pair)=={"stdout","stderr"}
                actual=marks(pair["stdout"].decode("cp932"))
                errors=[l for l in pair["stderr"].decode("cp932").splitlines() if ": E_" in l]
                if label=="candidate_matched_inputs":
                    assert actual==selected and not errors and run["exit_code"]==0
                else:
                    assert not actual and errors==historical["public_diagnostics"] and run["exit_code"]==1
                if label=="public_archived_inputs":
                    for name, value in pair.items():
                        old_ref=public_ref["original_outputs"][name]
                        assert digest(value)==old_ref["sha256"] and value==read(old_ref["path"])
                    assert run["inputs_sha256"]=={k:v["sha256"] for k,v in public_ref["inputs"].items()}
                else:
                    assert run["inputs_sha256"]==origins
    print(json.dumps({"sprite_cases":2,"fixed_clock_cases":1,"clock_engines":3,
                      "archived_sprite_native_matches":2,"current_sprite_matches":2}))


if __name__=="__main__":
    main()

