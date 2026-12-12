"""P6 state replay support. Stage Survey inputs only in a fresh output tree."""
from functools import cache
import json
import os
import re
import subprocess
import sys

from replay_350_evidence import NATIVE, NATIVE_SHA256, ROOT, check, read
from replay_350_routes import digest, verified
from native_replay import stage
from native_expectations import pyemuera_diagnostics

EVIDENCE = ROOT / "evidence"
LOG = ".pyemuera/logs/emuera.log"
HOST = "windows" if sys.platform == "win32" else "linux"
PYTHON = [sys.executable, "-I", "-B", "-X", "utf8"]
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def hashes(files):
    return {n: digest(v) for n, v in files.items()}


def file_ref(ref):
    path = (ROOT / ref["path"]).resolve()
    check(path.is_relative_to(EVIDENCE), "Invalid evidence reference")
    return verified(path.read_bytes(), ref["sha256"])


def member(z, ref):
    return verified(z.read(ref["member"]), ref["sha256"])


def observations(z):
    doc = json.loads(z.read("observations.json"))
    check(doc["native_sha256"] == NATIVE_SHA256, "Unexpected Native build")
    return doc


def isolated(folder):
    env = {k: v for k, v in os.environ.items() if k.upper() in {
        "PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT",
        "LD_LIBRARY_PATH", "LANG", "LC_ALL", "TZ"}}
    env.update({k: str(folder) for k in ("HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR")})
    return dict(cwd=folder, env=env, creationflags=FLAGS)


def stop_checks(native, run, *, reason=True):
    """Compare the Native prefix through the first stop, including ordered effects."""
    lines = native.decode("utf-16").splitlines()
    index, stop = next((i, m) for i, line in enumerate(lines)
                       if (m := re.match(r"(.+\.ERB)の(\d+)行目で(?:予期しない)?エラーが発生", line)))
    result = dict(prefix=run.out == lines[:index], stop=run.code == 1 and
                  run.diag.get("diagnostic") == [stop[1].casefold(), int(stop[2])])
    if reason:
        body = next(v.removeprefix("エラー内容：") for v in lines if v.startswith("エラー内容："))
        result["diagnostic"] = run.diag.get("diagnostic_message") == body
    return result


def result(key, record, checks, **extra):
    check(checks and all(type(v) is bool for v in checks.values()), "Empty or invalid comparison")
    return dict(condition_key=key, run=record, checks=checks,
                outcome="matched_scoped" if all(checks.values()) else "different_scoped", **extra)


class Capture:
    def __init__(self, folder, cmd, tape, inputs, root):
        self.game = folder / "game"
        proc = subprocess.run(cmd, input=tape, capture_output=True, timeout=30, **isolated(self.game))
        self.code = proc.returncode
        self.out = proc.stdout.decode().splitlines()
        self.err = proc.stderr.decode()
        self.diag = pyemuera_diagnostics(self.err, self.code, proc.stdout.decode())
        streams = {"stdout": proc.stdout, "stderr": proc.stderr}
        log = self.game / LOG
        self.log = log.read_bytes() if log.is_file() else None
        if self.log is not None:
            streams["outputlog"] = self.log
        for name, raw in streams.items():
            (folder / (name + ".bin")).write_bytes(raw)
        self.record = dict(folder=folder.relative_to(root).as_posix(), argv=cmd[len(PYTHON)+1:],
                           stdin_hex=tape.hex(), input_sha256=inputs, exit_code=self.code,
                           streams=hashes(streams))

    def compare(self, key, native, checks, **extra):
        return result(key, self.record, checks, native_log_sha256=digest(native), **extra)


class Replay:
    def __init__(self, engine, output, recipes):
        self.engine = engine
        self.pin = digest(engine.read_bytes())
        self.root = output
        self.recipes = recipes

    @cache
    def cli(self, key):
        return self.launch(key)

    def launch(self, key, label="main", *, args=None, files=None, dirs=None):
        recipe = self.recipes[key].copy()
        if files is not None:
            recipe["files"] = files
        if dirs is not None:
            recipe["empty_dirs"] = dirs
        folder = self.root / label / key[:16]
        folder.mkdir(parents=True)
        stage(folder / "game", recipe)
        argv = args or recipe["arguments"]
        check("." in argv and "--gui" not in argv, "Expected positional CLI")
        return Capture(folder, [*PYTHON, str(self.engine), *argv],
                       bytes.fromhex(recipe["stdin_hex"]), hashes(recipe["files"]), self.root)

    def observer(self, z, script, pin, folder, *args):
        """Run an unchanged, hash-pinned 3.2 observer, also hiding its CLI children."""
        (folder / script).write_bytes(verified(z.read(script), pin))
        wrapper = (
            "import functools,runpy,subprocess,sys\n"
            "if sys.platform=='win32':\n"
            " subprocess.run=functools.partial(subprocess.run,creationflags=subprocess.CREATE_NO_WINDOW)\n"
            "sys.argv=sys.argv[1:]\n"
            "runpy.run_path(sys.argv[0],run_name='__main__')\n")
        proc = subprocess.run([*PYTHON, "-c", wrapper, script, *args], input=b"",
                              capture_output=True, timeout=150, **isolated(folder))
        (folder / "observer.stdout").write_bytes(proc.stdout)
        (folder / "observer.stderr").write_bytes(proc.stderr)
        check(proc.returncode == 0, f"Observer failed in {folder.name}")
