"""Capture the original Native PRINTVKW and PRINTVDW cases around one Enter."""

import argparse
import ctypes as ct
from ctypes import wintypes as w
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile


def digest(data):
    return sha256(data).hexdigest()


def observe(root, game, output):
    def inspect(desktop, desktop_name, pid, process):
        user = ct.WinDLL("user32", use_last_error=True)
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        visit = ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        user.EnumDesktopWindows.argtypes = [w.HANDLE, visit, w.LPARAM]
        user.EnumChildWindows.argtypes = [w.HWND, visit, w.LPARAM]
        user.GetWindowThreadProcessId.argtypes = [w.HWND, ct.POINTER(w.DWORD)]
        user.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ct.c_int]
        user.IsWindowVisible.argtypes = [w.HWND]
        user.IsWindowEnabled.argtypes = [w.HWND]
        user.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM,
                                            w.UINT, w.UINT, ct.POINTER(ct.c_size_t)]
        user.SendMessageTimeoutW.restype = w.LPARAM
        user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
        kernel.WaitForSingleObject.restype = w.DWORD

        def owned(window):
            owner = w.DWORD()
            user.GetWindowThreadProcessId(window, ct.byref(owner))
            return owner.value == pid

        def active():
            return kernel.WaitForSingleObject(process, 0) == 0x102

        def capture(window, phase):
            assert active() and owned(window)
            path = output / (phase + ".bmp")
            subprocess.run([sys.executable, "-B", str(root / "harness/capture_crop.py"),
                            desktop_name, str(window), str(pid), str(path)],
                           check=True, capture_output=True, timeout=8)
            return {"file": path.name, "sha256": digest(path.read_bytes())}

        candidates = []

        @visit
        def parent(window, _):
            if owned(window) and user.IsWindowVisible(window):
                @visit
                def child(editor, _):
                    name = ct.create_unicode_buffer(256)
                    user.GetClassNameW(editor, name, len(name))
                    if (owned(editor) and user.IsWindowVisible(editor) and user.IsWindowEnabled(editor)
                            and "RICHEDIT" in name.value.upper()):
                        candidates.append((window, editor))
                    return True
                user.EnumChildWindows(window, child, 0)
            return True

        deadline = time.monotonic() + 6
        while not candidates and active() and time.monotonic() < deadline:
            user.EnumDesktopWindows(desktop, parent, 0)
            if not candidates:
                time.sleep(0.05)
        (window, editor), = candidates
        time.sleep(0.3)
        before = capture(window, "before-enter")
        assert active() and owned(editor)
        empty = ct.create_unicode_buffer("")
        response = ct.c_size_t()
        assert user.SendMessageTimeoutW(editor, 0x000C, 0, ct.addressof(empty), 2, 3000, ct.byref(response))
        assert response.value
        assert user.PostMessageW(editor, 0x0100, 13, 0x001C0001)
        assert user.PostMessageW(editor, 0x0101, 13, 0xC01C0001)
        time.sleep(0.5)
        after = capture(window, "after-enter")
        log = game / "emuera.log"
        raw_log = log.read_bytes()
        assert b"\xff\xfe" == raw_log[:2]
        (output / log.name).write_bytes(raw_log)
        return {"input_sent": True, "delivery": "Empty text and Enter to owned RichEdit",
                "before": before, "after": after, "log": {"file": log.name, "sha256": digest(raw_log)}}
    return inspect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path)
    parser.add_argument("lock_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.survey.resolve(strict=True)
    output = args.output.resolve()
    sys.path.insert(0, str(root / "harness"))
    import harness
    import native

    vendor = root / "vendor/emuera/Emuera1824-v24-with-notices.zip"
    with ZipFile(vendor) as outer, ZipFile(BytesIO(outer.read("Emuera1824+v24.zip"))) as inner:
        exe = inner.read("Emuera1824+v24/Emuera1824+v24.exe")
    assert digest(exe) == harness.NATIVE_SHA
    source = root / "evidence/printwait-resumption-followup"
    cases = json.loads((source / "index.json").read_bytes())["cases"]
    output.mkdir()
    with TemporaryDirectory(dir=output) as scratch, harness.shared_lock(args.lock_dir) as lock:
        assert not harness.wait_for_native_absence()
        for cid, case in cases.items():
            raw_inputs = {}
            target = output / cid
            target.mkdir()
            game = Path(scratch) / cid
            (game / "CSV").mkdir(parents=True)
            engine = game / "Emuera1824+v24.exe"
            engine.write_bytes(exe)
            for ref in case["inputs"]:
                name = Path(ref["file"]).relative_to(Path(cid) / "original")
                raw = (source / ref["file"]).read_bytes()
                assert digest(raw) == ref["sha256"]
                path = game / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(raw)
                raw_inputs[name.as_posix()] = ref["sha256"]
            timestamp = datetime.now(timezone.utc).isoformat()
            harness.check_lock(args.lock_dir, lock)
            run = native.run(engine, game, timeout=1, observe=observe(root, game, target))
            harness.check_lock(args.lock_dir, lock)
            assert not harness.wait_for_native_absence()
            assert run["desktop_closed"] and run["observation"]["input_sent"]
            assert all(digest((game / name).read_bytes()) == pin for name, pin in raw_inputs.items())
            run.pop("pid", None)
            result = {"case_id": cid, "historical_verdict": case["historical_verdict"],
                      "inputs": raw_inputs, "native_sha256": harness.NATIVE_SHA,
                      "started_utc": timestamp, "run": run}
            (target / "receipt.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print(cid, run["outcome"], flush=True)


if __name__ == "__main__":
    main()
