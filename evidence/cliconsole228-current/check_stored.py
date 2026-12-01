"""Verify the saved Native, redirected CLI and classic-conhost CASE228 comparison."""
from hashlib import sha256
import json
import re
import sys
from zipfile import ZipFile

GROUP = "evidence/cliconsole228-current"
INDEX = GROUP + "/index.json"
CASE = "CLICONSOLE228_PRECONDITION"
OLD = "evidence/cliconsole228-host-replay-followup"
SOURCE = "evidence/console-host-observations-originals"


def digest(raw):
    return sha256(raw).hexdigest()


def dimensions(raw):
    text = raw.decode("utf-16")
    assert "DONE_CASE228" in text
    result = {name: int(value) for name, value in re.findall(r"(CLIENT(?:WIDTH|HEIGHT))=(\d+)", text)}
    assert set(result) == {"CLIENTWIDTH", "CLIENTHEIGHT"}
    return result


def verify(archive):
    result = json.loads(archive.read(INDEX))
    assert set(result["cases"]) == {CASE}
    row = result["cases"][CASE]
    prior = json.loads(archive.read(OLD + "/index.json"))["cases"][CASE]
    original = json.loads(archive.read(SOURCE + "/index.json"))["cases"][CASE]
    assert row["historical_verdict"] == prior["historical_verdict"] == original["historical_verdict"] == "blocked"
    raws = {}
    for ref in row["files"]:
        assert ref["label"] not in raws
        raw = archive.read(ref["path"])
        assert digest(raw) == ref["sha256"] and len(raw) == ref["bytes"], ref["path"]
        raws[ref["label"]] = raw
    for ref in original["inputs"]:
        name = ref["file"].split("/", 1)[1]
        assert digest(raws["Fixture " + name]) == row["fixtures"][name] == ref["sha256"]
    original_runs = {run["run_id"]: run for run in prior["native_and_redirected"]["runs"]}
    assert row["native_and_redirected"].keys() == original_runs.keys() and len(original_runs) == 6
    for key, run in row["native_and_redirected"].items():
        assert run["outputs"] == original_runs[key]["outputs"]
        for name, pin in run["outputs"].items():
            assert digest(raws[f"{key} {name}"]) == pin
        if key.startswith("Native-"):
            assert run["exit_code"] is None
            assert run["measurement"] == dimensions(raws[key + " emuera.log"]) == {
                "CLIENTWIDTH": 760, "CLIENTHEIGHT": 461}
        else:
            assert run["exit_code"] == 1 and run["stop_line"] == 5 and run["diagnostic"] == "E_PLATFORM"
            assert b"CASE228.ERB:5: E_PLATFORM" in raws[key + " stderr.bin"]
            assert b"DONE_CASE228" not in raws[key + " stdout.bin"]
    classic = row["explicit_conhost"]
    assert len(classic) == 4 and len(row["console_samples"]) == 4
    for key, run in classic.items():
        assert run["process_exit"] == 0 and run["finished_observed"] and not run["input_sent"]
        assert run["isolated_desktop"]
        raw = raws[key + " classic conhost log"]
        logged = dimensions(raw)
        assert digest(raw) == run["sha256"] and run["measurement"] == logged
        samples = row["console_samples"][key]
        assert samples
        bounds = {(r[2] - r[0], r[3] - r[1]) for r in samples}
        assert bounds == {(logged["CLIENTWIDTH"], logged["CLIENTHEIGHT"])} == {(640, 450)}
        assert run["own_console_dimensions"] == [[640, 450]]
    assert row["runs"] == 10
    return {"cases": 1, "native": 2, "redirected": 4, "classic_conhost": 4}


if __name__ == "__main__":
    [name] = sys.argv[1:]
    with ZipFile(name) as archive:
        print(json.dumps(verify(archive)))

