"""Read animation color transitions from the pinned Native fixture."""
import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import struct
import subprocess
import sys
import time

import harness
import native
from replay_graphics_phases import SOURCE, SURVEY, EXE, NATIVE_SHA, sha, utc

CASE = "gui-animation-01"
COLORS = {bytes.fromhex("ffff00"): "cyan", bytes.fromhex("00ffff"): "yellow"}


def observe(desktop, name, pid, process, work):
    user = ct.WinDLL("user32", use_last_error=True)
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.WaitForSingleObject.restype = w.DWORD
    callback = ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user.EnumDesktopWindows.argtypes = [w.HANDLE, callback, w.LPARAM]
    user.GetWindowThreadProcessId.argtypes = [w.HWND, ct.POINTER(w.DWORD)]
    user.IsWindowVisible.argtypes = [w.HWND]
    windows = []

    @callback
    def visit(window, _):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(window, ct.byref(owner))
        if owner.value == pid and user.IsWindowVisible(window):
            windows.append(window)
        return True

    logfile = work / "emuera.log"
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline and kernel.WaitForSingleObject(process, 0) == 0x102:
        raw = logfile.read_bytes() if logfile.is_file() else b""
        if raw and "ANIMATION_READY" in raw.decode("utf-16").splitlines():
            break
        time.sleep(.08)
    else:
        raise RuntimeError("ANIMATION_READY missing")
    if not user.EnumDesktopWindows(desktop, visit, 0):
        raise RuntimeError("Cannot enumerate the isolated desktop")
    window, = windows
    samples = []
    start = time.monotonic()
    for index in range(25):
        time.sleep(max(0, start + index * .2 - time.monotonic()))
        if kernel.WaitForSingleObject(process, 0) != 0x102 or logfile.read_bytes() != raw:
            raise RuntimeError("Native state changed during animation observation")
        crop = work / f"frame-{index:02}.bmp"
        before = time.monotonic() - start
        subprocess.run([sys.executable, "-B", str(SURVEY / "harness/capture_crop.py"),
                        name, str(window), str(pid), str(crop)], check=True, timeout=5)
        after = time.monotonic() - start
        image = crop.read_bytes()
        offset = struct.unpack_from("<I", image, 10)[0]
        width, height = struct.unpack_from("<ii", image, 18)
        assert len(image) - offset == width * height * 4
        hits = dict.fromkeys(COLORS.values(), 0)
        for pos in range(offset, len(image), 4):
            color = COLORS.get(image[pos:pos+3])
            if color is not None:
                hits[color] += 1
        samples.append({"sample": index, "seconds": [before, after], "counts": hits,
                        "capture": crop.name, "sha256": sha(image)})
    return {"input_sent": False, "log_sha256": sha(raw), "samples": samples}


def run_case(case, observer, paths):
    lock_dir, exe, work = (Path(path).resolve() for path in paths)
    original = SOURCE / "cases" / case
    manifest = {entry["path"]: entry["sha256"]
                for entry in json.loads((SOURCE / "manifest.json").read_bytes())["files"]}
    inputs = {name: (original / name).read_bytes() for name in
              ("ERB/SEARCHBOUND01.ERB", "emuera.config")}
    assert all(sha(raw) == manifest[f"cases/{case}/{name}"] for name, raw in inputs.items())
    binary = exe.read_bytes()
    assert sha(binary) == NATIVE_SHA
    with harness.shared_lock(lock_dir) as nonce:
        if harness.wait_for_native_absence():
            raise RuntimeError("Native process already running")
        work.mkdir()
        (work / "CSV").mkdir()
        for name, raw in {**inputs, EXE: binary}.items():
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        harness.check_lock(lock_dir, nonce)
        result = native.run(work / EXE, work, timeout=1, observe=lambda *args: observer(*args, work))
        harness.check_lock(lock_dir, nonce)
        assert not harness.wait_for_native_absence()
        assert all((work / name).read_bytes() == raw for name, raw in inputs.items())
    result.update(case_id=case, engine_sha256=NATIVE_SHA, recorded_utc=utc(),
                  fixture_hashes={name: sha(raw) for name, raw in inputs.items()})
    (work / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["observation"]))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: replay_native_animation.py LOCK_DIR NATIVE_EXE NEW_OUT")
    run_case(CASE, observe, sys.argv[1:])
