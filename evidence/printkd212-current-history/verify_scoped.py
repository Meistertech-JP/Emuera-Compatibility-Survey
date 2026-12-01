"""Verify all 88 recorded marker blocks and the derived FORCEKANA interaction."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
GROUP="evidence/print-kd-shared-82-20261117/"


def sha(data):
    return sha256(data).hexdigest()


def main(survey,run):
    replay=json.loads((run/"replay.json").read_bytes())
    assert replay["survey_sha256"]==sha(survey.read_bytes())
    assert all(replay["runs"]["public"]["public_3_0_stream_matches"].values())
    assert replay["public_archived_exit"]==replay["runs"]["public"]["exit_code"]==replay["runs"]["candidate"]["exit_code"]==0
    raw=(run/"candidate/history.bin").read_bytes()
    assert sha(raw)==replay["runs"]["candidate"]["stream_sha256"]["history"]==replay["native_log_sha256"]
    lines=raw.decode("utf16").splitlines(keepends=True)
    public=(run/"public/history.bin").read_bytes().decode("utf16").splitlines(keepends=True)
    with ZipFile(survey) as z:
        rec=json.loads(z.read("evidence/printkd212-c212-historical/index.json"))
        assert list(rec["cases"])==[f"PRINTKD212_C212_{i}" for i in range(88)]+["PRINTKD212_FORCEKANA_INTERACTION"]
        old=json.loads(z.read(GROUP+"index.json"))
    def block(seq,first,stop):
        start,=[i for i,line in enumerate(seq) if line.rstrip("\r\n")==first]
        end,=[i for i,line in enumerate(seq) if line.rstrip("\r\n")==stop]
        assert start<end
        return "".join(seq[start+1:end])
    observations={}
    for cid,row in rec["cases"].items():
        if not row["observed_markers"]:
            continue
        begin,state,end=row["observed_markers"]
        selected=block(lines,begin,end)
        original=block(public,begin,end)
        [state_row]=[line.rstrip("\r\n") for line in selected.splitlines() if line.startswith(state+" ")]
        observations[cid]={"historical_verdict":row["historical_verdict"],"begin":begin,"end":end,"state":state_row,
                           "native_candidate_payload":selected,"public_payload":original}
    assert len(observations)==88
    for entry in old["cases"]:
        if entry["relationship"]["kind"]!="case_condition_exact":
            continue
        expected=entry["relationship"]["comparison"]["observed"]
        result=observations[entry["case_id"]]
        assert result["native_candidate_payload"]==expected["native-01"]["raw_block"]==expected["native-02"]["raw_block"]
        assert result["public_payload"]==expected["py"]["raw_block"]
    derived=rec["cases"]["PRINTKD212_FORCEKANA_INTERACTION"]
    c2=observations["PRINTKD212_C212_2"]
    assert "P>1/ああｱ<T" in c2["native_candidate_payload"] and "P>1/あああ<T" in c2["public_payload"]
    summary={"candidate_pyz_sha256":replay["engines"]["candidate"],"survey_sha256":replay["survey_sha256"],
             "whole_native_history_matches":True,"public_recorded_streams_match":True,
             "case_blocks":len(observations),"historical_verdicts":dict(Counter(r["historical_verdict"] for r in observations.values())),
             "cases":observations,"forcekana_aggregate":{"case_id":"PRINTKD212_FORCEKANA_INTERACTION",
                          "historical_verdict":derived["historical_verdict"],"derived_from_markers":derived["derived_from_markers"],
                          "selected_mode2_native_and_current":c2["native_candidate_payload"],"selected_mode2_public":c2["public_payload"]},
             "unobserved":["GUI colors and font","Native process natural exit"],"scope":"Fixed console history bytes, marker blocks and saved original output."}
    (run/"scoped-readback.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:v for k,v in summary.items() if k!="cases"},ensure_ascii=False))

if __name__=="__main__":
    assert __debug__
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
