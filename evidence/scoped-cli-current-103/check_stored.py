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


def stopped_args(cid, original, actual, read):
    """Read argument evaluation from synchronized line markers in the archived runs."""
    prefix = "ARG " + cid.removeprefix("BARHTML_GUARDS_20261116_") + " "
    if not cid.startswith("BARHTML_GUARDS_20261116_"):
        return None

    sources = [ref for ref in original["inputs"] if ref["relative_name"] == "ERB/MAIN.ERB"]
    assert len(sources) == 1 and "PRINTFORML " + prefix in read(sources[0]).decode("utf-8-sig"), cid

    def select(raw):
        return [line for line in text_lines(raw) if line.startswith(prefix)]

    assert len(original["native"]["outputs"]) == 1, cid
    native = select(read(original["native"]["outputs"][0]))
    public = select(actual["public"]["stdout"])
    candidate = select(actual["candidate"]["stdout"])
    if not native:
        return None
    return {"native": native, "public_3_0": public, "candidate": candidate,
            "equal": native == public == candidate}


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("survey", "run", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    raw_receipt = (args.run / "readback.json").read_bytes()
    replay = json.loads(raw_receipt)
    object_path = args.run / "replay-outputs.zip"
    assert replay["artifact_sha256"]["survey"] == "9b08f1849cc3738b7a4da89c7c97e5ec336b9a3745be5964ae3d170b580c4b09"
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

        pair_raw = survey.read(INDEX)
        assert digest(pair_raw) == "77ab8197fd2386dba58a02a795bc8f6b9402742a2630b4be6e57d8ac5d953272"
        assert digest(survey.read("results/survey.json")) == "499652bad50c7e39576df8cbbc7d718d2aabd23d3c79298c8dfbdfd6dca4501f"
        prefix = "evidence/scoped-cli-current-103/"
        packaged = json.loads(survey.read(prefix + "index.json"))
        assert packaged["source_survey_sha256"] == replay["artifact_sha256"]["survey"]
        assert packaged["engine_sha256"] == replay["artifact_sha256"]
        assert digest(survey.read(prefix + "run/readback.json")) == digest(raw_receipt)
        assert digest(survey.read(prefix + "run/replay-outputs.zip")) == replay["output_archive_sha256"]
        paired = json.loads(pair_raw)["cases"]
        assert set(replay["cases"]) == {k for k, v in paired.items() if v["family"] == "execution_condition_readback"}
        used = set()
        assert set(packaged["cases"]) == set(replay["cases"])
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
            record = packaged["cases"][cid]
            assert all(record[key] == value for key, value in cases[cid].items()), cid
            assert record["record"] == row
            if flags["native_marker_match"] is None and flags["native_diagnostic_match"] and flags["native_stop_line_match"]:
                observed = stopped_args(cid, original, actual, read)
                if observed:
                    cases[cid]["stopped_argument_observation"] = observed
                    counts["stopped_argument_matches" if observed["equal"] else "stopped_argument_differences"] += 1
            links = {ref["path"]: ref for ref in record["files"]}
            assert len(links) == len(record["files"])
            pins = {ref["sha256"] for ref in links.values()}
            refs = original["inputs"] + native["outputs"]
            assert all(ref["path"] in links and links[ref["path"]]["sha256"] == ref["sha256"] for ref in refs), cid
            assert pins == {ref["sha256"] for ref in refs} | {
                pin for run in row["runs"].values() for pin in run["outputs"].values()}, cid
            for ref in links.values():
                assert len(read(ref)) == ref["size"], cid
        assert used == set(output.namelist())
    published_counts = {key: value for key, value in counts.items() if not key.startswith("stopped_argument_")}
    assert len(cases) == 103 and packaged["counts"] == published_counts
    result = dict(survey_sha256=replay["artifact_sha256"]["survey"], run_receipt_sha256=digest(raw_receipt),
                  engine_sha256=replay["artifact_sha256"]["candidate"], count=len(cases), counts=dict(counts),
                  scope="Original verdicts retained. Native side uses archived observations; current observations come from fresh CLI runs.",
                  cases=cases)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, sort_keys=True)
    print(json.dumps(dict(counts)))


if __name__ == "__main__":
    main()




