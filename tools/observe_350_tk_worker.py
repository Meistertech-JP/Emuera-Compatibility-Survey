"""One observation in a fresh private process. No system input, VM access or desktop switch."""
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import sys
from time import monotonic, sleep
from types import SimpleNamespace

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
WIN = sys.platform == "win32"


def isolate(folder):
    if WIN:
        source = EVIDENCE / "version-comparison-3.2.0/supplement/harness/private_desktop.py"
        name = runpy.run_path(str(source))["current"]()
        token = folder / "desktop.sha256"
        deadline = monotonic() + 4
        while not token.exists() and monotonic() < deadline:
            sleep(.01)
        if not name.startswith("EmueraHarness_") or token.read_text("ascii") != sha256(name.encode()).hexdigest():
            raise RuntimeError("Wrong desktop")
    elif sys.platform != "linux" or not os.getenv("DISPLAY"):
        raise RuntimeError("Use an isolated Xvfb display")
    for subdir, keys in (("home", "HOME USERPROFILE APPDATA LOCALAPPDATA XDG_CONFIG_HOME XDG_CACHE_HOME PYEMUERA_CONFIG_HOME"),
                         ("tmp", "TMP TEMP TMPDIR")):
        (folder / subdir).mkdir()
        for key in keys.split():
            os.environ[key] = str(folder / subdir)


@contextmanager
def private_keys(mode, facts):
    """Shift+A requires an owned X server, even when a caller already supplied DISPLAY."""
    if WIN or mode not in ("cold", "held"):
        yield
        return
    import select
    import subprocess
    # Never direct XTest to the caller's display. Only the worker owns this server.
    with subprocess.Popen(["Xvfb", "-displayfd", "1", "-nolisten", "tcp", "-noreset",
                           "-screen", "0", "1280x860x24"], stdout=subprocess.PIPE) as server:
        try:
            if not select.select([server.stdout], [], [], 8)[0]:
                raise TimeoutError("Private Xvfb not ready")
            number = server.stdout.readline().strip()
            if not number.isdigit() or server.poll() is not None:
                raise RuntimeError("No private display")
            os.environ["DISPLAY"] = ":" + number.decode("ascii")
            facts["key_source"] = "owned_xvfb_xtest"
            yield
        finally:
            server.terminate()


def shift_a(app, until, facts):
    """Replay the archived X11 sequence. Do not supply the answer to the runtime."""
    import ctypes as c
    if sys.platform != "linux" or facts.get("key_source") != "owned_xvfb_xtest":
        raise RuntimeError("No private X server")
    x = c.CDLL("libX11.so.6")
    test = c.CDLL("libXtst.so.6")
    x.XOpenDisplay.argtypes, x.XOpenDisplay.restype = [c.c_char_p], c.c_void_p
    x.XQueryKeymap.argtypes = [c.c_void_p, c.c_void_p]
    x.XCloseDisplay.argtypes = [c.c_void_p]
    test.XTestFakeKeyEvent.argtypes = [c.c_void_p, c.c_uint, c.c_int, c.c_ulong]
    connection = x.XOpenDisplay(os.environ["DISPLAY"].encode("ascii"))
    if not connection:
        raise RuntimeError("XOpenDisplay failed")
    events = facts["key_events"] = []

    def transition(keys, down):
        for code in keys:
            if not test.XTestFakeKeyEvent(connection, code, down, 0):
                raise RuntimeError("XTest failed")
            events.append([code, down])
        state = (c.c_ubyte * 32)()
        if not x.XQueryKeymap(connection, state) or any(
                bool(state[key // 8] & (1 << (key % 8))) != down for key in (50, 38)):
            raise RuntimeError("X11 state not observed")

    try:
        transition((), False)
        if not app.host.focused():
            raise RuntimeError("Focus lost")
        transition((50, 38), True)
        start = monotonic()
        until(lambda: monotonic() >= start + .25)
        transition((38, 50), False)
        facts["hold_ms"] = round((monotonic() - start) * 1000)
    finally:
        x.XCloseDisplay(connection)


def drive(app, root, game, spec, facts):
    """Use only the isolated client's own callbacks and Tk variables."""
    mode = spec["mode"]
    path = game / ".pyemuera/logs/emuera.log"

    def until(ready, seconds=10):
        deadline = monotonic() + seconds
        while monotonic() < deadline:
            root.update()
            if ready():
                return
            if app.runtime.error or facts.get("callback_error"):
                raise RuntimeError("Tk or pipe failure")
            sleep(.008)
        raise TimeoutError()

    def reached(marker):
        return path.is_file() and marker.encode("utf-16-le") in path.read_bytes()

    def wait_for(index=None, seconds=10):
        until(lambda: app.input and app.input["input_id"] != index and app.canvas.winfo_viewable(), seconds)
        return app.input["input_id"]

    if mode in ("active", "cold", "held"):
        until(lambda: reached("PHASE INITIAL_INACTIVE" if mode == "active" else "INITIAL_ZERO VALUE=0"))
        root.deiconify()
    if mode in ("released", "active", "cold", "held"):
        until(lambda: app.canvas.winfo_viewable())
        app.entry.focus_force()
        until(app.host.focused, 3)
        facts["focused"] = True
        if mode == "active":
            import tkinter as tk
            until(lambda: reached("SENTINELS R0="))
            other = tk.Toplevel(root)
            other.update_idletasks()
            other.focus_force()
            until(lambda: not app.host.focused(), 3)
        elif mode in ("cold", "held"):
            wait_for()
            if app.input["kind"] != "one_string":
                raise ValueError("Unexpected ONEINPUTS wait")
            if WIN:
                facts["unobserved"] = "held_key_requires_windows_input"
                return
            shift_a(app, until, facts)
    elif mode == "skip":
        wait_for()
        until(lambda: bool(app.frame))
        facts["right_click_wait"] = app.input["kind"]
        app.right_click(SimpleNamespace(x=5, y=5, state=0))
    elif mode in ("line", "one", "timed", "waitany"):
        last = None
        actions = facts["actions"] = []
        start = monotonic()
        for i, value in enumerate(spec["inputs"]):
            current = wait_for(last)
            if not actions:
                start = monotonic()
            kind = app.input["kind"]
            if kind != spec["kinds"][i]:
                raise ValueError("Unexpected wait kind")
            item = dict(input_id=current, kind=kind, value=value)
            actions.append(item)
            # Same callbacks as key-and-timed-wait-followup.zip/replay.py.
            app.entry_text.set(value)
            if mode == "waitany" and i == 0:
                for down in (True, False):
                    app.key(SimpleNamespace(keysym="Return", keycode=13, state=0), down)
            elif not (value and ("one_" in kind or kind == "key_wait")):
                app.submit()
            if i + 1 < len(spec["inputs"]) and spec.get("retry"):
                stop = monotonic() + .25
                until(lambda: monotonic() >= stop)
                item["same_wait"] = bool(app.input and app.input["input_id"] == current)
                if not item["same_wait"]:
                    raise ValueError("Retry changed wait")
            else:
                last = current
        if mode == "timed":
            if not actions:
                last = wait_for()
                start = monotonic()
                if app.input["kind"] != spec["timed_kind"]:
                    raise ValueError("Unexpected timer")
            wait_for(last, 40)
            facts["elapsed_to_next_wait_ms"] = round((monotonic() - start) * 1000)
            return
    until(lambda: app.diagnostics.ended and not app.frames, 14)
    if mode == "debug":
        until(lambda: app.debug_window and app.debug_window.winfo_viewable())
        window = app.debug_window
        window.tabs.select(2)
        window.refresh()
        until(lambda: window.console.winfo_viewable() and window.console.get("1.0", "end-1c").strip())
        facts["console"] = window.console.get("1.0", "end-1c").splitlines()
        facts["debug_mapped"] = bool(window.winfo_viewable() and window.console.winfo_viewable())


def measure(app, game, facts):
    face = app.host.font({"family": "ＭＳ ゴシック", "size_px": 18})
    facts["font"] = face.actual("family")
    widths = facts["widths"] = {}
    for unit in ("-", "ab", "x1/2", "x{ZZ202H(1)}"):
        count = 1
        while count < 1000 and face.measure(unit * count) <= 757:
            count += 1
        widths[unit] = [count - 1, face.measure(unit * (count - 1)), face.measure(unit * count)]
    log = game / ".pyemuera/logs/emuera.log"
    if log.is_file():
        lines = log.read_bytes().decode("utf16").splitlines()
        facts["wraps"] = {s: [face.measure(s), face.measure(s + t[0])]
                          for s, t in zip(lines, lines[1:])
                          if t and s.startswith(("P>", "O01 ", "O02 ", "O03 "))}


def capture(game, engine, spec, facts):
    import tkinter as tk
    from tkinter import font
    from tools.reference_gui.client import Client
    from tools.reference_gui.menus import GameClient
    from tools.reference_gui.wire import Pipe, engine_command

    mode = spec["mode"]
    root = tk.Tk()
    root.withdraw()
    def callback_error(cls, error, trace):
        facts["callback_error"] = cls.__name__
        if isinstance(error, ModuleNotFoundError) and error.name:
            facts["missing_module"] = error.name
    root.report_callback_exception = callback_error
    if WIN and mode not in ("active", "released", "held", "cold"):
        root.attributes("-disabled", True)
    facts["tk"] = root.tk.call("info", "patchlevel")
    trace = BytesIO()
    cmd = engine_command(engine) + [str(game), "--jsonl-api", "--jsonl-version", "2"]
    if mode == "debug":
        cmd.append("--debug")
    peer = Pipe(cmd, trace)
    try:
        if mode in ("display", "html", "font", "pointer", "skip", "waitany"):
            app = Client(root, peer, engine=engine)
            width = 1263 if mode == "skip" else 757
            root.geometry(f"{width + app.canvas_scroll.winfo_reqwidth()}x720+{root.winfo_screenwidth()+200}+10")
        else:
            app = GameClient(root, peer, game=game, engine=engine)
        if mode not in ("active", "held", "cold"):
            root.deiconify()
        try:
            drive(app, root, game, spec, facts)
        finally:
            facts.update(viewport=app.host.viewport(), viewable=bool(app.canvas.winfo_viewable()),
                         window_system=root.tk.call("tk", "windowingsystem"),
                         canvas_root=[app.canvas.winfo_rootx(), app.canvas.winfo_rooty()],
                         wait=app.input["kind"] if app.input else None)
            facts["viewport"].pop("keyboard_state", None)
            if mode == "pointer" and WIN:
                pointer = EVIDENCE / "native-v24/main-review06/pointer-replay/replay.py"
                facts["cursor_available"] = runpy.run_path(str(pointer))["win_cursor_available"]()
            if mode == "font":
                facts["arial"] = "arial" in {s.casefold() for s in font.families(root)}
            if mode in ("display", "html"):
                measure(app, game, facts)
    finally:
        peer.close()
        root.destroy()
    return trace.getvalue()


def observe(folder, engine, facts):
    isolate(folder)
    spec = json.loads((folder / "spec.json").read_bytes())
    if sha256(engine.read_bytes()).hexdigest() != spec["engine_sha256"]:
        raise ValueError("Engine changed")
    sys.path.insert(0, str(engine))
    from tools.reference_gui import client
    if Path(client.__loader__.archive).resolve() != engine:
        raise RuntimeError("GUI outside engine")
    import tkinter
    facts.update(engine_sha256=spec["engine_sha256"], tk=tkinter.TkVersion)
    game = folder / "game"
    mode = spec["mode"]
    if mode in ("graphics", "passive"):
        source = ("review05-graphics-original-tk/probe_graphics_original_tk.py" if mode == "graphics"
                  else "review05-passive-input-viewport-tk/probe.py")
        probe = runpy.run_path(str(EVIDENCE / source))
        result, wire, _ = probe["capture"](game, engine, spec["engine_sha256"])
        facts.update({k: result[k] for k in ("viewport", "viewable", "window_system")})
        facts["viewport"].pop("keyboard_state", None)
    else:
        with private_keys(mode, facts):
            wire = capture(game, engine, spec, facts)
    messages = [json.loads(line)["message"] for line in wire.splitlines()]
    ended = [m for m in messages if m.get("event") == "session.ended"]
    facts["ends"] = len(ended)
    if ended and ended[-1].get("error"):
        err = ended[-1]["error"]
        facts["diagnostic"] = {k: err.get(k) for k in ("file", "line", "diagnostic_message")}
    facts["events"] = [m["event"] for m in messages if m.get("event", "").startswith("input.")]
    if mode == "pointer":
        ids = {m["request_id"] for m in messages if m.get("operation") == "pointer.position"}
        facts["requests"] = len(ids)
        facts["positions"] = [m["params"]["result"] for m in messages if m.get("method") == "host.reply"
                              and m["params"]["request_id"] in ids]


if __name__ == "__main__":
    folder = Path.cwd()
    facts = {}
    try:
        observe(folder, Path(sys.argv[1]), facts)
    except Exception as error:
        import traceback
        facts["unobserved"] = type(error).__name__
        facts["location"] = [[Path(f.filename).name, f.lineno] for f in traceback.extract_tb(error.__traceback__)]
    log = folder / "game/.pyemuera/logs/emuera.log"
    if log.is_file():
        facts["log_sha256"] = sha256(log.read_bytes()).hexdigest()
    (folder / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
