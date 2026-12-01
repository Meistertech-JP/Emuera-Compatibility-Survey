"""Replay CLASSIC243 on Native WinForms and PyEmuera's classic console."""

from argparse import ArgumentParser
from ctypes import WinDLL, WINFUNCTYPE, byref, create_unicode_buffer, wintypes as w
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
HOST_TOOLS = HERE.parent / "cliconsole228-host-replay-followup"
NATIVE_SHA = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
PYZ_SHA = "f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5"


def identity(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def windows_after_done(log, done_marker="DONE243"):
    user = WinDLL("user32", use_last_error=True)
    callback = WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    signatures = {
        "EnumDesktopWindows": ([w.HANDLE, callback, w.LPARAM], w.BOOL),
        "EnumChildWindows": ([w.HWND, callback, w.LPARAM], w.BOOL),
        "IsWindowVisible": ([w.HWND], w.BOOL),
        "GetClientRect": ([w.HWND, w.LPRECT], w.BOOL),
        "GetWindowThreadProcessId": ([w.HWND, w.LPDWORD], w.DWORD),
        "GetClassNameW": ([w.HWND, w.LPWSTR, w.INT], w.INT),
        "ClientToScreen": ([w.HWND, w.LPPOINT], w.BOOL),
    }
    for name, (argument_types, return_type) in signatures.items():
        method = getattr(user, name)
        method.argtypes, method.restype = argument_types, return_type

    def geometry(hwnd, pid):
        owner, rect, origin = w.DWORD(), w.RECT(), w.POINT()
        user.GetWindowThreadProcessId(hwnd, byref(owner))
        if (owner.value != pid or not user.IsWindowVisible(hwnd)
                or not user.GetClientRect(hwnd, byref(rect))
                or not user.ClientToScreen(hwnd, byref(origin))):
            return None
        class_name = create_unicode_buffer(256)
        user.GetClassNameW(hwnd, class_name, len(class_name))
        return {"class": class_name.value, "size": [rect.right - rect.left, rect.bottom - rect.top],
                "origin": [origin.x, origin.y]}

    def observe(desktop, _name, pid, _handle):
        forms = []

        @callback
        def collect_form(hwnd, _):
            form = geometry(hwnd, pid)
            if form is None:
                return True
            children = []

            @callback
            def collect_child(child, _):
                value = geometry(child, pid)
                if value is not None:
                    value["origin_in_form"] = [a - b for a, b in zip(value.pop("origin"), form["origin"])]
                    children.append(value)
                return True

            user.EnumChildWindows(hwnd, collect_child, 0)
            forms.append({"class": form["class"], "size": form["size"], "children": children})
            return True

        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            if log.is_file() and done_marker in log.read_bytes().decode("utf-16", errors="ignore"):
                user.EnumDesktopWindows(desktop, collect_form, 0)
                if any(form["children"] for form in forms):
                    return {"done": True, "forms": forms, "input_sent": False}
                forms.clear()
            time.sleep(0.02)
        return {"done": False, "forms": forms, "input_sent": False}

    return observe


def markers(raw):
    return [line for line in raw.decode("utf-16").splitlines() if "243" in line]


def dimensions(lines):
    values = {line.split(" V=")[0]: int(line.split(" V=")[1]) for line in lines
              if line.startswith(("WIDTH243 V=", "HEIGHT243 V="))}
    return [values["WIDTH243"], values["HEIGHT243"]]


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("pyz", "lock_dir", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    pyz = args.pyz.resolve(strict=True)
    lock_dir = args.lock_dir.resolve(strict=True)
    require(identity(pyz.read_bytes()) == PYZ_SHA, "Expected the f034 candidate")
    sys.path.insert(0, str(ROOT / "harness"))
    import harness
    import native

    launch = runpy.run_path(str(HOST_TOOLS / "isolated_launcher.py"))["run"]
    index = json.loads((HERE / "index.json").read_bytes())["cases"]
    rows = {name: row for name, row in index.items() if name.startswith("CLASSIC243_")}
    require(len(rows) == 9, "Expected nine CLASSIC243 scenarios")
    inputs = {}
    for ref in rows["CLASSIC243_CLIENTWIDTH_state"]["inputs"]:
        raw = (HERE / ref["file"]).read_bytes()
        require(identity(raw) == ref["sha256"], "Archived input hash mismatch")
        inputs[ref["file"].split("/", 2)[2]] = raw

    def prepare(game):
        (game / "CSV").mkdir(parents=True)
        for name, raw in inputs.items():
            path = game / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(raw)

    vendor = ROOT / "vendor/emuera/Emuera1824-v24-with-notices.zip"
    with ZipFile(vendor) as outer, ZipFile(BytesIO(outer.read("Emuera1824+v24.zip"))) as inner:
        native_data = inner.read("Emuera1824+v24/Emuera1824+v24.exe")
    require(identity(native_data) == NATIVE_SHA, "Native executable hash mismatch")
    conhost = Path(os.environ["SystemRoot"]) / "System32/conhost.exe"
    with TemporaryDirectory(dir=args.output.resolve().parent) as scratch:
        root = Path(scratch)
        native_game = root / "native"
        prepare(native_game)
        exe = native_game / "Emuera1824+v24.exe"
        exe.write_bytes(native_data)
        native_log = native_game / "emuera.log"
        console = root / "console"
        cli_game = console / "public-01"
        prepare(cli_game)
        worker = console / "worker.py"
        shutil.copyfile(HOST_TOOLS / "conhost_worker.py", worker)
        with harness.shared_lock(lock_dir) as lock:
            require(not harness.wait_for_native_absence(), "Another Native engine is active")
            harness.check_lock(lock_dir, lock)
            native_run = native.run(exe, native_game, timeout=1, observe=windows_after_done(native_log))
            harness.check_lock(lock_dir, lock)
            require(not harness.wait_for_native_absence(), "Native process is still active")
            console_run = launch(conhost, console, [sys.executable, "-I", "-B", str(worker), str(pyz),
                                                   PYZ_SHA, str(lock_dir)])
            harness.check_lock(lock_dir, lock)
        del native_run["pid"], console_run["pid"]
        console_worker = json.loads((console / "WORKER_RECEIPT.json").read_bytes())
        console_log = (cli_game / ".pyemuera/logs/emuera.log").read_bytes()
        native_log = native_log.read_bytes()
        for game in (native_game, cli_game):
            require(all((game / name).read_bytes() == raw for name, raw in inputs.items()), "Inputs changed")
    native_lines, cli_lines = markers(native_log), markers(console_log)
    native_size, cli_size = dimensions(native_lines), dimensions(cli_lines)
    forms = native_run["observation"]["forms"]
    picture_box = [child for form in forms for child in form["children"]
                   if child["size"] == native_size and child["origin_in_form"][0] == 0
                   and child["origin_in_form"][1] > 0]
    console_sizes = sorted({(sample["client_rect"][2] - sample["client_rect"][0],
                             sample["client_rect"][3] - sample["client_rect"][1])
                            for sample in (console_worker["before"], *console_worker["samples"], console_worker["after"])
                            if sample["visible"] and sample["client_rect"]})
    for row in rows.values():
        if row["historical_verdict"] == "matched_scoped":
            require(all(line in native_lines and line in cli_lines for line in row["native_marker_lines"]),
                    "Inactive-host marker changed")
    require(native_run["observation"]["done"] and len(picture_box) == 1, "Native drawing area was not uniquely observed")
    require("DONE243" in cli_lines and console_sizes == [tuple(cli_size)], "Console client size did not match")
    require(all(run["desktop_closed"] and not run["input_sent"] for run in (native_run, console_run))
            and console_worker["child_returncode"] == 0, "Unexpected process outcome")
    receipt = {
        "python": sys.version, "native_sha256": NATIVE_SHA, "pyz_sha256": PYZ_SHA,
        "conhost_sha256": identity(conhost.read_bytes()),
        "inputs": {name: identity(raw) for name, raw in inputs.items()},
        "native": {"run": native_run, "erb_size": native_size, "matching_child": picture_box[0],
                   "log_sha256": identity(native_log)},
        "cli": {"run": console_run, "erb_size": cli_size, "win32_client_sizes": console_sizes,
                "process_exit": console_worker["child_returncode"], "log_sha256": identity(console_log)},
    }
    with ZipFile(args.output, "x", ZIP_DEFLATED) as archive:
        archive.writestr("result.json", json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
        archive.writestr("native-emuera.log", native_log)
        archive.writestr("cli-emuera.log", console_log)
    print(f"Native drawing area {native_size}, classic console {cli_size}")


if __name__ == "__main__":
    main()
