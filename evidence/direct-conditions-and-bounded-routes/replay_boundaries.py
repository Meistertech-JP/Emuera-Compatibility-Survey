"""Check v24's unreachable SAVEVAR/LOADVAR/REF bodies and sealed CLI boundaries."""
from hashlib import sha256
import json
from pathlib import Path,PurePosixPath
import re,subprocess,sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
NATIVE_ZIP_SHA="fd0dd5b83ab3f929e69de0b9af739fa9bf785b6f510b30d11aaf44db35af182a"
CURRENT="c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"
GROUP="evidence/varsave-ref-stop-replays-198/"
REF="evidence/refcommand210-observed-historical/"


def sha(raw):
    return sha256(raw).hexdigest()


def text(raw):
    for enc in ("utf16",) if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else ("utf8","cp932"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    raise UnicodeError("Unknown evidence encoding")


def source_boundary(path):
    assert sha(path.read_bytes())==NATIVE_ZIP_SHA
    with ZipFile(path) as z:
        exe,=[member for member in z.namelist() if member.endswith("/Emuera1824+v24.exe")]
        executable_pin=sha(z.read(exe))
        assert executable_pin=="14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
        members={}
        for suffix,lines in {
            "FunctionIdentifier.cs":{364:"SAVEVAR",365:"LOADVAR",368:"new REF_Instruction(false)",369:"new REF_Instruction(true)"},
            "Instraction.Child.cs":{1434:"class SAVEVAR_Instruction",1444:"throw new NotImplCodeEE()",
                1452:"class LOADVAR_Instruction",1462:"throw new NotImplCodeEE()",1510:"class REF_Instruction",1527:"throw new NotImplCodeEE()"},
            "ArgumentBuilder.cs":{1741:"!(wc.Current is IdentifierWord id) || wc.Current.Type != ','",
                1742:"return null"},
            "Word.cs":{33:"return 'A'"}
        }.items():
            member,=[name for name in z.namelist() if name.endswith("/"+suffix)]
            raw=z.read(member)
            actual=text(raw).splitlines()
            for line,needle in lines.items():
                assert needle in actual[line-1],(suffix,line,actual[line-1])
            members[member]={"sha256":sha(raw),"verified_lines":lines}
    return {"zip_sha256":NATIVE_ZIP_SHA,"executable_sha256":executable_pin,"members":members}


def replay(pyz,inputs,folder,flags,options,stdin):
    (folder/"CSV").mkdir(parents=True)
    for relative,raw in inputs.items():
        rel=PurePosixPath(relative)
        assert not rel.is_absolute() and ".." not in rel.parts
        path=folder/rel
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(raw)
    result=subprocess.run([sys.executable,*flags,str(pyz),*options],cwd=folder,input=stdin,capture_output=True,timeout=20,check=False)
    for name,data in (("stdout",result.stdout),("stderr",result.stderr)):
        (folder/(name+".bin")).write_bytes(data)
    assert all((folder/name).read_bytes()==raw for name,raw in inputs.items())
    return result


def main(archive,native,pyz,destination):
    assert sha(pyz.read_bytes())==CURRENT
    proof=source_boundary(native)
    cases={}
    with ZipFile(archive) as z:
        manifest={row["path"]:row for row in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def read(ref):
            key=ref["path"]
            raw=z.read(key)
            assert (len(raw),sha(raw))==(manifest[key]["size"],manifest[key]["sha256"]) and sha(raw)==ref["sha256"]
            return raw
        scope=json.loads(z.read(GROUP+"index.json"))["cases"]
        refs=json.loads(z.read(REF+"index.json"))["cases"]
        for cid,row in scope.items():
            if "replays" not in row:
                assert row["observed_post_command_observations"]==0 and row["historical_outcome"]=="unreached"
                continue
            old=row["replays"]["3.1.0.dev1"]
            inputs={name:read(ref) for name,ref in old["inputs"].items()}
            stored={item["role"]:read({"path":GROUP+item["file"],"sha256":item["sha256"]})
                    for item in row["new_replay_outputs"]["PyEmuera 3.1.0.dev1"]}
            old_utf8=True
            try:
                (stored["stdout"]+stored["stderr"]).decode("utf8")
            except UnicodeDecodeError:
                old_utf8=False
            flags=["-I","-B",*(["-X","utf8"] if old_utf8 else [])]
            result=replay(pyz,inputs,destination/"runs"/cid,flags,old["argv_options"],bytes.fromhex(old["stdin_hex"]))
            err=text(result.stderr)
            fault=re.search(r"(?m)^(?:ERB/)?SEARCHBOUND01\.ERB:(\d+): (E_\w+):",err)
            if fault is None:
                fault=re.search(r"(?im)^[^\r\n]*?\.ERB:(\d+): (E_\w+):",err)
            assert fault and int(fault[1])==old["stop_line"] and fault[2]==old["diagnostic"] and result.returncode==old["exit"],(cid,err)
            assert "AFTER" not in text(result.stdout) and "DONE" not in text(result.stdout)
            assert all(marker in text(result.stdout).splitlines() for marker in old["markers"])
            original=[read(ref) for ref in row["saved_native_outputs"]]
            assert all(part==original[0] for part in original)
            assert re.search(fr"\.ERBの{old['stop_line']}行目で",text(original[0]))
            cases[cid]={"historical_verdict":row["historical_verdict"],"stopline":old["stop_line"],
                        "cli_diagnostic":old["diagnostic"],"exit":result.returncode,
                        "current_observed_markers":old["markers"],"raw_cli_equal_to_previous":
                        {"stdout":result.stdout==stored["stdout"],"stderr":result.stderr==stored["stderr"]}}
        for cid in ("REFCOMMAND210_01","REFCOMMAND210_02"):
            current=refs[cid]
            inputs={}
            for item in current["inputs"]:
                name=item["file"]
                order="emuera.config" if name.endswith(".config") else (
                      "ERB/REF210.ERH" if name.endswith(".ERH") else "ERB/SEARCHBOUND01.ERB")
                inputs[order]=read({"path":REF+name,"sha256":item["sha256"]})
            folder=destination/"runs"/cid
            result=replay(pyz,inputs,folder,["-I","-B"],["--debug","."],b"")
            current_raw=(folder/".pyemuera/logs/emuera.log").read_bytes()
            archived=[read({"path":REF+ref["file"],"sha256":ref["sha256"]})
                      for ref in current["outputs"]["Emuera"]]
            assert archived==[current_raw,current_raw] and result.returncode==0
            cases[cid]={"historical_verdict":current["historical_verdict"],"call_control_outputlog_exact":True,"exit":0}
    assert len(cases)==12
    result={"survey_sha256":sha(archive.read_bytes()),"candidate_pyz_sha256":CURRENT,
            "source_check":proof,"child_cases":cases,
            "aggregate_scope":{"VARSAVE207_UNREACHED_PLAN":"20 planned observations remain unreachable in v24 after the first runtime throw.",
                               "REFCOMMAND210_UNREACHED_REBIND":"Parser rejection for the eight original command forms; the v24 instruction immediately throws even on a parsed command. CALL controls only bind on entry and write through."},
            "scope":"Native source and saved observations; current CLI reproduces the reachable portions of the child cases."}
    (destination/"readback.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(len(cases))

if __name__=="__main__":
    main(*(Path(name).resolve() for name in sys.argv[1:]))
