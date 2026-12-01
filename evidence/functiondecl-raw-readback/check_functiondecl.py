"""Check the packaged FUNCTION declaration histories and diagnostic scopes."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import sys

INDEX="evidence/functiondecl-raw-readback/index.json"

def dig(raw):
    return sha256(raw).hexdigest()

def verify(read):
    rows=json.loads(read(INDEX))
    original=json.loads(read("evidence/paired-launch-replays-20261127/index.json"))["cases"]
    counts=Counter()
    for cid,row in rows["cases"].items():
        prior=original[cid]
        assert row["historical_verdict"]==prior["historical_verdict"]
        c=prior["comparison"]
        files={}
        for ref in row["files"]:
            raw=read(ref["path"])
            assert len(raw)==ref["bytes"] and dig(raw)==ref["sha256"]
            files[ref["label"]]=raw
        assert all(dig(files[name])==pin for name,pin in row["input_hashes"].items())
        native=files["Native 1 display history"]
        assert native==files["Native 2 display history"]
        for stream in ("stdout","stderr"):
            assert dig(files[f"PyEmuera 3.0.0 {stream}"])==c[f"public_3_0_{stream}_sha256"]
            assert dig(files[f"PyEmuera replay 806a53a8 {stream}"])==c[f"candidate_{stream}_sha256"]
        scope=row["observation"]
        if scope["kind"]=="exported_history_byte_identical":
            replay=files["PyEmuera replay 806a53a8 exported history"]
            assert replay==native and dig(replay)==c["candidate_history_sha256"]
        else:
            assert scope["kind"]=="same_prefix_and_diagnostic"
            lines=native.decode("utf-16").splitlines()
            index,=[i for i,line in enumerate(lines) if "の11行目でエラー" in line]
            assert f'エラー内容：{scope["body"]}' in lines
            assert lines[:index]==files["PyEmuera replay 806a53a8 stdout"].decode("cp932").splitlines()
            assert f'ERB/SEARCHBOUND01.ERB:11: E_METHOD_CONTEXT: {scope["body"]}' in files["PyEmuera replay 806a53a8 stderr"].decode("cp932").splitlines()
        for strict in row["separate_strict_native_observation"]:
            name=strict["mode"]+" · separate strict "
            assert dig(files[name+"config"])==strict["config_sha256"]!=c["config_sha256"]
            assert dig(files[name+"history"])==strict["log_sha256"]
            assert "解釈不可能な行があるためEmueraを終了" in files[name+"history"].decode("utf-16")
        counts[scope["kind"]]+=1
    assert counts=={"exported_history_byte_identical":10,"same_prefix_and_diagnostic":2}
    return {"cases":len(rows["cases"]),"scope_counts":dict(counts)}

if __name__=="__main__":
    assert __debug__
    with ZipFile(Path(sys.argv[1])) as z:
        print(json.dumps(verify(z.read)))

