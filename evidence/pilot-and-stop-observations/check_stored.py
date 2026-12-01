"""Recalculate the 13 scoped case comparisons from the archived and new raw evidence."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

PREFIX="evidence/pilot-and-stop-observations/"

def lines(raw):
    if raw.startswith(b"\xff\xfe"):
        return raw.decode("utf-16").splitlines()
    try:
        return raw.decode("utf-8-sig").splitlines()
    except UnicodeError:
        return raw.decode("cp932").splitlines()

def sha(raw):
    return sha256(raw).hexdigest()

def main(archive):
    with ZipFile(archive) as z:
        files={r["path"]:(r["size"],r["sha256"]) for r in
               json.loads(z.read("manifests/public-file-set.json"))["files"]}
        root=Path(__file__).resolve().parents[2]
        def read(path):
            raw=z.read(path)
            assert (len(raw),sha(raw))==files[path],path
            if path.startswith(PREFIX):
                assert raw==(root/path).read_bytes(),path
            return raw
        def get(ref):
            raw=read(ref["path"])
            assert sha(raw)==ref["sha256"] and len(raw)==ref.get("size",len(raw))
            return raw
        audit={r["case_id"]:r for r in map(json.loads,gzip.decompress(read("results/case-audit-public.jsonl.gz")).splitlines())}
        records=json.loads(read(PREFIX+"index.json"))
        assert records["pilot_count"]==10 and len(records["cases"])==13
        linked=set()
        for cid,row in records["cases"].items():
            assert row["historical_verdict"]==audit[cid]["verdict"]
            for ref in row["files"]:
                get(ref)
                linked.add(ref["path"])
            family=row["family"]
            if family=="postfatal":
                evidence=row["replay"]
                expected=evidence["selected_post_error_values"]
                assert row["historical_verdict"]=="blocked" and len(row["native_queries"])==4
                for ref in row["native_queries"]:
                    text=lines(get(ref))
                    marker="OBS31A N=" if ref["path"].endswith("-1.txt") else "OBS31B N="
                    [value]=[line.removeprefix(marker) for line in text if line.startswith(marker)]
                    assert dict(entry.split("=",1) for entry in value.split("|"))==expected
                    assert any(s.startswith("REVIEW.ERBの20行目でエラー") for s in text)
                for run in evidence["runs"].values():
                    document=json.loads(get(run["output"]))
                    assert document==run["report"]
                    assert document["selected_post_error_values"]==expected
                    assert document["diagnostic"]["line"]==20
                body=evidence["runs"]["candidate"]["report"]["diagnostic"]["message"]
                assert all("エラー内容："+body in lines(get(ref)) for ref in row["native_queries"])
                continue
            markers=row["markers"]
            if family=="completed_prefix":
                prefix=" ".join(markers[0].split()[:2])+" "
                streams=[get(x) for x in row["logs"].values()]
                streams.extend(get(row["runs"][side]["outputs"]["stdout"]) for side in ("public","candidate"))
                assert len(streams)==5
                assert all([l for l in lines(raw) if l.startswith(prefix)]==markers for raw in streams)
                assert all(row["runs"][s]["returncode"]==1 for s in row["runs"])
                continue
            assert family=="instrumented_pilot"
            original=get(row["original_fixture"])
            fixture=get(row["fixture"])
            if cid=="PRINTW01":
                expected=original.replace(b"PRINTW WAITMARK\r\n",b"PRINTL ARM_PRINTW01\r\nOUTPUTLOG\r\nPRINTW WAITMARK\r\n")
                expected=expected.replace(b"PRINTL AFTERWAIT\r\n",b"PRINTL AFTERWAIT\r\nOUTPUTLOG\r\n")
                before=lines(get(row["pre_input"]))
                assert "ARM_PRINTW01" in before and "AFTERWAIT" not in before
                assert row["native"]["process"]["input_sent"]
            else:
                anchor=row["instrumentation"].removeprefix("one OUTPUTLOG before ").encode("ascii")
                eol=b"\r\n" if b"\r\n" in original else b"\n"
                old=anchor+eol
                assert original.count(old)==1
                expected=original.replace(old,b"OUTPUTLOG"+eol+old)
                assert not row["native"]["process"]["input_sent"]
            assert expected==fixture and row["native"]["process"]["desktop_closed"]
            native=lines(get(row["native"]["log"]))
            assert [l for l in native if l in markers]==markers
            for run in row["cli"].values():
                stdout=lines(get(run["outputs"]["stdout"]))
                stderr=lines(get(run["outputs"]["stderr"]))
                if cid=="PRINTW01":
                    stdout=[l.removeprefix("> ") for l in stdout]
                    assert run["stdin_hex"]=="4142430a300a" and run["rc"]==0
                assert [l for l in stdout if l in markers]==markers
                if cid in ("SIFBLANK01","P25MIN01"):
                    assert "AFTER" not in native and "AFTER" not in stdout
                if cid=="P25MIN01":
                    assert any(f"{cid}.ERBの5行目でエラー" in l for l in native)
                    assert any(f"{cid}.ERB:5:" in l for l in stderr)
        print(json.dumps({"cases":13,"new_native_pilot_cases":10,"linked_assets":len(linked),
                          "saved_native_debugger_queries":4,"completed_prefix_cases":2}))

if __name__=="__main__":
    main(Path(sys.argv[1]))

