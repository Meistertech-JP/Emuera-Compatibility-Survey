"""Recheck the original PRINTVKW/PRINTVDW observations and the separate instrumented replay."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import sys

ORIGINAL = "evidence/wait-c15-20261117/"
FOLLOWUP = "evidence/printwait-resumption-followup/"

def pin(data):
    return sha256(data).hexdigest()

def lines(data, encoding):
    return [line.removesuffix("\r") for line in data.decode(encoding).split("\n")]

def ordered(text, markers):
    positions = [text.index(marker) for marker in markers]
    assert positions == sorted(set(positions)), markers

def verify(archive):
    with ZipFile(archive) as z:
        names = set(z.namelist())
        listed = json.loads(z.read(ORIGINAL + "manifest.json"))["files"]
        indexed = {row["path"]:row for row in listed}
        historic = json.loads(z.read(ORIGINAL + "observations.json"))["records"]
        followups = json.loads(z.read(FOLLOWUP + "index.json"))["cases"]
        assert set(followups) == {row["case_id"] for row in historic} == {"PRINTVDWC15", "PRINTVKWC15"}

        def original(path):
            raw = z.read(ORIGINAL + path)
            row = indexed[path]
            assert len(raw) == row["size"] and pin(raw) == row["sha256"]
            return raw

        def subsequent(ref):
            raw = z.read(FOLLOWUP + ref["file"])
            assert pin(raw) == ref["sha256"], ref["file"]
            return raw

        result = {}
        for record in historic:
            cid = record["case_id"]
            followup = followups[cid]
            refs = {}
            for name in ("fixture.erb", "emuera.config", "native-before.bmp", "native-after.bmp",
                         "native-history.bin", "py-stdout.bin", "py-stderr.bin"):
                path = cid + "/" + name
                refs[name] = {"path":ORIGINAL + path,"sha256":pin(original(path))}
            assert refs["fixture.erb"]["sha256"] == record["fixture_sha256"]
            files = [*followup["inputs"], *followup["outputs"]["PyEmuera"]]
            for label, ref in zip(("emuera.config", "fixture.erb", "py-stdout.bin", "py-stderr.bin"),
                                  files, strict=True):
                assert original(f"{cid}/{label}") == subsequent(ref)
            base = lines(original(cid + "/fixture.erb"), "ascii")
            instrumented = lines(subsequent(followup["instrumented_fixture"]), "ascii")
            assert instrumented[3] == instrumented[6] == "OUTPUTLOG"
            assert instrumented[:3]+instrumented[4:6]+instrumented[7:] == base
            command = base[3].split()[0]
            start,after,prefault,side_effect = record["markers"]
            unreachable = "AFTER_FAULT_" + command
            native = lines(original(cid + "/native-history.bin"), "utf-16")
            public = lines(original(cid + "/py-stdout.bin"), "cp932")
            err = lines(original(cid + "/py-stderr.bin"), "cp932")
            assert native[native.index(start)+1] == " "
            assert public[public.index(start)+1] == ""
            ordered(native, (start, after, prefault, side_effect))
            ordered(public, (start, "> " + after, prefault, side_effect))
            assert unreachable not in native and unreachable not in public
            assert f"{cid}.ERBの7行目でエラーが発生しました:Emuera1824+v24" in native
            detail = "0による除算が行なわれました"
            assert f"エラー内容：{detail}" in native and f"ERB/{cid}.ERB:7: E_ARITH: {detail}" in err
            received = followup["followup"]
            runs = received["native"]
            assert len({x["run_id"] for x in runs}) == len(runs) == 2
            for i,pair in enumerate(runs):
                before_ref, after_ref = followup["followup_outputs"]["Emuera"][2*i:2*i+2]
                a,b = subsequent(before_ref),subsequent(after_ref)
                assert [pin(a),pin(b)] == [pair["before_sha256"],pair["after_sha256"]]
                assert pair["input"] == "Enter" and pair["desktop_closed"] and not pair["global_keyboard_events"]
                before, resumed = lines(a,"utf-16"),lines(b,"utf-16")
                assert start in before and all(m not in before for m in (after,prefault,side_effect))
                ordered(resumed, (start,after,prefault,side_effect))
                assert unreachable not in resumed
                assert f"{cid}.ERBの9行目でエラーが発生しました:Emuera1824+v24" in resumed
                assert f"エラー内容：{detail}" in resumed
            eof_out,eof_err,enter_out,enter_err = map(subsequent,followup["followup_outputs"]["PyEmuera"])
            eof_out,eof_err,enter_out,enter_err = (x.decode("cp932") for x in (eof_out,eof_err,enter_out,enter_err))
            assert start in eof_out and all(m not in eof_out for m in (after,prefault,side_effect))
            assert f"ERB/{cid}.ERB:5: E_INPUT_EOF:" in eof_err
            ordered(enter_out, (start,after,prefault,side_effect))
            assert unreachable not in enter_out
            assert f"ERB/{cid}.ERB:9: E_ARITH: {detail}" in enter_err
            assert followup["historical_verdict"] == "unverified"
            result[cid] = {
                "historical_verdict":followup["historical_verdict"],
                "original_fixture_capture":{
                    "refs":refs,"markers_in_order":record["markers"],"diagnostic_line":7,
                    "native_history_after_empty_print_line":" ","cli_stdout_after_empty_print_line":"",
                    "scope":"Marker sequence and fault location agree. Captures are Native display history and CLI stdout, so the whitespace difference is limited to those two surfaces."
                },
                "instrumented_followup":{
                    "source":FOLLOWUP + "index.json","pointer":f"/cases/{cid}",
                    "two_native_enter_runs":len(runs),"diagnostic_line_after_enter":9,
                    "public_eof_stop_line":5,"public_pyz_sha256":received["public_pyz_sha256"],
                    "fixture_delta":"Two OUTPUTLOG checkpoints. The original diagnostic line 7 moves to 9.",
                    "scope":"Observed waiting and resumption, first-term side effect before the second-term fault, and absence of the post-fault marker."
                },
                "limits":"Natural Native process exit, post-fault variable values, and engine-internal blank-line contents were not evaluated in these captures."
            }
        return {"cases":result,"new_execution":False,"source_archive_sha256":pin(archive.read_bytes())}

if __name__ == "__main__":
    archive,output = map(Path,sys.argv[1:])
    result = verify(archive)
    with output.open("x",encoding="utf-8") as file:
        json.dump(result,file,ensure_ascii=False,indent=2)
        file.write("\n")

