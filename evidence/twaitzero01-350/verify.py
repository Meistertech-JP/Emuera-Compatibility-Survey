"""Check saved TWAITZERO01 progress markers without running any game or GUI."""
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

CASE = "TWAITZERO01"
HERE = "evidence/twaitzero01-350/"
HISTORY = "evidence/twaitzero-observation-20261117/"
NATIVE = "evidence/native-v24/main-review06/"
ENVS = ("windows-cpython", "windows-pypy", "linux-cpython", "linux-pypy")
BUILDS = {
    "3.2.0": "091f916d89ed7ba1d401739bf7c0fee962a1a17103fcac8c8f9c2f42a24018f0",
    "3.5.0": "f6f46e8aef824440c93ad3db5d04873ec224c5252ad3ec93ac179443b2388c11",
}
EXE = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
CROP = "ff93b2bd671e60aa46e1f726412578c334df43d743f08afc58d2d17bb354e6d6"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check(ok, where):
    if not ok:
        raise ValueError("TWAITZERO01: " + where)


def verify(read):
    """read accepts POSIX paths relative to the Survey root."""
    def data(path):
        return json.loads(read(path))

    rows = [json.loads(line) for line in read("compatibility/records.jsonl").splitlines()
            if CASE.encode() in line]
    rows = [row for row in rows if row["id"].startswith(CASE + "_") and "_350" in row["id"]]
    table = {row["id"]: row for row in rows}
    check(len(rows) == len(table) == 160, "registration count")
    for row in rows:
        if row["kind"] == "artifact":
            raw = read(row["path"])
            check(len(raw) == row["bytes"] and digest(raw) == row["sha256"], row["path"])
    history, = [json.loads(line) for line in read(NATIVE + "cases.jsonl").splitlines()
                if CASE.encode() in line and json.loads(line)["id"] == CASE]
    check(history["result"] == "implementation_fixed", "3.2.0 history")
    prior = read(NATIVE + "twait-zero-suspension-followup.zip")
    controls = read(HISTORY + "controlled-evidence.zip")
    check(digest(prior) == "d4eb094e3c07d8ed2bfce3753ae84d15c0ead3f8fe3f01fbd820d521b0c5247b", "native follow-up")
    check(digest(controls) == "1f2150f5c279db316a3f614560c78e68580ffed846ce70457dc6d83cf2073662", "controls")
    with ZipFile(io.BytesIO(prior)) as z:
        native = json.loads(z.read("observations.json"))["plan"]["cases"][0]["native"]
        check(native["native_sha256"] == EXE, "native identity")
        log = z.read(native["condition_key"] + "/native-outputlog.bin")
        check(digest(log) == native["raw"], "before-wait log")
        original = log.decode("utf-16").splitlines()
        with ZipFile(io.BytesIO(z.read("twait-fixture.zip"))) as game:
            for name, sha in native["original_files"].items():
                check(digest(game.read(name)) == sha == digest(read(HISTORY + "fixture/" + name)), name)
    check(digest(read(HISTORY + "raw/native-after-input-crop.png")) == CROP, "visual source")
    # The 42 + Enter control was read by eye. Its image is pinned above.
    refs = {"EMPTY": original, "42": ["Now Loading...", "BEFORE_TWAIT_ZERO"]}
    with ZipFile(io.BytesIO(controls)) as z:
        comparison = json.loads(z.read("comparison.json"))
        check(comparison["native_exe_sha256"] == EXE, "control identity")
        for flag in ("0", "1"):
            path = "native/flag-" + flag + "/"
            log = z.read(path + "emuera.log")
            check(log == read(HERE + "controls/flag-" + flag + "/native-outputlog.bin"), path)
            check(digest(log) == comparison["runs"][flag]["log_sha256"], "native log")
            check(z.read(path + "emuera.config") == read(HISTORY + "fixture/emuera.config"), "configuration")
            check(z.read(path + "ERB/TWAIT.ERB") == read(HERE + "controls/flag-" + flag + "/ERB/TWAIT.ERB"), "ERB")
            refs["ENTER" + flag] = log.decode("utf-16").splitlines()

    seen = set()
    for key, tape in (("EMPTY", ""), ("42", "42\n"), ("ENTER0", "\n"), ("ENTER1", "\n")):
        cid = CASE + "_" + key + "_350"
        check(table[cid]["related_case_id"] == CASE and table[cid]["requirement_ids"] == ["REQ0123"], cid)
        check(read(table[cid + "-input"]["path"]) == tape.encode(), "input")
        control = key.startswith("ENTER")
        suffix = "" if control else "_ZERO"
        expected = {k: k.upper() + "_TWAIT" + suffix in refs[key] for k in ("before", "after")}
        check(expected == {"before": True, "after": key == "ENTER0"}, "native markers")
        nr = data(HERE + "markers/" + key + "/native.json")
        check(nr["markers"] == expected and nr["engine_sha256"] == EXE, "saved observation")
        check(digest(read(nr["source"].split("!/")[0])) == nr["source_file_sha256"], "native source")
        check(table[cid + "-native-obs"]["value"] == expected and
              table[cid + "-native-run"]["engine_sha256"] == EXE, "registered reference")
        for env in ENVS:
            path = HERE + "receipts/" + ("control-" if control else "") + env + ".json"
            receipt = data(path)
            check(receipt["platform"].lower() + "-" + receipt["implementation"] == env, env)
            if control:
                check(receipt["control_sha256"] == digest(controls), "control archive")
            else:
                check(receipt["files"] == native["original_files"], "original identity")
            check(len(receipt["results"]) == 4, "receipt size")
            for version, pin in BUILDS.items():
                ident = cid + "-" + env + "-" + version.replace(".", "")
                p = data(table[ident + "-markers"]["path"])
                name, index = p["source"].split("#/results/")
                check(name == path and index in ("0", "1", "2", "3") and p["source"] not in seen, ident)
                seen.add(p["source"])
                r = receipt["results"][int(index)]
                check(p["source_file_sha256"] == digest(read(name)), name)
                check(r["tape"] == tape and r["version"] == version and
                      r["pyz_sha256"] == p["engine_sha256"] == table[ident + "-run"]["engine_sha256"] == pin, ident)
                check(digest(r["stdout"].encode()) == r["stdout_sha256"] == p["stdout_sha256"], "stdout")
                if control:
                    check(r["flag"] == key[-1] and r["warning_only"] and not r["diagnostic_error"]
                          and r["log_written"] and r["fixture"] == table[cid + "-erb"]["sha256"], ident)
                else:
                    check(r["stdout"].splitlines() == original and not r["stderr_bytes"]
                          and not r["log_written"], ident)
                got = {k: k.upper() + "_TWAIT" + suffix in r["stdout"] for k in expected}
                check(got == p["markers"] == table[ident + "-obs"]["value"] == expected, ident)
                check(r["after_marker"] == expected["after"] and r["host_stopped"] == p["observer_stopped"]
                      and r["host_stopped"] != r["after_marker"], "termination")
                check(p["after_input_ms"] == r["after_input_ms"] and
                      r["normal_exit_code"] == p["exit_code"] == (0 if expected["after"] else None), "exit code")
                if r["host_stopped"]:
                    check(r["after_input_ms"] >= (5000 if control else 3250), "short observation")
                pair = table[ident + "-native"]
                check(pair["observations"] == [cid + "-native-obs", ident + "-obs"]
                      and pair["rule"] == "exact" and pair["verdict"] == "matched", ident)
    check(len(seen) == 32, "missing runs")
    return dict(case_id=CASE, native_conditions=len(refs), implementations=BUILDS,
                comparisons=len(seen), matched_markers=len(seen), host_stopped=24,
                continued=8, verdict="matched_scoped", regression=False)


if __name__ == "__main__":
    result = verify(lambda name: (Path(__file__).resolve().parents[2] / name).read_bytes())
    print(json.dumps(result, sort_keys=True))
