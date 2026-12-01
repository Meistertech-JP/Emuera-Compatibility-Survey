"""Verify retained Native and public CLI observations for 149 shared cases."""
from argparse import ArgumentParser
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

INDEX = "evidence/shared-run-readback-20261127/grouped-launch-index.json"
NATIVE = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
RELEASE = "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"


def sha(raw):
    return sha256(raw).hexdigest()


def load(raw):
    return json.loads(raw)


def lines(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16").splitlines()
    try:
        return raw.decode("utf-8-sig").splitlines()
    except UnicodeDecodeError:
        return raw.decode("cp932").splitlines()


def pointer(node, address):
    for part in address[1:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        node = node[int(key) if isinstance(node,list) else key]
    return node


def segment(stream, start, stops, completes):
    at = [j for j,v in enumerate(stream) if v == start]
    if len(at) != 1:
        return {"lines":[],"reached":False,"completed":False}
    end = next((j for j in range(at[0]+1,len(stream)) if stops(stream[j])),len(stream))
    result = stream[at[0]:end]
    return {"lines":result,"reached":True,"completed":any(map(completes,result))}


def conditions(case, row):
    if case.startswith("PRINTNORMAL240_"):
        for spec in row["conditions"]:
            stage = spec["stage"]
            yield str(stage), f"ARM240 {stage} {spec['name']}", lambda l:l.startswith("ARM240 "), lambda l:l.startswith("AFTER240 ")
    elif "conditions" in row:
        for value in row["conditions"]:
            marker = value if isinstance(value,str) else value["id"]
            if marker.startswith("CFG_"):
                yield marker, marker, lambda l:True, lambda l,m=marker:l==m
            elif marker in ("guard_count","guard_negative"):
                start = "GUARD_ENTER_" + marker.removeprefix("guard_")
                yield marker, start, lambda l:False, lambda l:False
            elif marker == "skip_all_seven":
                yield marker, "STATE_BEFORE_SKIP=A1;TARGET0;RESULT777;NO0,10", lambda l:False, lambda l:l=="DONE"
            elif case.startswith("PRINTLIST214_"):
                yield marker, "BEGIN_"+marker, lambda l:l.startswith("BEGIN_"), lambda l,m=marker:l=="END_"+m
            else:
                yield marker, marker+"_BEGIN", lambda l:bool(re.match(r"^(?:C19[6]|C202|B194)_\d+_BEGIN$",l)), lambda l,m=marker:l.startswith(m+"_END")


def main():
    p = ArgumentParser(description=__doc__)
    for name in ("survey","previous","out"):
        p.add_argument(name,type=Path)
    a = p.parse_args()
    survey_pin = "7e0e19cc8ac9f3d2694b8f51255c5879ed27f9c501324e13c53d8d51165c2a14"
    previous = load(a.previous.read_bytes())
    eligible = {cid:entry for cid,entry in previous["cases"].items()
                if entry["route"] == "engine_and_input_digests_in_receipt"}
    assert len(eligible) == 149
    with ZipFile(a.survey) as arc:
        manifest = {d["path"]:(d["size"],d["sha256"]) for d in
                    load(arc.read("manifests/public-file-set.json"))["files"]}

        @cache
        def read(name):
            raw=arc.read(name)
            assert manifest[name] == (len(raw),sha(raw)),name
            return raw

        @cache
        def doc(name):
            return load(read(name))

        def pin(name, expected, role):
            raw = read(name)
            assert sha(raw) == expected,name
            return {"path":name,"sha256":expected,"size":len(raw),"role":role}

        authority = {r["case_id"]:r["scenario_verdict"] for r in doc("results/survey.json")["main_scenarios"]}
        grouped = doc(INDEX)
        summary_path = "evidence/historical-shared-149/index.json"
        summary_raw = arc.read(summary_path)
        assert manifest[summary_path] == (len(summary_raw),sha(summary_raw))
        packaged = load(summary_raw)
        assert packaged["base_survey_sha256"] == survey_pin and set(packaged["cases"]) == set(eligible)

        @cache
        def get_run(batch_name):
            record = grouped["batches"][batch_name]
            source = record["source"]
            assert sha(read(source)) == record["source_sha256"]
            parent = PurePosixPath(source).parent
            saved = pointer(doc(source),record["pointer"])
            mode_notes = {r["mode"]:r for r in saved["modes"]}
            runs = {}
            for mode in record["modes"]:
                label = mode["mode"]
                base = mode_notes[label]
                receipt = base["receipt_projection"]
                is_public = mode["receipt_kind"] == "verified_public_receipt"
                assert receipt["source_kind"] == mode["receipt_kind"]
                assert receipt["source_receipt_sha256"] == mode["source_receipt_sha256"]
                assert mode["engine_sha256"] == (RELEASE if is_public else NATIVE)
                refs = []
                by_role = {}
                for item in base["assets"]:
                    if item["status"] == "included":
                        path = str(parent/item["path"])
                        refs.append(pin(path,item["sha256"],label+" "+item["role"]))
                        by_role.setdefault(item["role"],[]).append(path)
                inputs = mode.get("inputs",{})
                for name, item in inputs.items():
                    f = pin(item["path"],item["sha256"],name)
                    assert f["size"] == item["bytes"]
                    if item["sha256"] not in {r["sha256"] for r in refs}:
                        refs.append(f)
                assert inputs or mode["receipt_kind"] == "native_interactive_probe", (batch_name,label)
                missing = mode.get("missing_input_pins") or {}
                if is_public:
                    assert receipt["returncode"] == mode["exit_code"]
                    for stream in ("stdout","stderr"):
                        link = mode["original_outputs"][stream]
                        assert by_role[stream] == [link["path"]]
                        assert sha(read(link["path"])) == link["sha256"]
                history, = by_role.get("history", [None])
                assert is_public or history is not None, (batch_name,label)
                runs[label]={"receipt_kind":mode["receipt_kind"],"engine_sha256":mode["engine_sha256"],
                             "receipt_projection":receipt,"inputs":inputs,"unresolved_input_pins":missing,"files":refs,
                             "history":history,"stdout":by_role.get("stdout",[]),"stderr":by_role.get("stderr",[]),
                             "native_keys":mode.get("ui_input"),"exit_code": mode.get("exit_code"),
                             "native_natural_exit":mode.get("natural_exit_observed"),
                             "arguments":mode.get("args_after_python")}
            [pub] = [name for name,info in runs.items() if info["receipt_kind"] == "verified_public_receipt"]
            native = [name for name,info in runs.items() if info["receipt_kind"] != "verified_public_receipt"]
            assert len(native)==2
            pub_inputs = {n:r["sha256"] for n,r in runs[pub]["inputs"].items()}
            same_inputs = all({n:r["sha256"] for n,r in runs[name]["inputs"].items()} == pub_inputs for name in native)
            native_repeat = read(runs[native[0]]["history"]) == read(runs[native[1]]["history"])
            return saved,{"source":source,"source_sha256":record["source_sha256"],"pointer":record["pointer"],
                          "native_modes":native,"public_mode":pub,"inputs_identical":same_inputs,
                          "native_history_repeat_byte_equal":native_repeat,"runs":runs}

        cases = {}
        batches = {}
        totals = Counter()
        for cid, entry in eligible.items():
            info = grouped["cases"][cid]
            run_id = info["batch"]
            assert run_id == entry["batch"]
            saved,batch = get_run(run_id)
            original = pointer(saved,info["case_pointer"])
            assert original["case_id"] == cid and original["verdict"] == authority[cid] == entry["historical_verdict"]
            native0,native1 = [lines(read(batch["runs"][n]["history"])) for n in batch["native_modes"]]
            pub = batch["runs"][batch["public_mode"]]
            public = lines(read(pub["history"])) if pub["history"] else []
            stdout = lines(read(pub["stdout"][0]))
            errors = lines(read(pub["stderr"][0]))
            previews = []
            for marker,start,stop,done in conditions(cid,original):
                one = segment(native0,start,stop,done)
                two = segment(native1,start,stop,done)
                cli = segment(public,start,stop,done)
                redirected = segment(stdout,start,stop,done)
                previews.append({"condition":marker,"native":one,"native_repeat":two,
                                 "public_history":cli,"public_stdout":redirected})
            if previews:
                observed = all(row["native"]["reached"] and
                               (row["public_history"]["reached"] or row["public_stdout"]["reached"])
                               for row in previews)
                status = "selected_condition_observed_in_both" if observed else "case_markers_incomplete"
                observation = {"conditions":previews,"public_history_available":pub["history"] is not None}
                if cid.startswith("PRINTLIST214_guard_"):
                    [error] = [line for line in errors if re.search(r": E_[A-Z_]+:", line)]
                    observation["public_diagnostics"] = [error]
                    [message] = [line.split("：",1)[1] for line in native0 if line.startswith("エラー内容：")]
                    assert error == "ERB/SEARCHBOUND01.ERB:6: E_CHARACTER: " + message
                    assert any("SEARCHBOUND01.ERBの6行目でエラー" in line for line in native0)
                    same = True
                    comparator = "guard_entry_and_fatal_line_and_message"
                else:
                    same = all(v["native"]["lines"] == v["public_history"]["lines"] for v in previews)
                    comparator = "exact_selected_history_lines"
                assert observed and (authority[cid] == "matched_scoped" if same else authority[cid] == "different_scoped"), cid
                observation["semantic_readback"] = {"comparator":comparator,"matched":same}
                totals["condition_match" if same else "condition_difference"] += 1
            else:
                assert all(cid.startswith(k) is False for k in ("BARCONFIG194","DISPLAYLINES202","PRINTPLAIN196","PRINTLIST214","PRINTNORMAL240")),cid
                assert len(saved["cases"])==1, cid
                diagnostics = [line for line in errors if re.search(r": E_[A-Z_]+:",line)]
                # The whole here is a single probe, so its order and diagnosis can be inspected together.
                assert len(diagnostics) == 1 and pub["exit_code"] == 1,cid
                [failure_code] = re.findall(r": (E_[A-Z_]+):",diagnostics[0])
                assert failure_code in {"E_FUNCTION","E_LOAD"},cid
                status = "public_resolution_stop_and_native_probe"
                totals[failure_code] += 1
                observation = {"semantic_readback":{"comparator":"public_resolution_stop","matched":False},"native":native0,"native_repeat":native1,"public_stdout":stdout,
                               "public_history":public,"public_history_available":pub["history"] is not None,"public_diagnostics":diagnostics}
            batches[run_id] = batch
            row = {"historical_verdict":authority[cid],"batch":run_id,"case_pointer":info["case_pointer"],
                   "scope":saved["scope"],"recorded_case":original,"review_status":status,**observation}
            cases[cid] = row
            summary = packaged["cases"][cid]
            assert summary["comparison"] == row["semantic_readback"] and summary["historical_verdict"] == row["historical_verdict"]

            totals[status] += 1
            if not batch["inputs_identical"]:
                category = "native_inputs_unpinned" if any(not batch["runs"][mode]["inputs"] for mode in batch["native_modes"]) else "different_host_input_sets"
                totals[category] += 1
            if not pub["history"]:
                totals["public_display_history_unavailable"] += 1
            if not batch["native_history_repeat_byte_equal"]: totals["native_repeat_bytes_differ"] += 1
        assert len(cases)==149 and len(batches)==87
        result={"survey_sha256":survey_pin,"scope":"Archived Native and PyEmuera 3.0.0 runs only. Observability remains bounded by the original host and markers.",
                "counts":dict(totals),"source_files_rehashed":read.cache_info().currsize,
                "batches":batches,"cases":cases}
    with a.out.open("x",encoding="utf8") as stream:
        json.dump(result,stream,indent=2,ensure_ascii=False,sort_keys=True)
    print(dict(totals))


if __name__ == "__main__":
    main()







