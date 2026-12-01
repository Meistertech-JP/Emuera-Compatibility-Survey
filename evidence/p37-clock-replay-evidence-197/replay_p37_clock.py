"""Replay P37 with a single OUTPUTLOG inserted before QUIT to capture exact values."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parents[1]
sys.path.insert(0, str(SURVEY / "harness"))
import harness
import native

FIXTURE_PREFIX = HERE / "inputs"
FIXTURE_SHA = "0dc1f93e0989317448ac0e7353b86ef2e5fda46f11499f646bdaef2e46b6ff98"
CONFIG_SHA = "f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc"
NATIVE_SHA = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
BASELINE_SHA = "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"
DEVELOPMENT_SHA = "806a53a8ef6fccc469e13b481e044e48c2ad1e79a003ced07a7fd42d92aa469b"

NUMERIC = re.compile(r"([0-9]{17})((?:,[0-9]+){6})")
STRING = re.compile(r"([0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}),(.*)")
OUTPUTLOG_NOTICE = b"[PyEmuera warning] OUTPUTLOG writes the bounded text history under .pyemuera/logs; review it before sharing."


def digest(raw):
    return sha256(raw).hexdigest()


def checked(path, expected):
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"wrong SHA-256 for {path.name}")
    return raw


def time_sample(text, before, after):
    numeric, = [m for line in text.splitlines() if (m := NUMERIC.fullmatch(line))]
    string, = [m for line in text.splitlines() if (m := STRING.fullmatch(line))]
    value = datetime.strptime(numeric[1], "%Y%m%d%H%M%S%f")
    rendered = datetime.strptime(string[1], "%Y/%m/%d %H:%M:%S")
    assert numeric[2] == ",0,0,0,0,0,0"
    assert string[2] == ""
    assert before.replace(microsecond=before.microsecond//1000*1000) <= value <= after
    assert before.replace(microsecond=0) <= rendered <= after
    return {"RESULT_0": numeric[1], "RESULT_1_to_6": [0]*6,
            "RESULTS_0": string[1], "RESULTS_1": "",
            "before_local": before.isoformat(), "after_local": after.isoformat(),
            "each_value_in_own_launch_window": True}


def save(path, document):
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("native", "baseline", "current", "lock-dir", "out"):
        cli.add_argument("--"+name, required=True, type=Path)
    options = cli.parse_args()
    out = options.out.resolve()
    native_exe = checked(options.native, NATIVE_SHA)
    fixture = checked(FIXTURE_PREFIX / "P37.original.ERB", FIXTURE_SHA)
    config = checked(FIXTURE_PREFIX / "emuera.config", CONFIG_SHA)
    assert fixture.endswith(b"\r\nQUIT\r\n")
    instrumented = fixture[:-len(b"QUIT\r\n")] + b"OUTPUTLOG\r\nQUIT\r\n"
    runs = {}
    with harness.shared_lock(options.lock_dir.resolve()) as nonce:
        if harness.wait_for_native_absence():
            raise RuntimeError("existing Native process")
        out.mkdir()
        for mode, executable, engine_sha in (("Native", options.native, NATIVE_SHA),
                                               ("PyEmuera-3.0.0", options.baseline, BASELINE_SHA),
                                               ("PyEmuera-3.1.0", options.current, DEVELOPMENT_SHA)):
            work = out / mode
            (work / "ERB").mkdir(parents=True)
            (work / "CSV").mkdir()
            (work / "ERB/P37.ERB").write_bytes(instrumented)
            (work / "emuera.config").write_bytes(config)
            image = work / ("Emuera1824+v24.exe" if mode=="Native" else "PyEmuera.pyz")
            image.write_bytes(native_exe if mode == "Native" else checked(executable, engine_sha))
            harness.check_lock(options.lock_dir.resolve(), nonce)
            before = datetime.now()
            if mode == "Native":
                receipt = native.run(image, work, timeout=5)
                after = datetime.now()
                save(work/"process.json", receipt)
                assert receipt["outcome"] in ("natural_rc0", "forced_termination")
                assert not receipt["input_sent"]
                log = work / "emuera.log"
            else:
                result = subprocess.run([sys.executable, "-B", "-I", str(image), ".", "--layout", "raw"],
                                        cwd=work, stdin=subprocess.DEVNULL, capture_output=True, timeout=15)
                after = datetime.now()
                (work/"stdout.bin").write_bytes(result.stdout)
                (work/"stderr.bin").write_bytes(result.stderr)
                receipt = {"returncode": result.returncode, "stdin": "closed",
                           "stdout_sha256": digest(result.stdout), "stderr_sha256": digest(result.stderr)}
                assert result.returncode == 0 and result.stderr.splitlines() in ([], [OUTPUTLOG_NOTICE])
                log = work / ".pyemuera/logs/emuera.log"
            harness.check_lock(options.lock_dir.resolve(), nonce)
            assert not harness.wait_for_native_absence()
            assert checked(work/"ERB/P37.ERB", digest(instrumented)) == instrumented
            assert checked(work/"emuera.config", CONFIG_SHA) == config
            checked(image, engine_sha)
            raw = log.read_bytes()
            observed = time_sample(raw.decode("utf-16"), before, after)
            runs[mode] = {"engine_sha256": engine_sha, "process": receipt, "observation": observed,
                          "log": log.relative_to(out).as_posix(), "log_sha256": digest(raw)}
            save(work/"result.json", runs[mode])
    save(out/"result.json", {"case_id": "P37_LIVE_CLOCK_FORMAT_20261112", "kind": "new_replay",
                             "original_erb_sha256": FIXTURE_SHA, "instrumented_erb_sha256": digest(instrumented),
                             "config_sha256": CONFIG_SHA, "runs": runs})
    print("Native, 3.0.0 and 3.1.0 returned the expected field shapes and values within their own process windows")


if __name__ == "__main__":
    main()
