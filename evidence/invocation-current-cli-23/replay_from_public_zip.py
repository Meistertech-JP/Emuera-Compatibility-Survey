"""Read back original Native input pins and rerun the current CLI for 23 cases."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import runpy
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ORIGINAL = "evidence/archived-launch-inputs-readback/index.json"
FOLLOWUP = "evidence/invocation-paired-23/index.json"
SCRIPT = "evidence/invocation-paired-23/replay.py"
ROUTES = "evidence/execution-routes-521/index.json"
ENGINE = "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"


def sha(raw):
    return sha256(raw).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def main(survey, pyz, output):
    assert digest(pyz) == ENGINE
    output.mkdir()
    with ZipFile(survey) as z:
        manifest = {row["path"]:row for row in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def member(name, expected=None):
            raw = z.read(name)
            assert len(raw) == manifest[name]["size"] and sha(raw) == manifest[name]["sha256"]
            assert expected is None or sha(raw) == expected
            return raw

        source = json.loads(member(ORIGINAL))
        later = json.loads(member(FOLLOWUP))
        grouped = json.loads(member("evidence/shared-run-readback-20261127/grouped-launch-index.json"))["batches"]
        routes = json.loads(member(ROUTES))["cases"]
        expected = {case for case,row in routes.items()
                    if row["input"] and row["input"]["scope"] == "fresh_native_and_cli_historical_cli_inputs_unpinned"}
        assert source["cases"].keys() == later["cases"].keys() == expected and len(expected) == 23
        assert source["batches"].keys() == later["batches"].keys() and len(later["batches"]) == 11

        source_script = output / "archived-replay.py"
        source_script.write_bytes(member(SCRIPT))
        helpers = runpy.run_path(str(source_script))
        run_cli, lines, select = [helpers[key] for key in ("observe","lines","select")]
        read_batch_assets = helpers["asset_group"]
        rows = {}
        batch_rows = {}
        for bid, launch in source["batches"].items():
            collection, ordinal = bid.split("/")
            following = later["batches"][bid]
            modes = grouped[bid]["modes"]
            old_index = json.loads(member(launch["source"],launch["source_sha256"]))
            batch = old_index["batches"][int(ordinal)]
            historical_cli, = [row for row in modes if row["receipt_kind"] == "public_invocation"]
            native_modes = [row for row in modes if row["receipt_kind"] == "native_probe"]
            assert len(native_modes) in (1,2)
            assert [row["source_receipt_sha256"] for row in native_modes] == launch["native_receipts"]
            assert not following["original_cli_input_hashes_recorded"] and following["original_cli_streams_and_exit_match"]
            assert historical_cli["source_receipt_sha256"] == following["original_cli_invocation_sha256"]
            assets = {}
            for mode in batch["modes"]:
                assets[mode["mode"]] = read_batch_assets(mode,collection,member)
            old_native_logs = [assets[mode["mode"]]["history"] for mode in native_modes]
            native_pin = following["runs"]["native"]["log_sha256"]
            assert all(sha(log) == native_pin for log in old_native_logs)
            inputs = {name:member(ref["path"],ref["sha256"]) for name,ref in launch["native_input_refs"].items()}
            assert set(inputs) == {"emuera.config","ERB/SEARCHBOUND01.ERB"}
            assert {name:sha(raw) for name,raw in inputs.items()} == following["input_sha256"]
            for mode in native_modes:
                assert {name:member(ref["path"],ref["sha256"]) for name,ref in mode["inputs"].items()} == inputs
            for raw_assets in assets.values():
                assert (raw_assets["fixture"],raw_assets["config"]) == (inputs["ERB/SEARCHBOUND01.ERB"],inputs["emuera.config"])
            cases = [cid for cid,item in source["cases"].items() if item["batch"] == bid]
            [first, *_] = cases
            stored = {ref["role"]:ref for ref in later["cases"][first]["files"]}
            for name, raw in inputs.items():
                role = {"emuera.config":"emuera.config","ERB/SEARCHBOUND01.ERB":"ERB__SEARCHBOUND01.ERB"}[name]
                ref = stored[role]
                assert member(ref["path"],ref["sha256"]) == raw
            ref = stored["native.log"]
            assert member(ref["path"],ref["sha256"]) == old_native_logs[0]
            for side in ("release.stdout","release.stderr"):
                ref = stored[side]
                assert member(ref["path"],ref["sha256"]) == assets[historical_cli["mode"]][side.split(".")[-1]]
            assert historical_cli["exit_code"] == following["runs"]["release"]["exit_code"]
            result = run_cli(pyz,["-I"],inputs,output)
            work = output / following["run_directory"]
            work.mkdir()
            retained = {}
            prior_streams_equal = {}
            assert result.returncode == following["runs"]["candidate"]["exit_code"] == 0
            for key,raw in (("stdout",result.stdout),("stderr",result.stderr)):
                (work/(key+".bin")).write_bytes(raw)
                retained[key] = sha(raw)
                ref = stored[f"candidate.{key}"]
                prior_streams_equal[key] = raw == member(ref["path"],ref["sha256"])
            batch_rows[bid] = {"candidate_streams":retained,"prior_candidate_streams_equal":prior_streams_equal,
                               "old_cli_original_receipt_input_hashes_recorded":False,"current_exit":result.returncode,
                               "original_native_input_pins":following["input_sha256"],"native_output_sha256":native_pin}
            for cid in cases:
                assert cid not in rows
                prior = later["cases"][cid]
                if cid.startswith("SPRITEABSENT_"):
                    selected = [text for text in lines(result.stdout) if text.startswith("AFTER=") or text == "DONE"]
                else:
                    markers = [text.split(" ",1)[0] for text in prior["markers"]["native"]]
                    selected = select(lines(result.stdout),markers)
                assert selected == prior["markers"]["native"] == prior["markers"]["candidate"],cid
                rows[cid] = {"batch":bid,"historical_verdict":prior["historical_verdict"],
                             "release_selected_matches":prior["release_match"],"current_markers":selected}
    assert rows.keys() == expected
    assert Counter(row["historical_verdict"] for row in rows.values()) == {"matched_scoped":15,"different_scoped":8}
    report = {"survey_sha256":digest(survey),"candidate_pyz_sha256":ENGINE,
              "cases":rows,"batches":batch_rows,"selected_current_matches":len(rows)}
    (output/"result.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps({"cases":len(rows),"launches":len(batch_rows),
        "same_both_streams_as_prior":sum(all(b["prior_candidate_streams_equal"].values()) for b in batch_rows.values())}))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    for parameter in ("survey","pyz","output"):
        args.add_argument(parameter,type=Path)
    opts = args.parse_args()
    assert __debug__
    main(opts.survey.resolve(strict=True),opts.pyz.resolve(strict=True),opts.output.resolve())
