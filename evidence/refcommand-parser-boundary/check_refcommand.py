"""Read back the REF/REFBYNAME boundary from bundled sources and raw histories."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

GROUP = "evidence/refcommand210-observed-historical/"
INDEX = GROUP + "index.json"
NATIVE = "vendor/emuera/Emuera1824-v24-with-notices.zip"


def digest(raw):
    return sha256(raw).hexdigest()


def verify(archive, record):
    index = archive.read(INDEX)
    assert digest(index) == record["case_index_sha256"]
    cases = json.loads(index)["cases"]
    aggregate = cases[record["aggregate_case"]]
    assert aggregate["historical_verdict"] == record["historical_verdict"] == "unverified"
    assert len(record["cases"]) == 10 and list(record["cases"])[2:] == aggregate["related_case_ids"]
    with ZipFile(BytesIO(archive.read(NATIVE))) as bundle:
        original = bundle.read("Emuera1824+v24.zip")
    assert digest(original) == record["native_zip_sha256"]
    with ZipFile(BytesIO(original)) as source:
        for row in record["source"]:
            raw = source.read(row["member"])
            assert digest(raw) == row["sha256"]
            lines = raw.decode("utf-8-sig").splitlines()
            assert all(fragment in lines[int(n)-1] for n, fragment in row["lines"].items())
    for case_id, row in record["cases"].items():
        historical = cases[case_id]
        inputs = {ref["file"]: ref["sha256"] for ref in historical["inputs"]}
        assert inputs == row["input_sha256"] and len(inputs) == 3
        for path, pin in inputs.items():
            assert digest(archive.read(GROUP + path)) == pin
        for engine, observation in row["outputs"].items():
            files = {GROUP + f["file"]: f["sha256"] for f in historical["outputs"][engine]}
            assert files == observation["files"]
            histories = []
            for path, pin in files.items():
                raw = archive.read(path)
                assert digest(raw) == pin
                if path.endswith("/emuera.log"):
                    histories.append(raw.decode("utf-16").splitlines())
            assert histories and all(rows == histories[0] for rows in histories)
            display = histories[0]
            markers = [line for line in display if line.startswith(("CASE210_", "BEFORE|", "CONTROL_WRITE|"))]
            assert markers == observation["markers"]
            assert markers[0] == "CASE210_" + case_id[-2:] + "_BEGIN"
            assert len([m for m in markers if m.startswith("BEFORE|")]) == 1
            if case_id in aggregate["related_case_ids"]:
                assert not any(line.startswith(("BOUND_B|", "WRITE_B|", "REBOUND_A|", "WRITE_A|")) for line in display)
                assert not any(line.endswith("_DONE") for line in markers)
                if engine == "Emuera":
                    assert any("14行目でエラーが発生しました" in line for line in display)
                    assert any("書式が間違っています" in line for line in display)
                else:
                    stderr, = [archive.read(name) for name in files if name.endswith("/verified.stderr.bin")]
                    assert b":14" in stderr and b"E_ARGUMENT" in stderr
            else:
                assert any(m.startswith("CONTROL_WRITE|") for m in markers)
                assert markers[-1] == "CASE210_" + case_id[-2:] + "_DONE"
        assert row["outputs"]["Emuera"]["markers"] == row["outputs"]["PyEmuera"]["markers"]
    return {"source_members": len(record["source"]), "rebind_cases_stopped_at_line_14": len(aggregate["related_case_ids"]),
            "call_write_through_controls": 2, "post_rebind_writes_observed": 0,
            "historical_verdict": aggregate["historical_verdict"]}


def verify_public(archive):
    record = json.loads(archive.read("evidence/refcommand-parser-boundary/index.json"))
    result = verify(archive, record["guard"])
    case = record["cases"][record["guard"]["aggregate_case"]]
    assert case["historical_verdict"] == result["historical_verdict"]
    for row in case["files"]:
        raw = archive.read(row["path"])
        assert len(raw) == row["bytes"] and digest(raw) == row["sha256"]
    return result


if __name__ == "__main__":
    assert __debug__
    [package] = map(Path, sys.argv[1:])
    with ZipFile(package) as archive:
        print(json.dumps(verify_public(archive)))