"""Read real exit dialog controls and exercise Cancel/OK on a private Windows desktop."""
import ctypes as c
from ctypes import wintypes as w
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from shutil import copytree
import sys
import threading
import time
import traceback
import zipfile

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parents[2]
RUNTIME = Path(sys.argv[1]).resolve()
OUT = Path(os.environ["PROBE_OUT"])
sys.path.insert(0, str(HERE))
from private_desktop import api, current, user

assert current() == os.environ["PROBE_DESKTOP"] != os.environ["PROBE_PARENT_DESKTOP"]
callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
window_list = api(user, "EnumWindows", w.BOOL, callback, w.LPARAM)
child_list = api(user, "EnumChildWindows", w.BOOL, w.HWND, callback, w.LPARAM)
window_pid = api(user, "GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
class_name = api(user, "GetClassNameW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
get_window_text = api(user, "GetWindowTextW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
message = api(user, "SendMessageTimeoutW", w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM,
              w.UINT, w.UINT, c.POINTER(c.c_size_t))
post = api(user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
visible = api(user, "IsWindowVisible", w.BOOL, w.HWND)
get_item = api(user, "GetDlgItem", w.HWND, w.HWND, c.c_int)
ancestor = api(user, "GetAncestor", w.HWND, w.HWND, w.UINT)
get_style = api(user, "GetWindowLongW", w.LONG, w.HWND, c.c_int)
result = {"checks": {}, "observations": {}}



def handles(pid, parent=None):
    found = []

    @callback
    def add(handle, _):
        owner = w.DWORD()
        window_pid(handle, c.byref(owner))
        if owner.value == pid and visible(handle):
            found.append(handle)
        return True

    if parent:
        child_list(parent, add, 0)
    else:
        window_list(add, 0)
    return found


def attr(read, handle):
    buf = c.create_unicode_buffer(1024)
    read(handle, buf, len(buf))
    return buf.value


def dialog_text(handle):
    buf = c.create_unicode_buffer(1024)
    copied = c.c_size_t()
    if not message(handle, 0x000D, len(buf), c.addressof(buf), 2, 600, c.byref(copied)):
        raise c.WinError()
    return buf.value


def wait(read, seconds=12):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if value := read():
            return value
        time.sleep(.015)
    raise TimeoutError("Expected window or state did not appear")


def dialog(pid):
    return next((handle for handle in handles(pid) if attr(class_name, handle) == "#32770"), None)


def send(hwnd, msg, wp=0, lp=0):
    value = c.c_size_t()
    if not message(hwnd, msg, wp, lp, 2, 600, c.byref(value)):
        raise c.WinError()
    return value.value


def post_to(hwnd, msg, wp=0, lp=0):
    if not post(hwnd, msg, wp, lp):
        raise c.WinError()


def observe(pid, choice):
    window = wait(lambda: dialog(pid), 17)
    title = attr(get_window_text, window)
    static = [h for h in handles(pid, window) if attr(class_name, h) == "Static"]
    text = [dialog_text(h) for h in static if get_style(h, -16) & 0x1f != 3]
    icon = any(get_style(h, -16) & 0x1f == 3 for h in static)  # SS_ICON
    buttons = [dialog_text(get_item(window, n)) for n in (1, 2)]
    default = send(window, 0x0400)  # DM_GETDEFID
    assert default >> 16 == 0x534b
    if choice == "dialog_close":
        post_to(window, 0x0112, 0xf060)  # WM_SYSCOMMAND, SC_CLOSE
    elif choice in ("enter", "escape"):
        vk = 13 if choice == "enter" else 27
        post_to(get_item(window, default & 0xffff), 0x0100, vk, 1)
        post_to(get_item(window, default & 0xffff), 0x0101, vk, 0xc0000001)
    else:
        command = 1 if choice == "ok" else 2
        post_to(window, 0x0111, command, get_item(window, command))
    wait(lambda: not visible(window))
    return {"title": title, "text": [s for s in text if s], "buttons": buttons,
            "icon": icon, "default_button_id": default & 0xffff}


def fixture(engine, ending):
    game = OUT / (engine + "-" + ending)
    copytree(HERE / "fixture", game)
    return game


def game_outputs(game):
    return {p.relative_to(game).as_posix(): sha(p.read_bytes()) for p in sorted(game.rglob("*"))
            if p.is_file() and (p.name in ("save00.sav", "0.json", "emuera.log"))}


def ready_outputs(game):
    def available():
        outputs = game_outputs(game)
        if (any(k.rsplit("/", 1)[-1] in ("save00.sav", "0.json") for k in outputs)
                and any(k.rsplit("/", 1)[-1] == "emuera.log" for k in outputs)):
            return outputs
    return wait(available)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def native():
    with zipfile.ZipFile(SURVEY / "vendor/emuera/Emuera1824-v24-with-notices.zip") as vendor:
        bundle = vendor.read("Emuera1824+v24.zip")
    with zipfile.ZipFile(BytesIO(bundle)) as archive:
        member = "Emuera1824+v24/Emuera1824+v24.exe"
        raw = archive.read(member)
    result["native_exe_sha256"] = sha(raw)
    if result["native_exe_sha256"] != "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964":
        raise ValueError("Native Emuera executable hash mismatch")
    win_ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    rows = {}
    for ending, choices in (("ok", ("cancel", "escape", "dialog_close", "ok")),
                            ("enter", ("enter",)), ("main_close", ())):
        game = fixture("native", ending)
        exe = game / "Emuera1824+v24.exe"
        exe.write_bytes(raw)
        with subprocess.Popen([str(exe)], cwd=game) as proc:
            try:
                outputs = ready_outputs(game)
                for choice in choices:
                    cmd = [str(win_ps), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                           str(HERE/"native_menu.ps1"), str(proc.pid), str(OUT/f"native-{choice}.txt")]
                    with subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as tool:
                        try:
                            entry = observe(proc.pid, choice)
                        finally:
                            if tool.poll() is None:
                                tool.wait(timeout=5)
                    assert tool.returncode == 0, f"Native menu automation exit: {tool.returncode}"
                    if choice in ("cancel", "escape", "dialog_close"):
                        assert proc.poll() is None and handles(proc.pid)
                        entry["window_kept_open"] = True
                    rows[choice] = entry
                if ending == "main_close":
                    win = next(h for h in handles(proc.pid) if "Exit confirmation fixture" in attr(get_window_text, h))
                    post_to(win, 0x0112, 0xf060)
                    rows[ending] = {"confirmation_shown": False}
                assert proc.wait(timeout=8) == 0
                assert game_outputs(game) == outputs
                rows[ending].update(exit_code=0, save_and_log_preserved=True)
            finally:
                if proc.poll() is None:
                    proc.terminate()
    result["observations"]["native"] = rows


def pyemuera():
    import tkinter as tk
    sys.path.insert(0, str(RUNTIME))
    from tools.reference_gui.menus import GameClient
    from tools.reference_gui.wire import Pipe
    engine = RUNTIME / "PyEmuera.pyz"
    result["pyz_sha256"] = sha(engine.read_bytes())
    result["py_host_sha256"] = {
        name: sha((RUNTIME / "tools/reference_gui" / name).read_bytes())
        for name in ("menus.py", "ui_strings.json")
    }
    rows = {}
    for ending, choices in (("ok", ("cancel", "escape", "dialog_close", "ok")),
                            ("enter", ("enter",)), ("main_close", ())):
        game = fixture("pyemuera", ending)
        root = tk.Tk()
        peer = Pipe([sys.executable, "-B", str(engine), str(game), "--jsonl-api", "--jsonl-version", "2"])
        try:
            app = GameClient(root, peer, game=game, engine=engine)
            def ready():
                root.update()
                return app.input and app.state_info and app.menubar
            wait(ready)
            outputs = ready_outputs(game)
            identity = app.epoch, app.input["input_id"]
            app.macros.set(0, "exit-marker")
            for choice in choices:
                captures, errors = [], []
                def read():
                    try:
                        captures.append(observe(os.getpid(), choice))
                    except Exception as exc:
                        errors.append(str(exc))
                watcher = threading.Thread(target=read, daemon=True)
                watcher.start()
                timer = root.after(20000, lambda: post_to(h, 0x0112, 0xf060)
                                   if (h := dialog(os.getpid())) else None)
                app.file_menu.invoke("終了")
                root.after_cancel(timer)
                watcher.join(22)
                if errors or not captures:
                    raise RuntimeError(errors or ["Missing real message box"])
                entry = captures[0]
                if choice in ("cancel", "escape", "dialog_close"):
                    root.update()
                    assert not app.closed and not app.exiting and (app.epoch, app.input["input_id"]) == identity
                    entry["window_kept_open"] = True
                rows[choice] = entry
            if ending == "main_close":
                post_to(ancestor(root.winfo_id(), 2), 0x0112, 0xf060)
                rows[ending] = {"confirmation_shown": False}
            def closed():
                root.update()
                if dialog(os.getpid()):
                    raise RuntimeError("Unexpected confirmation from the main window close")
                return app.closed
            wait(closed)
            assert peer.proc.wait(timeout=8) == 0
            assert game_outputs(game) == outputs
            assert "マクロキーF1:exit-marker" in (game/"macro.txt").read_text(encoding="cp932")
            rows[ending].update(exit_code=0, save_and_log_preserved=True)
        finally:
            peer.close()
            try:
                root.destroy()
            except tk.TclError:
                pass
    result["observations"]["pyemuera"] = rows


def main():
    for check in (pyemuera, native):
        try:
            check()
        except Exception:
            (OUT / (check.__name__ + "-error.txt")).write_text(traceback.format_exc(), encoding="utf-8")
            result["checks"][check.__name__ + "_completed"] = False
    expected = {"title": "終了", "text": ["ゲームを終了します"], "buttons": ["OK", "キャンセル"],
                "icon": False, "default_button_id": 1}
    for key, rows in result["observations"].items():
        for choice, row in rows.items():
            if choice != "main_close":
                result["checks"][key + "_" + choice + "_dialog"] = all(row.get(k) == v for k, v in expected.items())
        assert rows["main_close"]["confirmation_shown"] is False
    if len(result["observations"]) == 2:
        result["checks"]["native_and_pyemuera_dialog_and_lifecycle_match"] = (
            result["observations"]["native"] == result["observations"]["pyemuera"])
    (OUT/"result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if result["checks"] and all(result["checks"].values()) else 1

if __name__ == "__main__":
    sys.exit(main())
