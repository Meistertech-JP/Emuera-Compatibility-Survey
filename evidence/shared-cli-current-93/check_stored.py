"""Verify the 93-case replay as 14 shared executions against the survey archive."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

STREAMS = "evidence/shared-run-readback-20261127/cli-streams.json"


def sha(raw):
    return sha256(raw).hexdigest()


def main(survey_path, run_dir, out):
    raw_receipt = (run_dir / "readback.json").read_bytes()
    own = json.loads(raw_receipt)
    assert own["artifact_sha256"]["survey"] == "9b08f1849cc3738b7a4da89c7c97e5ec336b9a3745be5964ae3d170b580c4b09"
    streams = run_dir / "raw-streams.zip"
    assert sha(streams.read_bytes()) == own["raw_streams_sha256"]
    with ZipFile(survey_path) as survey, ZipFile(streams) as output:
        assert output.testzip() is None and len(output.namelist()) == len(set(output.namelist()))
        manifest = {row["path"]: (row["size"],row["sha256"]) for row in
                    json.loads(survey.read("manifests/public-file-set.json"))["files"]}

        def read(path, pin=None):
            raw = survey.read(path)
            assert manifest[path] == (len(raw),sha(raw)) and (pin is None or pin == sha(raw)), path
            return raw

        base = json.loads(read(STREAMS))
        collection = json.loads(read("evidence/shared-cli-current-93/index.json"))
        assert collection["replay_artifact_pins"] == own["artifact_sha256"]
        assert collection["run_receipt_sha256"] == sha(raw_receipt)
        assert set(collection["cases"]) == set(own["cases"])
        assert sha(read("evidence/shared-cli-current-93/run/readback.json")) == sha(raw_receipt)
        registry = {r["case_id"]:r["scenario_verdict"] for r in json.loads(read("results/survey.json"))["main_scenarios"]}
        used = set()
        runs = set()
        cases = {}
        for case, row in own["cases"].items():
            archive = base["cases"][case]
            assert row["source_receipt"] == archive["receipt"] and row["source_pointer"] == archive["pointer"]
            assert row["runs"] == archive["runs"] and row["historical_verdict"] == registry[case]
            receipt = json.loads(read(row["source_receipt"], row["source_receipt_sha256"]))
            for part in row["source_pointer"][1:].split("/"):
                part = part.replace("~1","/").replace("~0","~")
                receipt = receipt[int(part) if isinstance(receipt,list) else part]
            assert receipt, case
            published = collection["cases"][case]
            assert all(published[key] == row[key] for key in ("historical_verdict","source_receipt","source_pointer","runs"))
            for ref in published["files"]:
                assert len(read(ref["path"], ref["sha256"])) == ref["size"]
            runs.update(row["runs"])
            cases[case] = row
        assert len(cases) == 93 and len(runs) == 14 and runs == set(own["runs"])
        for run_id in sorted(runs):
            recorded = own["runs"][run_id]
            old = base["runs"][run_id]
            assert old["arguments"] == recorded["arguments"]
            assert old["inputs"] == recorded["input_pins"]
            for ref in old["inputs"].values():
                read(ref["path"],ref["sha256"])
            if "stdin_hex" in old:
                assert recorded["stdin_record"] == "hex"
                expected_stdin = bytes.fromhex(old["stdin_hex"])
            else:
                assert old["stdin"] == recorded["stdin_record"] == "closed"
                expected_stdin = b""
            assert recorded["stdin_sha256"] == sha(expected_stdin)
            for side, legacy in (("public","archived"),("candidate","candidate")):
                now = recorded["versions"][side]
                before = old["versions"][legacy]
                assert now["exit_code"] == before["returncode"]
                assert set(now["outputs"]) == set(before["outputs"]) == {"stdout","stderr"}
                assert now["previous_streams_equal"] == {"exit_code":True,"stdout":True,"stderr":True}
                for name, pin in now["outputs"].items():
                    object_name = "objects/" + pin + ".bin"
                    raw = read(before["outputs"][name]["path"],before["outputs"][name]["sha256"])
                    assert output.read(object_name) == raw and sha(raw) == pin
                    used.add(object_name)
        assert used == set(output.namelist())
    result = dict(survey_sha256=own["artifact_sha256"]["survey"], product_sha256=own["artifact_sha256"]["candidate"],
                  receipt_sha256=sha(raw_receipt), reviewed_cases=len(cases), shared_cli_runs=len(runs),
                  exact_public_batches=14, exact_candidate_batches=14, verified_unique_streams=len(used),
                  scope="Both CLI streams verified for each shared batch; Native evidence remains archived and case-scoped.",
                  cases=cases)
    with out.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
    print({k:v for k,v in result.items() if k != "cases"})


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))

