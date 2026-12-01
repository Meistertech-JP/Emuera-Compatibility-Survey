"""Validate the pre-input boundary, resumption order, and retained CLI output."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PREFIX = "evidence/printnormal240-fixed-native/"
GROUP = "evidence/shared-run-readback-20261127/grouped-launch-index.json"
BATCH = "multi-group-second-72-20261117/35"
STAGES = ("PRINTFORMSKW","PRINTDATAKW","PRINTDW","PRINTVDW","PRINTSDW","PRINTFORMDW","PRINTFORMSDW","PRINTDATADW")
ENGINES = {"native":"14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964",
           "public":"8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
           "candidate":"4f6dad82316f79f63569fad823b6a615c799374609e1b105cdff8fe05b0e68b5"}


def digest(raw):
    return sha256(raw).hexdigest()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("survey_zip",type=Path)
    args = parser.parse_args()
    with ZipFile(args.survey_zip) as arc:
        manifest = {r["path"]:(r["size"],r["sha256"]) for r in
                    json.loads(arc.read("manifests/public-file-set.json"))["files"]}
        extracted = Path(__file__).resolve().parents[2]
        def read(name):
            raw = arc.read(name)
            assert manifest[name] == (len(raw),digest(raw)),name
            if name.startswith(PREFIX):
                assert (extracted/name).read_bytes()==raw,name
            return raw
        def asset(ref):
            raw=read(ref["path"])
            assert len(raw)==ref["size"] and digest(raw)==ref["sha256"]
            return raw
        data=json.loads(read(PREFIX+"index.json"))
        assert not data["historical_native_launch_input_hashes_verified"]
        archive=asset(data["archived_native_log"])
        book=json.loads(read(GROUP))
        batch=book["batches"][BATCH]
        [cli]=[m for m in batch["modes"] if m["receipt_kind"]=="verified_public_receipt"]
        assert data["inputs"].keys()==cli["inputs"].keys()
        for name,ref in data["inputs"].items():
            raw=asset(ref)
            spec=cli["inputs"][name]
            assert raw==read(spec["path"]) and digest(raw)==spec["sha256"]
        stdin=asset(data["scripted_stdin"])
        assert stdin == bytes.fromhex(cli["stdin"]["hex"]) == b"\n"*8
        assert digest(stdin)==cli["stdin"]["sha256"]
        verdicts={r["case_id"]:r["scenario_verdict"] for r in json.loads(read("results/survey.json"))["main_scenarios"]}
        stage_proofs=0
        history=archive.decode("utf-16").splitlines()
        cli_output={}
        for label in ("native-01","native-02"):
            run=data["runs"][label]
            assert run["engine_sha256"]==ENGINES["native"] and run["desktop_closed"]
            assert run["process_outcome"]=="forced_termination"
            assert asset(run["log"])==archive and run["archive_log_byte_equal"]
            assert len(run["stages"])==8 and history.count("DONE240")==1
            for n, (stage,row) in enumerate(zip(STAGES,run["stages"],strict=True),1):
                before=f"ARM240 {n} {stage}"
                after=f"AFTER240 {n} {stage}"
                assert (row["stage"],row["arm_marker"],row["key"],row["text"])==(n,before,"Return","")
                assert row["after_absent_before_input"]
                early=asset(row["pre_input"]).decode("utf-16").splitlines()
                assert early.count(before)==1 and after not in early
                assert history.count(after)==1 and history.index(before)<history.index(after)
                if n>1:
                    assert early.count(f"AFTER240 {n-1} {STAGES[n-2]}")==1
                stage_proofs+=1
        for label in ("public","candidate"):
            run=data["runs"][label]
            assert run["engine_sha256"]==ENGINES[label] and run["returncode"]==0
            for channel,ref in run["outputs"].items():
                content=asset(ref)
                if label=="public":
                    prior=cli["original_outputs"][channel]
                    assert content==read(prior["path"]) and digest(content)==prior["sha256"]
                if channel=="stdout":
                    cli_output[label]=content.decode("cp932").splitlines()
        assert len(data["cases"])==6
        for cid,row in data["cases"].items():
            assert book["cases"][cid]["batch"]==BATCH
            assert row["historical_verdict"]==verdicts[cid]==book["cases"][cid]["verdict"]
            n=row["stage"]
            arm=f"ARM240 {n} "
            after=f"AFTER240 {n} "
            state=f"STATE240 {n} "
            assert [s for s in history if s.startswith((arm,after,state))] == row["native_markers"]
            before_mark, after_mark, state_mark=row["native_markers"]
            assert row["cli_markers"]==[before_mark,"> "+after_mark,state_mark]
            for observed in cli_output.values():
                assert [s for s in observed if s.startswith((arm,"> "+after,state))]==row["cli_markers"]
            for ref in row["files"]:
                asset(ref)
    print(json.dumps({"case_count":6,"native_runs":2,"fresh_cli_runs":2,"recorded_wait_resumptions":stage_proofs,
                      "same_native_log_as_archive":True}))


if __name__=="__main__":
    main()

