"""Independently validate replay streams and derive scope-aware comparison results."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

INDEX = "evidence/paired-launch-replays-20261127/index.json"
NATIVE_FIELDS = ("native_marker_match", "native_stop_line_match", "native_diagnostic_match")
GRAPHICS = {"GRAPHICSSCOPE_GCREATEEXPR", "GRAPHICSSCOPE_GCREATECMD",
            "GRAPHICSSCOPE_GCREATEDEXPR", "GRAPHICSSCOPE_GCREATEDCMD"}


def digest(raw):
    return sha256(raw).hexdigest()


def text_lines(raw):
    for encoding in ("utf-16",) if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "cp932"):
        try:
            return raw.decode(encoding).splitlines()
        except UnicodeError:
            continue
    raise ValueError("Invalid evidence encoding")


def in_order(expected, observed):
    it = iter(observed)
    return all(any(actual == marker for actual in it) for marker in expected)


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("survey", "run", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    raw_receipt = (args.run / "readback.json").read_bytes()
    replay = json.loads(raw_receipt)
    object_path = args.run / "replay-outputs.zip"
    assert replay["artifact_sha256"]["survey"] == digest(args.survey.read_bytes())
    assert replay["output_archive_sha256"] == digest(object_path.read_bytes())
    counts = Counter()
    cases = {}
    with ZipFile(args.survey) as survey, ZipFile(object_path) as output:
        assert not output.testzip()
        manifest = {r["path"]: (r["size"], r["sha256"]) for r in
                    json.loads(survey.read("manifests/public-file-set.json"))["files"]}

        def read(ref):
            raw = survey.read(ref["path"])
            assert manifest[ref["path"]] == (len(raw), digest(raw))
            assert ref["sha256"] == manifest[ref["path"]][1]
            return raw

        paired = json.loads(survey.read(INDEX))["cases"]
        assert set(replay["cases"]) == {k for k, v in paired.items() if v["family"] == "execution_condition_readback"}
        used = set()
        for cid, row in replay["cases"].items():
            old = paired[cid]
            assert old["historical_verdict"] == row["historic_verdict"]
            linkage = {"path": INDEX, "sha256": manifest[INDEX][1], "pointer": "/cases/" + cid}
            original = old["comparison"]
            actual = {}
            comparison = {}
            for side, version in (("public", "3.0.0"), ("candidate", "3.1.0.dev1")):
                run = row["runs"][side]
                actual[side] = {}
                for name, pin in run["outputs"].items():
                    member = "objects/" + pin + ".bin"
                    raw = output.read(member)
                    assert digest(raw) == pin, member
                    actual[side][name] = raw
                    used.add(member)
                saved = original["runs"][version]
                expected = {key: read(value) for key, value in saved["outputs"].items()}
                saved_exit = saved["exit"] if "exit" in saved else saved["exit_code"]
                saved_state = {k: saved[k] for k in ("slot_preserved", "slot_readonly") if k in saved}
                flags = {"exit_code": run["exit_code"] == saved_exit, "filesystem_state": run["filesystem_state"] == saved_state}
                flags.update({name: actual[side].get(name) == expected.get(name)
                              for name in actual[side].keys() | expected.keys()})
                assert flags == run["saved_outputs_match"], (cid, side)
                comparison[side] = flags
                counts[side + ("_exact" if all(flags.values()) else "_changed")] += 1
            native = original["native"]
            for ref in native["outputs"]:
                read(ref)
            expected = native["markers"]
            explicit_markers = in_order(expected, text_lines(actual["candidate"]["stdout"])) if expected else None
            if all(comparison["candidate"].values()):
                flags = {k: original["runs"]["3.1.0.dev1"].get(k) for k in NATIVE_FIELDS}
                status = "same_raw_outputs_as_reviewed_candidate"
            elif cid in GRAPHICS:
                assert native["stop_line"] is None and native["diagnostic"] is None
                assert expected in (["AFTER=1","DONE"], ["AFTER=0","DONE"])
                assert explicit_markers and row["runs"]["candidate"]["exit_code"] == 0, cid
                assert any(in_order(expected, text_lines(read(ref))) for ref in native["outputs"]), cid
                assert text_lines(actual["candidate"]["stderr"]) == [
                    "[PyEmuera warning] OUTPUTLOG writes the bounded text history under .pyemuera/logs; review it before sharing."], cid
                flags = dict.fromkeys(NATIVE_FIELDS, True)
                status = "matches_saved_native_return_and_continuation"
            else:
                flags = dict.fromkeys(NATIVE_FIELDS)
                status = "raw_change_needs_semantic_review"
            counts[status] += 1
            cases[cid] = {"historical_verdict": old["historical_verdict"], "archive_comparison": linkage,
                          "native_observations": flags, "current_qualification": status,
                          "saved_output_equality": comparison}
        assert used == set(output.namelist())
    assert len(cases) == 103
    result = dict(survey_sha256=replay["artifact_sha256"]["survey"], run_receipt_sha256=digest(raw_receipt),
                  engine_sha256=replay["artifact_sha256"]["candidate"], count=len(cases), counts=dict(counts),
                  scope="Original verdicts retained. Native side uses archived observations; current observations come from fresh CLI runs.",
                  cases=cases)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, sort_keys=True)
    print(json.dumps(dict(counts)))


if __name__ == "__main__":
    main()




