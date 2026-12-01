"""Check the INPUTMOUSEKEY no-deadline Native evidence and replay redirected CLI."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

GROUP = "evidence/input239-current-02"
INDEX = GROUP + "/index.json"
NATIVE = "evidence/uiquery239-native-release-followup"
ARCHIVED = "evidence/input239-redirected-followup"
NAMES = {"UIQUERY239_no-timeout-zero", "UIQUERY239_no-timeout-negative"}
PINS = {
    "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "candidate": "3db83247711c749795022a324c2d2237a882604450758be67b4cffd7f7c1b10b",
}
F034 = "f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5"


def digest(raw):
    return sha256(raw).hexdigest()


def checked(archive, ref):
    raw = archive.read(ref["path"])
    assert digest(raw) == ref["sha256"], ref["path"]
    return raw


def input_refs(case, earlier):
    names = {"ERB/SEARCHBOUND01.ERB", "emuera.config"}
    assert set(earlier["original_inputs"]) == names
    return {name: {"path": f"evidence/historical-partial-observations/{case}/{name}",
                   "sha256": earlier["original_inputs"][name]} for name in sorted(names)}


def observe_native(archive, row, scenario):
    assert row["native_replay"]["original_input_sha256"] == scenario["original_inputs"]
    observations = []
    for run in row["native_replay"]["runs"]:
        observed = run["observation"]
        refs = [{"path": NATIVE + "/" + run[key], "sha256": observed[pin]}
                for key, pin in (("checkpoint_path", "before_sha256"), ("log_path", "after_sha256"))]
        prefix, completed = [checked(archive, ref).decode("utf-16").splitlines() for ref in refs]
        assert len(prefix) == 2 and prefix[1].startswith("BEGIN239 ")
        assert completed[:2] == prefix and completed.count("DONE239") == 1
        start, end = completed.index("OBS239"), completed.index("ENDOBS239")
        values = dict(line.split("=", 1) for line in completed[start + 1:end])
        assert values == observed["after_values"]
        assert values == {"A": "1", "R0": "1", "R1": "1048576", "R2": "32", "R3": "-421",
                          "R4": "-1", "R5": "706", "RS": "sentinel239"}
        assert observed["bounded_no_input_ms"] > 0 and observed["input_sent"]
        assert run["outcome"] == "forced_termination" and run["exit_code"] is None
        observations.append({"run_id": run["run_id"], "started_utc": run["started_utc"],
                             "wait_ms": observed["bounded_no_input_ms"], "files": refs,
                             "values": values, "native_natural_exit_observed": False})
    assert len(observations) == 2 and observations[0]["files"] != observations[1]["files"]
    assert [ref["sha256"] for ref in observations[0]["files"]] == [
        ref["sha256"] for ref in observations[1]["files"]]
    return observations


def launch(archive, refs, engine):
    with TemporaryDirectory(prefix="emuera-input239-") as temp:
        root = Path(temp)
        (root / "CSV").mkdir()
        for name, ref in refs.items():
            dest = root / name
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(checked(archive, ref))
        started = datetime.now(timezone.utc).isoformat()
        run = subprocess.run([sys.executable, "-I", "-B", str(engine), "."], cwd=root,
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=40)
    streams = {"stdout": run.stdout, "stderr": run.stderr}
    assert run.returncode == 1
    assert b"OBS239" not in run.stdout and b"DONE239" not in run.stdout
    return started, run.returncode, streams


def check_cli(archive, case, version, streams, earlier):
    if version == "public":
        archive_version = "3.0.0"
        assert b"SEARCHBOUND01.ERB:12: E_LOAD:" in streams["stderr"]
    else:
        archive_version = "3.1.0.dev1"
        assert b"SEARCHBOUND01.ERB:12: E_UNSUPPORTED:" in streams["stderr"]
        assert b"BEGIN239 " + case.removeprefix("UIQUERY239_").encode() in streams["stdout"]
    pins = earlier["new_cli_runs"][archive_version]["streams"]
    comparison = {channel: raw == checked(archive, pins[channel]["reference"])
                  for channel, raw in streams.items()}
    assert all(comparison.values()), (case, version, comparison)
    return comparison


def verify_f034(archive, cases, native_pin):
    followup = json.loads(archive.read(GROUP + "/f034/index.json"))
    assert followup["engine_sha256"] == {"3.0.0": PINS["public"], "f034": F034, "native": native_pin}
    assert set(followup["cases"]) == set(cases)
    for case, row in followup["cases"].items():
        prior = cases[case]
        assert row["historical_verdict"] == prior["historical_verdict"]
        assert row["inputs"] == prior["inputs"] and row["saved_native_click_runs"] == prior["native"]
        argument = 0 if case.endswith("-zero") else -1
        assert row["argument"] == argument
        source = checked(archive, row["inputs"]["ERB/SEARCHBOUND01.ERB"]).decode("utf-8-sig").splitlines()
        assert source[11] == f"INPUTMOUSEKEY ZZ239({argument})"
        assert set(row["new_cli_runs"]) == {"3.0.0", "f034"}
        for version, run in row["new_cli_runs"].items():
            assert run["arguments"] == ["--debug", "."] and run["stdin_hex"] == "" and run["exit_code"] == 1
            assert set(run["streams"]) == {"stdout", "stderr"}
            stdout, stderr = [checked(archive, run["streams"][channel]) for channel in ("stdout", "stderr")]
            assert b"OBS239" not in stdout and b"DONE239" not in stdout
            assert run["diagnostic"] in stderr.decode("cp932").splitlines()
            code = "E_LOAD" if version == "3.0.0" else "E_UNSUPPORTED"
            assert run["diagnostic"].startswith(f"ERB/SEARCHBOUND01.ERB:12: {code}:")
            if version == "3.0.0":
                assert run["streams"] == prior["cli"]["public"]["streams"]
            else:
                assert b"BEGIN239 " + case.removeprefix("UIQUERY239_").encode() in stdout
    return len(followup["cases"])


def verify(archive, engines=None):
    published = json.loads(archive.read(INDEX))
    previous = json.loads(archive.read(ARCHIVED + "/readback.json"))["cases"]
    native = json.loads(archive.read(NATIVE + "/index.json"))
    assert published["engine_sha256"] == {**PINS, "native": native["native_sha256"]}
    assert set(published["cases"]) == NAMES
    replays = 0
    for case, row in published["cases"].items():
        assert row["historical_verdict"] == previous[case]["historical_verdict"] == "unverified"
        assert row["inputs"] == input_refs(case, previous[case])
        assert row["native"] == observe_native(archive, native["cases"][case], previous[case])
        assert set(row["cli"]) == set(PINS)
        for version, run in row["cli"].items():
            streams = {channel: checked(archive, ref) for channel, ref in run["streams"].items()}
            assert set(streams) == {"stdout", "stderr"}
            assert run["returncode"] == 1
            check_cli(archive, case, version, streams, previous[case])
            if engines and version in engines:
                assert digest(engines[version].read_bytes()) == PINS[version]
                _, status, fresh = launch(archive, row["inputs"], engines[version])
                assert status == run["returncode"] and fresh == streams
                replays += 1
    result = {"cases": len(published["cases"]), "archived_native_runs": 4,
              "stored_cli_runs": 4, "replayed_cli_runs": replays}
    if GROUP + "/f034/index.json" in archive.namelist():
        result["f034_followup_cases"] = verify_f034(archive, published["cases"], native["native_sha256"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    for version in PINS:
        parser.add_argument("--" + version, type=lambda p: Path(p).resolve(strict=True))
    args = parser.parse_args()
    engines = {version: getattr(args, version) for version in PINS if getattr(args, version)}
    if engines and sys.platform != "win32":
        parser.error("Exact stream replay requires the recorded Windows environment")
    with ZipFile(args.archive) as archive:
        print(json.dumps(verify(archive, engines)))

