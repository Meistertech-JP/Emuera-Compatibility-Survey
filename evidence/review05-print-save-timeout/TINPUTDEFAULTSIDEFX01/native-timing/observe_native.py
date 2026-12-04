"""Reproduce one isolated, no-input TINPUTDEFAULTSIDEFX01 observation."""

import argparse
import ctypes as ct
from ctypes import wintypes
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
from zipfile import ZipFile


SURVEY = Path(__file__).resolve().parents[4]
CASE = "TINPUTDEFAULTSIDEFX01"
HISTORICAL = SURVEY / "evidence/csv-decl-tinput-historical" / CASE
FOLLOWUP = SURVEY / "evidence/review05-print-save-timeout" / CASE
BLOB = "598524a92f6f7d83d7696a627b06e042433650c8"
ARCHIVE_SHA = "b0c2bd639868728e8b0b591c3da3d323a4537209300fb74d3829def4837cea85"
CONDITION = "42dfe37630633a395d4c4bb8dbc2d05688cec8e92224a97fa706b2c830688c69"
AFTER = "AFTER_TINPUT_DEFAULT_SIDEFX"

sys.dont_write_bytecode = True
sys.path.insert(0, str(SURVEY / "harness"))
import harness
import native


def digest(data):
    return sha256(data).hexdigest()


def require(valid, message):
    if not valid:
        raise RuntimeError(message)


def evidence(path):
    return {"path": path.relative_to(SURVEY).as_posix(), "sha256": digest(path.read_bytes())}


def read_pinned(record):
    raw = (SURVEY / record["path"]).read_bytes()
    require(digest(raw) == record["sha256"], f"Unverified source: {record['path']}")
    return raw


def native_image():
    archive = subprocess.check_output(["git", "-C", str(SURVEY), "cat-file", "blob", BLOB])
    require(digest(archive) == ARCHIVE_SHA, "Native archive identity mismatch")
    with ZipFile(BytesIO(archive)) as outer:
        inner_raw = outer.read("Emuera1824+v24.zip")
    with ZipFile(BytesIO(inner_raw)) as inner:
        image = inner.read("Emuera1824+v24/Emuera1824+v24.exe")
    require(digest(image) == harness.NATIVE_SHA, "Native executable identity mismatch")
    return image


def fields(trace):
    primary = [line for line in trace if line.startswith("RESULT=") and line.endswith(AFTER)]
    if len(primary) != 1:
        raise ValueError("Missing or duplicate final state")
    result, stored, marker = primary[0].split("; ")
    return {"RESULT": result.removeprefix("RESULT="), "RESULT:1": stored.removeprefix("DEFAULT_EVALS="),
            "timeout_sentinel": trace.count("TIMEOUT_SENTINEL") == 1, "after_marker": marker}


def confirm_no_native():
    try:
        require(not harness.wait_for_native_absence(), "Another Native process is present")
        return "harness process inventory"
    except subprocess.CalledProcessError:
        # WMI can be unavailable to the child process. Check the ordinary
        # process snapshot while retaining the same shared lock.
        pass

    class ProcessEntry(ct.Structure):
        _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD),
                    ("heap", ct.c_size_t), ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                    ("parent", wintypes.DWORD), ("priority", wintypes.LONG), ("flags", wintypes.DWORD),
                    ("name", wintypes.WCHAR * 260)]

    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    for function in (kernel.Process32FirstW, kernel.Process32NextW):
        function.argtypes = [wintypes.HANDLE, ct.POINTER(ProcessEntry)]
        function.restype = wintypes.BOOL
    snapshot = kernel.CreateToolhelp32Snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if snapshot in (None, ct.c_void_p(-1).value):
        raise ct.WinError(ct.get_last_error())
    try:
        item = ProcessEntry()
        item.size = ct.sizeof(item)
        if not kernel.Process32FirstW(snapshot, ct.byref(item)):
            raise ct.WinError(ct.get_last_error())
        while True:
            require(item.name.casefold() != "emuera1824+v24.exe", "Another Native process is present")
            if not kernel.Process32NextW(snapshot, ct.byref(item)):
                if ct.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    raise ct.WinError(ct.get_last_error())
                return "Win32 process snapshot under the existing lock (WMI unavailable)"
    finally:
        kernel.CloseHandle(snapshot)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="New output directory outside the Survey checkout")
    action.add_argument("--verify-only", action="store_true", help="Check archived inputs without launching Native")
    args = parser.parse_args()

    historical_receipt_path = FOLLOWUP / "native.json"
    historical = json.loads(historical_receipt_path.read_bytes())
    require(historical["condition_key"] == CONDITION and historical["candidate_stdin_hex"] == "",
            "Wrong historical condition")
    inputs = {dest: read_pinned(record) for dest, record in historical["emulator_input"].items()}
    erb = inputs[f"ERB/{CASE}.ERB"]
    require(erb.decode("ascii").splitlines() == [
        "@SYSTEM_TITLE", "RESULT:1=41", 'TINPUT 10000,RESULT:1++,0,"TIMEOUT_SENTINEL"',
        f"PRINTFORM RESULT={{RESULT}}; DEFAULT_EVALS={{RESULT:1}}; {AFTER}",
        "PRINTL", "OUTPUTLOG", "INPUT", "QUIT"], "Unexpected fixture path")
    historical_log = read_pinned(historical["source"])
    require(historical_log == (HISTORICAL / "native-run02/emuera.log").read_bytes() and
            inputs["emuera.config"] == (HISTORICAL / "native-run02/emuera.config").read_bytes(),
            "Archived Native observations differ")
    require(historical_log.decode("utf-16").splitlines() == historical["values"]["trace"],
            "Historical raw log does not support its receipt")
    image = native_image()
    if args.verify_only:
        print(json.dumps({"condition_key": CONDITION, "input_files": historical["emulator_input"],
                          "native_sha256": digest(image), "historical_log_sha256": digest(historical_log)},
                         indent=2))
        return
    if sys.platform != "win32":
        parser.error("Native reproduction requires Windows")
    out = args.out.resolve()
    require(out != SURVEY and SURVEY not in out.parents, "Keep new captures outside the Survey checkout")
    out.mkdir()
    game = out / "owned-game"
    launch_guard = out / "launch-attempt.json"
    game.mkdir()
    captured = None
    desktop = None
    started = 0
    timing = {}

    def observe(_desktop, _name, _pid, _process):
        created = time.perf_counter_ns()
        last_without = created
        deadline = created + 22_000_000_000
        nonlocal captured
        while time.perf_counter_ns() < deadline:
            try:
                data = harness.bounded_read(game / "emuera.log")
                content = data.decode("utf-16")
            except (FileNotFoundError, PermissionError, UnicodeError):
                content = ""
            now = time.perf_counter_ns()
            if content.endswith("\n") and any(line.endswith(AFTER) for line in content.splitlines()):
                captured = data
                timing.update(
                    harness_entry_to_post_timeout_log_ms=(now - started) / 1_000_000,
                    process_created_callback_to_post_timeout_log_ms=(now - created) / 1_000_000,
                    process_created_callback_to_last_incomplete_log_ms=(last_without - created) / 1_000_000,
                    observation_bracket_width_ms=(now - last_without) / 1_000_000,
                )
                with (out / "native-outputlog.bin").open("xb") as f:
                    f.write(captured)
                return {"input_sent": False, "checkpoint": "post-timeout OUTPUTLOG before the final INPUT"}
            last_without = now
            time.sleep(0.02)
        return {"input_sent": False, "checkpoint": "post-timeout OUTPUTLOG not observed in 22 seconds"}

    try:
        (game / "ERB").mkdir()
        (game / "csv").mkdir()
        for name, data in inputs.items():
            (game / name).write_bytes(data)
        executable = game / "Emuera1824+v24.exe"
        executable.write_bytes(image)
        with harness.shared_lock(SURVEY) as nonce:
            process_exclusion = confirm_no_native()
            harness.check_lock(SURVEY, nonce)
            utc = datetime.now(timezone.utc).isoformat()
            with launch_guard.open("x", encoding="utf-8") as f:
                json.dump({"case": CASE, "condition_key": CONDITION, "started_utc": utc,
                           "native_executable_sha256": digest(image)}, f, indent=2)
                f.write("\n")
            started = time.perf_counter_ns()
            desktop = native.run(executable, game, timeout=0.25, observe=observe)
            harness.check_lock(SURVEY, nonce)
        desktop.pop("pid", None)
    finally:
        require(game.resolve().parent == out, "Unexpected staged game path")
        shutil.rmtree(game)

    require(desktop["desktop_created"] and desktop["process_created"] and desktop["desktop_closed"] and
            not desktop["input_sent"], "Unexpected desktop outcome")
    require(captured is not None, f"Missing checkpoint: {desktop}")
    trace = captured.decode("utf-16").splitlines()
    observations = fields(trace)
    compare = {}
    for host in ("windows", "linux"):
        candidate_path = FOLLOWUP / f"{host}.json"
        candidate = json.loads(candidate_path.read_bytes())
        stamp, values = candidate["receipt"], candidate["values"]
        require(stamp["native_log_sha256"] == digest(historical_log), f"Wrong Native anchor for {host}")
        compare[host] = {
            "source": evidence(candidate_path), "measurement": "archived active PyEmuera host timer",
            "engine_sha256": stamp["engine_sha256"], "elapsed_until_timeout_event_ms": stamp["elapsed_until_timeout_event_ms"],
            "candidate_log_sha256": stamp["candidate_log_sha256"],
            "full_log_digest_equals_new_native": stamp["candidate_log_sha256"] == digest(captured),
            "trace_equals_new_native": values["trace"] == trace,
            "variables_equal_new_native": values["variables"] == {key: observations[key] for key in ("RESULT", "RESULT:1")},
        }
    receipt = {
        "case": CASE, "condition_key": CONDITION, "started_utc": utc,
        "survey_commit": subprocess.check_output(["git", "-C", str(SURVEY), "rev-parse", "HEAD"],
                                                 text=True).strip(),
        "harness_sha256": {name: digest((SURVEY / "harness" / name).read_bytes()) for name in ("native.py", "harness.py")},
        "environment": {"os_version": platform.win32_ver()[1], "python": sys.version},
        "condition": {"native_arguments": [], "empty_csv_directory": True, "stdin_hex": "",
                      "timer_ms_from_erb": 10000, "key_input_sent": False, "desktop_switched": False,
                      "ended_at": "owned-process cleanup after OUTPUTLOG, at the following INPUT"},
        "native_engine": {"executable_sha256": digest(image), "git_blob": BLOB, "git_blob_sha256": ARCHIVE_SHA},
        "input_files": historical["emulator_input"], "historical_receipt": evidence(historical_receipt_path),
        "historical_native_logs": [evidence(HISTORICAL / f"native-run0{i}/emuera.log") for i in (1, 2)],
        "historical_timing_available": False,
        "process_exclusion": process_exclusion,
        "measurement_origin": "observer callback after CreateProcessW; after-marker sampled by polling every 20 ms",
        "timing": timing, "desktop": desktop,
        "observation": {**observations, "full_trace": trace,
                        "raw_log": {"path": "native-outputlog.bin", "sha256": digest(captured), "size": len(captured)},
                        "byte_equal_to_both_historical_native_logs": captured == historical_log},
        "pyemuera_comparison": compare,
        "timing_comparability": "Native launch-to-output differs in endpoints from candidate host timeout-event time.",
    }
    with (out / "observation.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps({"timing": timing, "values": observations,
                      "byte_equal_to_history": captured == historical_log, "candidate": compare, "desktop": desktop},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
