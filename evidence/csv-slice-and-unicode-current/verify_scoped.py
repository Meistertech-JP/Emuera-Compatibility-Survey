"""Compare current CLI with the retained CSV, slice and Unicode observations."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
GROUP="evidence/remaining-96-20261117/"
CLI_ERROR=re.compile(r"(?m)^(?:ERB/)?[A-Z_.]+\.ERB:(\d+): (E_\w+): ([^\r\n]+)")
NATIVE_ERROR=re.compile(r"(?m)^[A-Z_.]+\.ERBの(\d+)行目で(?:予期しない)?エラーが発生しました")
NATIVE_BODY=re.compile(r"(?m)^エラー内容：([^\r\n]+)")
HELPER=re.compile(r"^ARG(\d+) COUNT=(\d+) ORDER=(\d+)(?:\s|$)")


def sha(raw):
    return sha256(raw).hexdigest()


def decode(raw):
    return raw.decode("utf16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "cp932")


def stopline(text,regex):
    match=regex.search(text)
    return int(match[1]) if match else None


def read_csv(sem, current, native):
    n=sem["readbacks"][0]
    assert n["mode"]=="native-01"
    markers=n["canonical_markers"]
    stems={row.split(" ",1)[0].split("=",1)[0] for row in markers}
    saved=native.splitlines()
    for fold in sorted(n["documented_wrap_joins"],key=lambda row:row["raw_line_1based"],reverse=True):
        pos=fold["raw_line_1based"]-1
        assert saved[pos-1:pos+1]==[fold["previous"],fold["continuation"]]
        saved[pos-1:pos+1]=[fold["previous"]+fold["continuation"]]
    assert [row for row in saved if row.split(" ",1)[0].split("=",1)[0] in stems]==markers
    observed=[row for row in current if row.split(" ",1)[0].split("=",1)[0] in stems]
    return {"semantic_markers_equal":observed==markers,"selected":observed,
            "native_recorded_line":n["stop"]["line"],"source_wrap_joins":len(n["documented_wrap_joins"])}


def read_slice(sem,current,case,native):
    n=sem["readbacks"][0]
    helpers=[list(map(int,mat.groups())) for line in current if (mat:=HELPER.match(line)) is not None]
    selected=[line for line in current if line.startswith(f"AFTER {case} ")]
    archived_helpers=[list(map(int,mat.groups())) for line in native.splitlines() if (mat:=HELPER.match(line)) is not None]
    assert archived_helpers==n["helper_observations"]
    flags={"semantic_markers_equal":helpers==n["helper_observations"],"current_helpers":helpers,"selected":selected}
    if "stop_erb_line" in n:
        flags["semantic_markers_equal"] &= not selected
        flags["native_recorded_line"]=n["stop_erb_line"]
        return flags

    expected=n["logical_selected_record"]
    segments=[item["raw_segment"] for item in n["selected_raw_segments"]]
    assert all(text in native for text in segments)
    assert "".join(text.rstrip("\r\n") for text in segments)==expected
    if len(selected)!=1:
        flags["semantic_markers_equal"]=False
        return flags
    flags["selected_return_and_routing_equal"]=selected[0]==expected
    flags["semantic_markers_equal"] &= flags["selected_return_and_routing_equal"]
    return flags


def read_unicode(sem,current,raw_native):
    n=sem["runs"][0]
    case=sem["condition"]["id"]
    if "after" not in n:
        trace=[l for l in current if l.startswith("ARG "+case+" ")]
        return {"semantic_markers_equal":trace==n["helper_trace"] and not any(x.startswith("AFTER "+case+" ") for x in current),
                "selected":trace}
    after=n["after"]["normalized_numeric_marker"]
    units=n["units"]["normalized_numeric_marker"]
    for field in ("after","units"):
        native_lines=raw_native.splitlines()
        for row in n[field]["physical_lines"]:
            assert native_lines[row["line"]-1]==row["text"]
    direct=n["raw_direct_render_line"]
    assert direct in raw_native
    revealed=[line for line in current if line.startswith("RAW "+case+" ")]
    return {"semantic_markers_equal":current.count(after)==current.count(units)==1 and
                any(line.startswith("DONE ") for line in current),
            "direct_render_equal":revealed==[direct],"selected":[after,units,*revealed]}


def main(survey,work):
    replay=json.loads((work/"replay.json").read_bytes())
    assert replay["survey_sha256"]==sha(survey.read_bytes())
    selected={}
    counts=Counter()
    with ZipFile(survey) as z:
        index=json.loads(z.read(GROUP+"index.json"))
        rows={row["case_id"]:row for row in index["cases"]}
        for launch in index["batches"]:
            batch=launch["batch_id"]
            retained=replay["batches"][batch]
            assert retained["results"]["public"]["matches_archived_public_output"]
            assert retained["results"]["public"]["matches_archived_public_exit"]
            native_raw,alternate,public_raw=[z.read(GROUP+mode["raw"]["path"]) for mode in launch["modes"]]
            assert [sha(raw) for raw in (native_raw,alternate,public_raw)]==retained["saved_streams"]
            native=decode(native_raw)
            place=work/batch/"candidate"
            out=(place/"stdout.bin").read_bytes()
            err=(place/"stderr.bin").read_bytes()
            assert sha(out)==retained["results"]["candidate"]["streams"]["stdout"]
            assert sha(err)==retained["results"]["candidate"]["streams"]["stderr"]
            current=decode(out).splitlines()
            diagnostic=CLI_ERROR.search(decode(err))
            body=NATIVE_BODY.search(native)
            native_line=stopline(native,NATIVE_ERROR)
            current_line=stopline(decode(err),CLI_ERROR)
            for cid in launch["case_ids"]:
                source=rows[cid]
                sem=source["saved_semantic_readback"]
                group=source["group"]
                if group=="csv-remaining-execution":
                    projection=read_csv(sem,current,native)
                elif group=="string-slice-repaired-comparison":
                    projection=read_slice(sem,current,cid,native)
                else:
                    projection=read_unicode(sem,current,native)
                selected[cid]={"historical_verdict":source["record"]["scenario_verdict"],"group":group,"batch":batch,
                               **projection,"native_stopline":native_line,"current_stopline":current_line,
                               "stopline_equal":native_line==current_line,
                               "native_error_body":body[1] if body else None,
                               "current_error_body":diagnostic[3] if diagnostic else None}
                counts[(group,projection["semantic_markers_equal"],native_line==current_line)]+=1
    assert len(selected)==96
    summary={"cases":selected,"counts":{str(k):v for k,v in counts.items()},"survey_sha256":replay["survey_sha256"],
             "candidate_pyz_sha256":replay["pins"]["candidate"],"launches_per_cli":81}
    (work/"scoped-readback.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(counts)


if __name__=="__main__":
    assert __debug__
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
