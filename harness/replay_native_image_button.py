"""Observe a click delivered to the pinned Native image button on a private desktop."""
from argparse import ArgumentParser
import ctypes as ct
from ctypes import wintypes as w
import struct
import subprocess
import sys
import time

from replay_graphics_phases import SURVEY, sha
from replay_native_animation import run_case

MARKERS = {
    "gui-button-01": ("BUTTON_READY", "BUTTON_AFTER_CLICK", "BUTTON_RESULT="),
    "gui-button-mousekey-01": ("BUTTON_MOUSE_READY", "BUTTON_MOUSE_AFTER", "BUTTON_EVENT="),
}


def observe(desk, desktop, pid, process, work, markers, numeric_control=False):
    ready_marker, after_marker, result_prefix = markers
    user = ct.WinDLL("user32", use_last_error=True)
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.WaitForSingleObject.restype = w.DWORD
    callback = ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user.EnumDesktopWindows.argtypes = [w.HANDLE, callback, w.LPARAM]
    user.EnumChildWindows.argtypes = [w.HWND, callback, w.LPARAM]
    user.GetWindowThreadProcessId.argtypes = [w.HWND, ct.POINTER(w.DWORD)]
    user.GetWindowRect.argtypes = [w.HWND, ct.POINTER(w.RECT)]
    user.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ct.c_int]
    user.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM,
                                        w.UINT, w.UINT, ct.POINTER(ct.c_size_t)]
    user.SendMessageTimeoutW.restype = w.LPARAM
    user.IsWindowVisible.argtypes = [w.HWND]

    def owns(window):
        owner = w.DWORD()
        return bool(user.GetWindowThreadProcessId(window, ct.byref(owner))) and owner.value == pid

    def alive():
        return kernel.WaitForSingleObject(process, 0) == 0x102

    def wait_log(marker, timeout):
        deadline = time.monotonic() + timeout
        while alive() and time.monotonic() < deadline:
            logfile = work / "emuera.log"
            if logfile.is_file():
                raw = logfile.read_bytes()
                if raw and marker in raw.decode("utf-16").splitlines():
                    return raw
            time.sleep(.05)
        return None

    parents, surfaces, editors = [], [], []

    @callback
    def parent(window, _):
        if owns(window) and user.IsWindowVisible(window):
            parents.append(window)
        return True

    @callback
    def child(window, _):
        rect = w.RECT()
        if owns(window) and user.GetWindowRect(window, ct.byref(rect)):
            width, height = rect.right - rect.left, rect.bottom - rect.top
            if 700 <= width <= 4096 and 400 <= height <= 4096:
                surfaces.append((window, width, height))
            name = ct.create_unicode_buffer(256)
            if user.GetClassNameW(window, name, len(name)) and name.value.upper().startswith("WINDOWSFORMS10.RICHEDIT"):
                editors.append(window)
        return True

    before = wait_log(ready_marker, 8)
    if before is None:
        raise RuntimeError(f"{ready_marker} missing")
    (work / "before.log").write_bytes(before)
    if not user.EnumDesktopWindows(desk, parent, 0):
        raise RuntimeError("Cannot enumerate isolated desktop")
    main, = parents
    user.EnumChildWindows(main, child, 0)
    surface, sw, sh = surfaces[0]

    def capture(stage):
        crop = work / f"{stage}.bmp"
        subprocess.run([sys.executable, "-B", str(SURVEY / "harness/capture_crop.py"),
                        desktop, str(main), str(pid), str(crop)],
                       check=True, capture_output=True, timeout=5)
        raw = crop.read_bytes()
        offset, width, height = struct.unpack_from("<I4xii", raw, 10)
        assert (width, height) == (min(sw, 700), min(sh, 320))
        assert len(raw) == offset + width * height * 4
        return raw, offset, width, height

    def pixels(stage):
        raw, offset, width, height = capture(stage)
        colors = {"normal": [], "selected": []}
        for i, (pixel,) in enumerate(struct.iter_unpack("<I", raw[offset:])):
            shade = pixel & 0xFFFFFF
            if shade == 0x00FF00:
                colors["normal"].append(i)
            if shade == 0xFF00FF:
                colors["selected"].append(i)
        return {"sha256": sha(raw), "counts": {k: len(v) for k, v in colors.items()}}, colors, width

    def send(window, message, wparam, lparam):
        if not alive() or not owns(window):
            raise RuntimeError("Native process or input window no longer owned")
        reply = ct.c_size_t()
        if not user.SendMessageTimeoutW(window, message, wparam, lparam, 2, 3000, ct.byref(reply)):
            raise OSError(ct.get_last_error(), "Owned window message was not delivered")
        return reply.value

    first, hits, width = pixels("ready")
    button = hits["selected"] or hits["normal"]
    if not button:
        raise RuntimeError("Button not visible in the owned display crop")
    coords = [(i % width, sh - 1 - i // width) for i in button]
    x = (min(x for x, _ in coords) + max(x for x, _ in coords)) // 2
    y = (min(y for _, y in coords) + max(y for _, y in coords)) // 2
    if (x, y) not in coords:
        raise RuntimeError("Center point is outside the captured button color")
    point = x | (y << 16)
    send(surface, 0x0200, 0, point)
    hovered, _, _ = pixels("after-move")
    send(surface, 0x0201, 1, point)
    send(surface, 0x0202, 0, point)
    after = wait_log(after_marker, 3)
    after_crop, _, _ = pixels("after-click")
    lines = [] if after is None else after.decode("utf-16").splitlines()
    result = {"input_sent": True, "click_client_xy": [x, y], "surface_size": [sw, sh],
            "delivery": "WM_MOUSEMOVE, WM_LBUTTONDOWN and WM_LBUTTONUP to owned display",
            "ready": first, "after_move": hovered, "after_click": after_crop,
            "before_log_sha256": sha(before), "after_log_sha256": sha(after) if after else None,
            "result_lines": [line for line in lines if line.startswith(result_prefix)],
            "continuation_observed": after is not None}
    if numeric_control:
        if after is not None or (work / "emuera.log").read_bytes() != before:
            raise RuntimeError("Image click already changed the input state")
        editor, = editors
        text = ct.create_unicode_buffer("23")
        if not send(editor, 0x000C, 0, ct.addressof(text)):  # WM_SETTEXT
            raise RuntimeError("Owned editor rejected the numeric positive control")
        send(editor, 0x0100, 0x0D, 0x001C0001)  # WM_KEYDOWN, VK_RETURN
        control = wait_log(after_marker, 4)
        if control is None:
            raise RuntimeError("Numeric input did not release INPUT")
        control_lines = control.decode("utf-16").splitlines()
        if control_lines.count(result_prefix + "23") != 1:
            raise RuntimeError("Numeric input did not reach the expected RESULT")
        (work / "numeric-control.log").write_bytes(control)
        result["numeric_control"] = {
            "input": 23, "delivery": "WM_SETTEXT and VK_RETURN to owned RichEdit",
            "result_lines": [line for line in control_lines if line.startswith(result_prefix)],
            "continuation_observed": True, "log_sha256": sha(control),
        }
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=MARKERS)
    parser.add_argument("lock_dir")
    parser.add_argument("native_exe")
    parser.add_argument("output")
    parser.add_argument("--numeric-control", action="store_true")
    args = parser.parse_args()
    if args.numeric_control and args.case != "gui-button-01":
        parser.error("the numeric control applies only to the INPUT fixture")
    run_case(args.case, lambda *run: observe(*run, MARKERS[args.case], args.numeric_control),
             [args.lock_dir, args.native_exe, args.output])
