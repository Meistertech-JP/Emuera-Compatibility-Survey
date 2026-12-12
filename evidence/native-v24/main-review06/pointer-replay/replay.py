"""Reobserve the four UIQUERY237 pointer cases from the Survey fixtures."""
import argparse
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
import time
import traceback
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PATTERN = re.compile(r"OBS237 S=([12]) V=(-?\d+) A=0 R=(-?\d+)")


def read_pin(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return raw


def observed(raw, case):
    lines = raw.decode("utf-16").splitlines()
    if f"BEGIN237 {case.removeprefix('UIQUERY237_')}" not in lines or "DONE237" not in lines:
        raise ValueError(f"Missing start or completion marker: {case}")
    values = [tuple(map(int, match.groups())) for line in lines if (match := PATTERN.fullmatch(line))]
    if [item[0] for item in values] != [1, 2]:
        raise ValueError(f"Expected two pointer samples with A=0: {case}")
    return values


def check_values(values, expected, form):
    destinations = [701, 701] if form == "expr" else expected
    if [item[1] for item in values] != expected or [item[2] for item in values] != destinations:
        raise ValueError(f"Pointer or RESULT mismatch: got {values}, expected {expected} / {destinations}")


def client_surfaces(desktop, pid):
    user = c.WinDLL("user32", use_last_error=True)
    callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user.EnumDesktopWindows.argtypes = (w.HANDLE, callback, w.LPARAM)
    user.EnumChildWindows.argtypes = (w.HWND, callback, w.LPARAM)
    user.GetWindowThreadProcessId.argtypes = (w.HWND, c.POINTER(w.DWORD))
    user.GetClientRect.argtypes = (w.HWND, c.POINTER(w.RECT))
    user.ClientToScreen.argtypes = (w.HWND, c.POINTER(w.POINT))
    surfaces = []

    @callback
    def child(hwnd, _):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, c.byref(owner))
        if owner.value == pid:
            rect, origin = w.RECT(), w.POINT()
            if user.GetClientRect(hwnd, c.byref(rect)) and user.ClientToScreen(hwnd, c.byref(origin)):
                surfaces.append([origin.x, origin.y, rect.right, rect.bottom])
        return True

    @callback
    def top(hwnd, _):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, c.byref(owner))
        if owner.value == pid:
            child(hwnd, 0)
            user.EnumChildWindows(hwnd, child, 0)
        return True

    if not user.EnumDesktopWindows(desktop, top, 0):
        raise c.WinError(c.get_last_error())
    return [rect for rect in surfaces if rect[2] >= 700 and 300 <= rect[3] <= 800]


def observe_native(desktop, _name, pid, _handle, log):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if log.is_file() and "DONE237".encode("utf-16-le") in log.read_bytes():
            return {"surfaces": client_surfaces(desktop, pid)}
        time.sleep(.04)
    raise TimeoutError("Native did not save DONE237")


def win_cursor_available():
    query = c.WinDLL("user32", use_last_error=True).GetCursorPos
    query.argtypes = (c.POINTER(w.POINT),)
    query.restype = w.BOOL
    return bool(query(c.byref(w.POINT())))


def gui_worker(runtime, engine, game):
    sys.path.insert(0, str(runtime))
    os.environ["PYEMUERA_CONFIG_HOME"] = str(game.parent / "settings")
    import tkinter as tk
    from tools.reference_gui.client import Client
    from tools.reference_gui.wire import Pipe, engine_command

    root = tk.Tk()
    root.withdraw()
    if sys.platform == "win32":
        root.attributes("-disabled", True)
    trace = BytesIO()
    pipe = None
    try:
        pipe = Pipe(engine_command(engine) + [str(game), "--jsonl-api", "--jsonl-version", "2"], trace)
        client = Client(root, pipe, engine=engine)
        screen_edge = root.winfo_screenwidth() + 200
        root.geometry(f"{757 + client.canvas_scroll.winfo_reqwidth()}x720+{screen_edge}+10")
        root.deiconify()
        deadline = time.monotonic() + 12
        cursor = 0
        ended = None
        while time.monotonic() < deadline and ended is None:
            root.update()
            with pipe.trace_lock:
                wire = trace.getvalue()
            for raw in wire[cursor:].splitlines():
                message = json.loads(raw)["message"]
                if message.get("event") == "session.ended":
                    ended = message
            cursor = len(wire)
            if client.input:
                raise RuntimeError("Unexpected input wait in the GUI route")
            time.sleep(.005)
        log = (game / ".pyemuera/logs/emuera.log").read_bytes()
        facts = {"ended": ended, "canvas_root": [client.canvas.winfo_rootx(), client.canvas.winfo_rooty()],
                 "viewable": bool(root.winfo_viewable()), "window_system": root.tk.call("tk", "windowingsystem"),
                 "viewport": client.host.viewport(), "log_sha256": sha256(log).hexdigest(),
                 "cursor_available": win_cursor_available() if sys.platform == "win32" else None}
    finally:
        if pipe is not None:
            pipe.close()
        root.destroy()
    (game.parent / "gui-log.bin").write_bytes(log)
    (game.parent / "gui-wire.jsonl").write_bytes(wire)
    (game.parent / "gui.json").write_text(json.dumps(facts), encoding="utf-8")


def verify_gui(folder, case, spec):
    facts = json.loads((folder / "gui.json").read_bytes())
    raw = read_pin(folder / "gui-log.bin", facts["log_sha256"])
    if not facts["viewable"] or not facts["ended"] or facts["ended"]["error"]:
        raise ValueError(f"Tk run did not finish normally: {case}")
    messages = [json.loads(line)["message"] for line in (folder / "gui-wire.jsonl").read_bytes().splitlines()]
    requests = {m["request_id"] for m in messages if m.get("operation") == "pointer.position"}
    replies = [m["params"]["result"] for m in messages if m.get("method") == "host.reply"
               and m["params"]["request_id"] in requests]
    if len(requests) != 2 or len(replies) != 2:
        raise ValueError(f"Expected two real GUI pointer requests: {case}")
    if sys.platform == "win32":
        origin = dict(zip(("x", "y"), (-value for value in facts["canvas_root"])))
        if facts["cursor_available"] or replies != [origin, origin]:
            raise ValueError(f"Win32 origin fallback not observed: {case}")
    axis = spec["axis"]
    offset = facts["viewport"]["height"] if axis == "y" else 0
    check_values(observed(raw, case), [reply[axis] - offset for reply in replies], spec["form"])
    return facts


def replay(runtime, out, lock_dir):
    sys.path[:0] = [str(ROOT / "harness/playlists"), str(ROOT / "harness")]
    from harness import check_lock, shared_lock, wait_for_native_absence
    from native import run
    from native_replay import plan, stage

    index = json.loads((HERE / "index.json").read_bytes())
    engine = runtime / "PyEmuera.pyz"
    read_pin(engine, index["product_sha256"])
    cases, recipes = plan("main")
    witnesses = {axis: read_pin(HERE / row["file"], row["sha256"])
                 for axis, row in index["native_witnesses"].items()}
    results = {}
    out.mkdir()
    with shared_lock(lock_dir) as nonce:
        if sys.platform == "win32":
            if wait_for_native_absence():
                raise RuntimeError("A separate Native process is active")
            with ZipFile(ROOT / index["native_bundle"]) as bundle:
                with ZipFile(BytesIO(bundle.read("Emuera1824+v24.zip"))) as archive:
                    exe = archive.read("Emuera1824+v24/Emuera1824+v24.exe")
            if sha256(exe).hexdigest() != index["native_sha256"]:
                raise ValueError("Native executable SHA-256 mismatch")
        for case, spec in index["cases"].items():
            key, = cases[case]
            recipe = recipes[key]
            if key != spec["condition_key"]:
                raise ValueError(f"Original recipe changed: {case}")
            saved = read_pin(ROOT / spec["native_log"], spec["native_log_sha256"])
            samples = observed(saved, case)
            check_values(samples, [value for _, value, _ in samples], spec["form"])
            folder = out / case
            folder.mkdir()
            result = {}
            check_lock(lock_dir, nonce)
            if sys.platform == "win32":
                game = folder / "native"
                files = dict(recipe["files"])
                for name, raw in files.items():
                    if name.lower().endswith(".erb"):
                        if raw.count(b"\nQUIT\r\n") != 1:
                            raise ValueError(f"Unexpected trailing QUIT fixture: {case}")
                        derived = raw.replace(b"\nQUIT\r\n", b"\nWAIT\r\n")
                        if spec["form"] == "expr" and derived != witnesses[spec["axis"]]:
                            raise ValueError(f"Historical witness does not match derived input: {case}")
                        files[name] = derived
                stage(game, {**recipe, "files": files})
                staged = game / "Emuera1824+v24.exe"
                staged.write_bytes(exe)
                log = game / "emuera.log"
                native_result = run(staged, game, timeout=.1, observe=lambda *args: observe_native(*args, log))
                native_result.pop("pid", None)
                live = observed(log.read_bytes(), case)
                coordinate = live[0][1]
                axis = spec["axis"]
                if not any(coordinate == (-x if axis == "x" else -y-height)
                           for x, y, _, height in native_result["observation"]["surfaces"]):
                    raise ValueError(f"Native pointer does not match its measured client surface: {case}")
                check_values(live, [coordinate, coordinate], spec["form"])
                result["native"] = {**native_result, "samples": live, "log_sha256": sha256(log.read_bytes()).hexdigest()}
            else:
                result["native"] = {"mode": "saved_windows_observation", "samples": samples}
            game = folder / "gui"
            stage(game, recipe)
            if sys.platform == "win32":
                worker = run(Path(sys.executable), folder, timeout=27,
                             argv=("-B", str(Path(__file__)), "--worker", str(runtime), str(engine), str(game)))
                if worker["outcome"] != "natural_rc0":
                    failure = folder / "worker-error.txt"
                    raise RuntimeError(f"GUI worker failed: {case}: {failure.read_text('utf-8') if failure.exists() else worker}")
            else:
                gui_worker(runtime, engine, game)
            result["gui"] = verify_gui(folder, case, spec)
            results[case] = result
    (out / "report.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"{len(results)} pointer cases passed")


def main():
    if sys.argv[1:2] == ["--worker"]:
        runtime, engine, game = map(Path, sys.argv[2:])
        try:
            gui_worker(runtime, engine, game)
        except Exception:
            (game.parent / "worker-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
            raise
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True, help="extracted PyEmuera runtime ZIP")
    parser.add_argument("--out", type=Path, required=True, help="new directory for raw observations")
    parser.add_argument("--lock-dir", type=Path, default=ROOT, help="existing shared Native lock directory")
    args = parser.parse_args()
    replay(args.runtime.resolve(), args.out.resolve(), args.lock_dir.resolve())


if __name__ == "__main__":
    main()
