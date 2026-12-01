"""Compare the original public CONFIGQUERY fixture on Native and public 3.0.0."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


CASE = "CONFIGQUERY_PUBLIC_NORMAL_GATE_20261116"
INPUT = "evidence/role-and-key-archived-observations/config-query/public"
PINS = {
    "ERB/CONFIGGUARD.ERB": "76fa1b65ae4fb9736701ed08922496064d6caba334ae30b6bd1b5fb39ddb7a45",
    "emuera.config": "f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc",
    "native": "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964",
    "3.0.0": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
}
PREFIXES = ("BEGIN ", "BEFORE ", "HELPER ", "AFTER ", "EFFECT ", "DONE ")


def digest(raw):
    return sha256(raw).hexdigest()


def native_image(path):
    with ZipFile(path) as archive:
        if "Emuera1824+v24.zip" in archive.namelist():
            with ZipFile(BytesIO(archive.read("Emuera1824+v24.zip"))) as original:
                return original.read("Emuera1824+v24/Emuera1824+v24.exe")
        return archive.read("Emuera1824+v24/Emuera1824+v24.exe")


def main(options):
    survey = options.survey.resolve()
    output = options.out.resolve()
    lock_path = options.lock_dir.resolve()
    public_pyz = options.public_pyz.resolve()
    assert digest(public_pyz.read_bytes()) == PINS["3.0.0"]
    native_bytes = native_image(options.native_zip)
    assert digest(native_bytes) == PINS["native"]
    sources = {path: (survey / INPUT / path).read_bytes() for path in ("ERB/CONFIGGUARD.ERB", "emuera.config")}
    assert all(digest(raw) == PINS[path] for path, raw in sources.items())
    panel = json.loads((survey / f"evidence/case-condition-comparisons/cases/{CASE}.json").read_bytes())
    expected, = [entry["value"] for entry in panel["observations"]["observations"]
                 if entry["source_pointer"] == "/public_gate_markers"]
    sys.path.insert(0, str(survey / "harness"))
    from harness import check_lock, shared_lock, wait_for_native_absence
    from native import run

    report = {"case_id": CASE, "input_sha256": {path: PINS[path] for path in sources}, "runs": {}}
    with shared_lock(lock_path) as nonce:
        if wait_for_native_absence():
            raise RuntimeError("Another Native process is active")
        output.mkdir()
        for arm in ("native-01", "native-02", "public-3.0.0"):
            directory = output / arm
            (directory / "CSV").mkdir(parents=True)
            (directory / "ERB").mkdir()
            for path, raw in sources.items():
                (directory / path).write_bytes(raw)
            check_lock(lock_path, nonce)
            started = datetime.now(timezone.utc).isoformat()
            if arm.startswith("native"):
                image = directory / "Emuera1824+v24.exe"
                image.write_bytes(native_bytes)
                process = run(image, directory)
                assert process["desktop_closed"] and not process["input_sent"]
                assert process["outcome"] in ("natural_rc0", "forced_termination")
                assert not wait_for_native_absence()
                log = directory / "emuera.log"
                engine = "native"
            else:
                proc = subprocess.run([sys.executable, "-I", "-B", str(public_pyz), "."],
                                      cwd=directory, input=b"", capture_output=True, timeout=30)
                (directory / "stdout.bin").write_bytes(proc.stdout)
                (directory / "stderr.bin").write_bytes(proc.stderr)
                assert proc.returncode == 0, proc.stderr
                process = {"returncode": proc.returncode, "stdout_sha256": digest(proc.stdout),
                           "stderr_sha256": digest(proc.stderr), "input_bytes": 0}
                log = directory / ".pyemuera/logs/emuera.log"
                engine = "3.0.0"
            check_lock(lock_path, nonce)
            assert {path: digest((directory / path).read_bytes()) for path in sources} == report["input_sha256"]
            raw = log.read_bytes()
            lines = raw.decode("utf-16").splitlines()
            report["runs"][arm] = {
                "started_utc": started, "engine_sha256": PINS[engine], "process": process,
                "history": log.relative_to(output).as_posix(), "history_sha256": digest(raw),
                "markers": [line for line in lines if line.startswith(PREFIXES)],
                "additional_history": [line for line in lines if not line.startswith(PREFIXES)],
            }
    assert digest(public_pyz.read_bytes()) == PINS["3.0.0"]
    report["saved_public_markers_equal"] = report["runs"]["public-3.0.0"]["markers"] == expected
    report["native_observations_equal"] = report["runs"]["native-01"]["markers"] == report["runs"]["native-02"]["markers"]
    report["same_fixture_observations_equal"] = all(row["markers"] == expected for row in report["runs"].values())
    (output / "readback.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf-8", newline="\n")
    assert report["saved_public_markers_equal"] and report["native_observations_equal"]
    assert all(row["markers"][-1] == "DONE PUBLIC_NORMAL_GATE" for row in report["runs"].values())
    print(json.dumps({"cases": 1, "runs": 3, "markers_per_run": len(expected),
                      "same_fixture_observations_equal": report["same_fixture_observations_equal"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("survey", "native-zip", "public-pyz", "lock-dir", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    main(parser.parse_args())
