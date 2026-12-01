"""Verify active-key saved observations and optionally replay the redirected boundary."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

GROUP = "evidence/active-key-current-04"
INDEX = GROUP + "/index.json"
REGISTER = "evidence/register-run-input-links-183"


def digest(raw):
    return sha256(raw).hexdigest()


def verify(archive, engines=None):
    doc = json.loads(archive.read(INDEX))
    register = json.loads(archive.read(REGISTER + "/index.json"))["cases"]
    replays = 0
    exact_cases = set()
    assert len(doc["cases"]) == 4
    for cid, row in doc["cases"].items():
        function = row["function"]
        kind = row["kind"]
        assert function in {"GETKEY", "GETKEYTRIGGERED"} and kind in {"BOUNDS", "RELEASED65"}
        assert cid == f"ACTIVE_NATIVE_PARTIAL_{function}_{kind}_20261115"
        assert row["historical_verdict"] == register[cid]["historical_verdict"] == "unverified"
        assert row["same_active_host_comparison"] == "not_established"
        refs = {}
        for ref in row["files"]:
            assert ref["label"] not in refs
            raw = archive.read(ref["path"])
            assert digest(raw) == ref["sha256"] and len(raw) == ref["bytes"], ref["path"]
            refs[ref["label"]] = raw
        for ref in register[cid]["inputs"]:
            assert digest(refs[ref["relative_name"]]) == ref["sha256"]
        native_sizes = []
        for i, sample in enumerate(row["native_sample_summary"], 1):
            assert sample["foreground_key65_samples"] > 0
            count = sample["foreground_key65_samples"]
            assert sample["foreground_key65_state_counts"] == {"0": count}
            assert sample["controller_sent_keyboard_input"] is False
            log = refs[f"Native log {i}"]
            expected = register[cid]["runs"][i - 1]["outputs"][0]["sha256"]
            assert digest(log) == expected
            lines = log.decode("utf-16").splitlines()
            assert f"ACTIVATION {function}_ACTIVE_RELEASED01 ACTIVE=1 POLLS=0" in lines
            for name, key in (("NEG1", -1), ("256", 256), ("RELEASED65", 65)):
                prefix = f"{function}_ACTIVE_{name} ACTIVE=1"
                assert f"BEFORE {prefix} A=0 B={key} C=-999 R=701" in lines
                assert f"AFTER {prefix} A=1 B={key} C=0 R=701" in lines
            assert f"DONE {function}_ACTIVE_RELEASED01" in lines
            native_sizes.append(count)
        assert len(native_sizes) == 2
        if kind == "RELEASED65":
            later = refs["Release-phase log from separate PyEmuera run"].decode("utf-16").splitlines()
            assert len(row["later_release_markers"]) == 2
            assert all(line in later for line in row["later_release_markers"])
        else:
            assert "later_release_markers" not in row
        for version, run in row["redirected_runs"].items():
            assert run["engine_sha256"] == doc["engine_sha256"][version]
            streams = {channel: refs[version + " " + channel] for channel in ("stdout", "stderr")}
            assert {channel: digest(raw) for channel, raw in streams.items()} == run["streams"]
            assert run["returncode"] == 1
            assert f"{function}_ACTIVE_RELEASED01.ERB:13: E_PLATFORM".encode() in streams["stderr"]
            assert b"AFTER " not in streams["stdout"] and b"DONE " not in streams["stdout"]
            if engines and version in engines and function not in exact_cases:
                pyz = engines[version]
                assert digest(pyz.read_bytes()) == run["engine_sha256"]
                with TemporaryDirectory(prefix="emuera-key-") as tmp:
                    root = Path(tmp)
                    (root / "ERB").mkdir()
                    (root / "CSV").mkdir()
                    for ref in register[cid]["inputs"]:
                        (root / ref["relative_name"]).write_bytes(refs[ref["relative_name"]])
                    result = subprocess.run([sys.executable, "-B", "-I", str(pyz), "."],
                                            cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                                            creationflags=subprocess.CREATE_NO_WINDOW, timeout=12)
                assert (result.returncode, result.stdout, result.stderr) == (1, streams["stdout"], streams["stderr"])
                replays += 1
        exact_cases.add(function)
    return {"case_count": len(doc["cases"]), "fixture_count": len(exact_cases), "cli_replays": replays}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    for name in ("public", "candidate"):
        parser.add_argument("--" + name, type=lambda x: Path(x).resolve(strict=True))
    args = parser.parse_args()
    engines = {k: v for k, v in (("3.0.0", args.public), ("3.1.0.dev1", args.candidate)) if v}
    if engines and sys.platform != "win32":
        parser.error("Redirected replay requires Windows")
    with ZipFile(args.archive) as archive:
        print(json.dumps(verify(archive, engines)))

