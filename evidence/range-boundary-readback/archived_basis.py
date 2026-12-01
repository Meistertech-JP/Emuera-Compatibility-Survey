"""Link adjudication text and raw logs already present in the survey."""
from hashlib import sha256
import json
from pathlib import Path
import re

REGISTER = "evidence/case-register-2898-20261117/cases.jsonl"
ROWS = {
    6: ("parser-timing", "U0727"), 103: ("parser-timing", "U0727"),
    1870: ("scalar-define", "U0013"), 1872: ("scalar-define", "U0013"),
    1873: ("scalar-define", "U0013"), 1874: ("scalar-define", "U0013"),
    1997: ("aggregate-find", "U0154"), 1998: ("aggregate-find", "U0154"),
    1999: ("aggregate-find", "U0155"), 2000: ("aggregate-find", "U0155"),
    2002: ("aggregate-find", "U0156"), 2003: ("aggregate-find", "U0156"),
}


def markers(family, cid, saved):
    native = saved["native.log"]
    pyout = saved["stdout.bin"]
    pyerr = saved["stderr.bin"]
    if family == "parser-timing":
        line = 3 if cid == "P38B" else 9
        warning = next(l for l in native if l.startswith(f"警告Lv2:{cid}.ERB:{line}行目:"))
        stop = next(l for l in native if l.startswith(f"{cid}.ERBの{line}行目でエラー"))
        assert native.index(warning) < native.index("BEFORE") < native.index(stop)
        assert "BEFORE" not in pyout and not any(l in native for l in ("BODY","AFTER"))
        diagnostic = next(l for l in pyerr if f"{cid}.ERB:{line}: E_SYNTAX: Unclosed IF" in l)
        return [warning,"BEFORE",stop], [*pyout,diagnostic]
    if family == "scalar-define":
        if "_DUPLICATE_" in cid:
            warning = next(l for l in native if "DDEF_DUPは既に" in l)
            assert "DEFINE_DUP_VALUE=1" in native and "DEFINE_DUP_VALUE=2" in pyout
            assert "DEFINE_DUP_AFTER" in native and "DEFINE_DUP_AFTER" in pyout
            return [warning,"DEFINE_DUP_VALUE=1","DEFINE_DUP_AFTER"], ["DEFINE_DUP_VALUE=2","DEFINE_DUP_AFTER"]
        if "_MISSING_IDENTIFIER_" in cid:
            assert "DEFINE_MISSING_ID_AFTER" in native and "DEFINE_MISSING_ID_AFTER" not in pyout
            error = next(l for l in pyerr if "E_SYNTAX: Invalid #DEFINE" in l)
            return ["DEFINE_MISSING_ID_AFTER"], [error]
        text = "置換元の引数指定の書式が間違っています" if "_SEPARATOR_" in cid else "字句解析中に対応する')'のない'('を発見しました"
        warn = next(l for l in native if text in l)
        end = next(l for l in native if "ERHの読み込み中にエラーが発生した" in l)
        error = next(l for l in pyerr if "E_UNSUPPORTED: Parameterized #DEFINE is not implemented" in l)
        return [warn,end], [*pyout,error]
    prefix = next(l for l in native if l.startswith("BEFORE ") and "SIZE=4 RESULT=777" in l)
    assert prefix in pyout
    stop = next(l for l in native if l.startswith("SEARCHBOUND01.ERBの16行目でエラー"))
    guard = "第2引数(-1)" if "_NEGATIVE_START_" in cid else "第3引数(5)"
    warning = next(l for l in native if l.startswith("エラー内容：") and guard in l)
    value = "-1:4" if "_NEGATIVE_START_" in cid else "0:5"
    error = next(l for l in pyerr if "SEARCHBOUND01.ERB:16: E_INDEX:" in l and f"invalid range {value}" in l)
    return [prefix,stop,warning], [prefix,error]


def collect(repo):
    def link(path,label,expected=None):
        raw = (repo/path).read_bytes()
        pin = sha256(raw).hexdigest()
        assert expected is None or pin==expected
        return dict(path=path,label=label,sha256=pin,size=len(raw)),raw

    register_ref, register = link(REGISTER,"元のケース台帳 / Case register")
    rows = register.splitlines()
    newly_linked = {}
    for number,(family,target) in ROWS.items():
        raw = rows[number-1]
        row = json.loads(raw)
        cid = row["case_id"]
        assert row["scenario_verdict"]=="different_scoped"
        path = f"evidence/{family}-original-historical/index.json"
        index_ref,index_raw = link(path,"原資料索引 / Original evidence index")
        source = json.loads(index_raw)["cases"][cid]
        adjudication, _ = link(f"evidence/legacy226-restored/assets/{target}.json","対象の裁定記録 / Target adjudication")
        files = [register_ref,index_ref,adjudication]
        saved = {}
        for name,entry in source["inputs"].items():
            ref,_ = link(entry["path"],"元の入力 / Original "+name,entry["sha256"])
            files.append(ref)
        for name,entry in source["outputs"].items():
            ref,output = link(entry["path"],name,entry["sha256"])
            files.append(ref)
            if name in ("native.log","stdout.bin","stderr.bin"):
                saved[name] = output.decode(entry["encoding"]).splitlines()
        native,pyemuera = markers(family,cid,saved)
        basis = row["fields"]["observation_points_and_comparison"]
        if family=="aggregate-find":
            basis = json.loads(basis)[0]["diagnostic_scope"]
        heading = "既存の判定根拠を再接続。新規実行なし。 / Existing basis linked to the case. No new run."
        preview = "\n\n".join((heading,basis,"Emuera1824+v24\n"+"\n".join(native),"PyEmuera 3.0.0\n"+"\n".join(pyemuera)))
        newly_linked[cid] = dict(family="archived-basis",record_family=family,historical_verdict=row["scenario_verdict"],
            files=files,register_line=number,register_line_sha256=sha256(raw).hexdigest(),previous_index=path,
            comparison_basis=basis,selected_markers=dict(native=native,public_3_0=pyemuera),preview=preview)
    assert len(newly_linked)==12
    return newly_linked
