"""Verify case marker blocks, preserving the measured ADDSPCHARA wrap as a separate observation."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
WRAPPED="addspchara-lifecycle-20261113-215"
CONTINUATION="STR]"


def sha(data):
    return sha256(data).hexdigest()


def main(survey,work):
    replay=json.loads((work/"replay.json").read_bytes())
    assert replay["survey_sha256"]==sha(survey.read_bytes())
    cases={}
    folds={}
    counts=Counter()
    with ZipFile(survey) as z:
        for cohort,run in replay["launch_batches"].items():
            prefix=f'evidence/{run["source_group"]}/'
            source=json.loads(z.read(prefix+"index.json"))["cases"]
            targets={cid:source[cid] for cid in run["cases"]}
            row=next(iter(targets.values()))
            native=[z.read(prefix+ref["file"]) for ref in row["outputs"]["Emuera"]]
            assert native[0]==native[1] and sha(native[0])==run["native_history_sha256"]
            base=work/cohort
            public=(base/"public/history.bin").read_bytes()
            current=(base/"candidate/history.bin").read_bytes()
            assert public==z.read(prefix+row["outputs"]["PyEmuera"][0]["file"])==current
            assert all(arm["exit"]==0 for arm in run["trials"].values())
            assert {key:arm["streams"] for key,arm in run["trials"].items()}=={
                role:{name:sha((base/role/(name+".bin")).read_bytes()) for name in ("history","stdout","stderr")}
                for role in ("public","candidate")}
            assert run["trials"]["public"]["streams"]==run["trials"]["candidate"]["streams"]
            original=native[0].decode("utf16").splitlines()
            actual=current.decode("utf16").splitlines()
            if cohort==WRAPPED:
                index,=[i for i,text in enumerate(original) if text.startswith("O14 ") and text.endswith("SPECIAL10_")]
                assert original[index+1]==CONTINUATION
                folds[cohort]={"line_1_based":index+1,"native_raw_rows":original[index:index+2],
                               "rejoined":original[index]+original[index+1]}
                original[index:index+2]=[folds[cohort]["rejoined"]]
                assert original==actual and native[0]!=current
            else:
                assert native[0]==current
            category="history_native_equal_after_recorded_wrap" if cohort==WRAPPED else "history_native_byte_equal"
            available=Counter(actual)
            for cid,entry in targets.items():
                all_markers=entry["compared_markers"]
                assert all_markers
                missing=Counter(all_markers)-available
                if missing:
                    print(cid,missing,flush=True)
                    raise AssertionError("Archived marker is absent")
                assert cid not in cases
                cases[cid]={"historical_verdict":entry["historical_verdict"],"batch":cohort,
                            "markers":all_markers,"observation":category}
                counts[category]+=1
    assert len(cases)==100
    result={"survey_sha256":replay["survey_sha256"],"candidate_pyz_sha256":replay["engine_sha256"]["candidate"],
            "counts":dict(counts),"cases":cases,"folds":folds,
            "scope":"Exact current and public CLI streams. Native histories match raw bytes in four fixtures and match after a single recorded display wrap in ADDSPCHARA. Natural Native exit was not observed."}
    (work/"scoped-readback.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(dict(counts),len(folds))

if __name__=="__main__":
    assert __debug__
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
