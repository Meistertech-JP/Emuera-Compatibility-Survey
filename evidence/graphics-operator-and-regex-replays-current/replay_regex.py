"""Verify the stored evaluation-order and STRCMP observations or replay the CLI."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

GROUP = "evidence/regex-strcmp-current-09"
INDEX = GROUP + "/index.json"


def digest(raw):
    return sha256(raw).hexdigest()


def markers(lines):
    return [line for line in lines if line in ("BEFORE", "AFTER")
            or line.endswith("_EVAL") or line.startswith("RESULT=")]


def verify(z, public=None, candidate=None):
    def checked(ref):
        raw=z.read(ref["path"])
        assert digest(raw)==ref["sha256"] and len(raw)==ref["bytes"],ref["path"]
        return raw

    d=json.loads(z.read(INDEX))
    assert len(d["cases"])==9
    counts={"regex_order":0,"strcmp":0,"cli_replays":0}
    for case,row in d["cases"].items():
        roles={f["label"]:checked(f) for f in row["files"]}
        assert len(roles)==len(row["files"])
        native=row["native_expected"]
        current=row["runs"]["current"]
        stdout=roles["Current stdout"].decode("utf-8-sig").splitlines()
        stderr=roles["Current stderr"].decode("utf-8-sig")
        if row["family"]=="regex_order":
            assert markers(roles["Native OUTPUTLOG"].decode("utf-16").splitlines())==native
            assert markers(roles["Archived 3.0.0 stdout"].decode("utf-8-sig").splitlines())!=native
            assert markers(stdout)==native
            if row["stop_line"] is None:
                assert current["returncode"]==0 and "DONE" in stdout
            else:
                assert current["returncode"]==1
                assert f"{case}.ERB:{row['stop_line']}: E_REGEX:" in stderr
                assert row["native_diagnostic_body"] in stderr
        else:
            assert row["family"]=="strcmp" and roles["Native screen"].startswith(b"BM")
            prior=json.loads(z.read("evidence/strcmp-current/index.json"))["cases"][case]
            assert prior["native_screen_lines"]==native
            assert roles["Public replay stdout"]==roles["Archived 3.0.0 stdout"]
            assert stdout==native+['> 0'] and not stderr and current["returncode"]==0
        counts[row["family"]]+=1
        for side,pyz in (("public",public),("current",candidate)):
            if pyz is None or side not in row["runs"]:
                continue
            receipt=row["runs"][side]
            pin = "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff" if side == "current" else receipt["engine_sha256"]
            assert digest(pyz.read_bytes()) == pin
            with TemporaryDirectory(prefix="emuera-order-replay-") as scratch:
                root=Path(scratch)
                (root/"ERB").mkdir()
                (root/"CSV").mkdir()
                (root/"ERB"/(case+".ERB")).write_bytes(roles["ERB"])
                if row["family"]=="regex_order":
                    (root/"emuera.config").write_bytes(roles["Native settings"])
                flags=["-X","utf8"] if row["family"]=="regex_order" else []
                options=["--debug","--no-wait"] if flags else []
                proc=subprocess.run([sys.executable,"-I","-B",*flags,str(pyz),".",*options],
                                    cwd=root,input=bytes.fromhex(receipt["stdin_hex"]),
                                    capture_output=True,timeout=30)
            label="Current" if side=="current" else "Public replay"
            assert (proc.returncode,proc.stdout,proc.stderr)==(
                receipt["returncode"],roles[label+" stdout"],roles[label+" stderr"]),case
            counts["cli_replays"]+=1
    assert counts["regex_order"]==5 and counts["strcmp"]==4
    return counts


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey",type=Path)
    for label in ("public","candidate"):
        parser.add_argument("--"+label,type=lambda v:Path(v).resolve(strict=True))
    args=parser.parse_args()
    with ZipFile(args.survey) as z:
        print(json.dumps(verify(z,args.public,args.candidate)))
