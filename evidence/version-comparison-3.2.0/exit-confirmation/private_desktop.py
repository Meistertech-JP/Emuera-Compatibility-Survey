"""Launch only the local probe on an unswitched fresh desktop with an allowlisted environment."""
import argparse
import ctypes as c
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

HERE = Path(__file__).resolve().parent
user = c.WinDLL("user32", use_last_error=True)
kernel = c.WinDLL("kernel32", use_last_error=True)

def api(lib, name, ret, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = ret, args
    return fn

def require(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value

thread_id = api(kernel, "GetCurrentThreadId", w.DWORD)
thread_desktop = api(user, "GetThreadDesktop", w.HANDLE, w.DWORD)
station = api(user, "GetProcessWindowStation", w.HANDLE)
get_info = api(user, "GetUserObjectInformationW", w.BOOL, w.HANDLE, c.c_int,
               w.LPVOID, w.DWORD, c.POINTER(w.DWORD))

def object_name(handle):
    needed = w.DWORD()
    get_info(require(handle), 2, None, 0, c.byref(needed))  # UOI_NAME
    if not needed.value or needed.value > 65536:
        raise ValueError("invalid UOI_NAME length")
    buf = c.create_unicode_buffer(needed.value // c.sizeof(c.c_wchar))
    require(get_info(handle, 2, buf, c.sizeof(buf), c.byref(needed)))
    return buf.value

def current():
    return object_name(thread_desktop(thread_id()))

class Startup(c.Structure):
    _fields_ = [("cb", w.DWORD), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR),
                ("lpTitle", w.LPWSTR), *[(n, w.DWORD) for n in (
                    "dwX","dwY","dwXSize","dwYSize","dwXCountChars","dwYCountChars",
                    "dwFillAttribute","dwFlags")], ("wShowWindow", w.WORD),
                ("cbReserved2", w.WORD), ("lpReserved2", w.LPVOID),
                *[(n,w.HANDLE) for n in ("hStdInput","hStdOutput","hStdError")]]

class Proc(c.Structure):
    _fields_ = [("process",w.HANDLE), ("thread",w.HANDLE), ("pid",w.DWORD), ("tid",w.DWORD)]

class BasicLimit(c.Structure):
    _fields_ = [("processTime",c.c_longlong), ("jobTime",c.c_longlong), ("flags",w.DWORD),
                ("minWs",c.c_size_t), ("maxWs",c.c_size_t), ("active",w.DWORD),
                ("affinity",c.c_size_t), ("priority",w.DWORD), ("scheduling",w.DWORD)]
class ExtendedLimit(c.Structure):
    _fields_ = [("basic",BasicLimit), ("io",c.c_uint64 * 6), ("memory",c.c_size_t * 4)]

def run(runtime, output):
    if not (runtime / "PyEmuera.pyz").is_file() or not (runtime / "tools/reference_gui/ui_strings.json").is_file():
        raise ValueError("Use an extracted PyEmuera runtime ZIP root")
    name = "PyEmueraProbe_" + uuid.uuid4().hex
    parent = current()
    assert parent.casefold() != name.casefold()
    create = api(user, "CreateDesktopW", w.HANDLE, w.LPCWSTR,w.LPCWSTR,w.LPVOID,w.DWORD,w.DWORD,w.LPVOID)
    close_desktop = api(user, "CloseDesktop", w.BOOL, w.HANDLE)
    # READOBJECTS, CREATEWINDOW, CREATEMENU, ENUMERATE, WRITEOBJECTS.
    desktop = require(create(name, None, None, 0, 0xC7, None))
    close = api(kernel,"CloseHandle",w.BOOL,w.HANDLE)
    proc, job = Proc(), None
    try:
        assert object_name(desktop) == name
        scratch = output / name
        scratch.mkdir(parents=True)
        for d in ("tmp", "home", "roaming", "local"):
            (scratch / d).mkdir()
        windows = Path(os.environ["SystemRoot"])
        env = dict(SystemRoot=str(windows), WINDIR=str(windows), SystemDrive=windows.drive,
                   PATH=os.pathsep.join(map(str,(Path(sys.executable).parent,windows/"System32",windows))),
                   USERPROFILE=str(scratch/"home"), HOME=str(scratch/"home"),
                   APPDATA=str(scratch/"roaming"), LOCALAPPDATA=str(scratch/"local"),
                   TEMP=str(scratch/"tmp"), TMP=str(scratch/"tmp"), TMPDIR=str(scratch/"tmp"),
                   PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
                   NO_PROXY="*", PROBE_DESKTOP=name, PROBE_PARENT_DESKTOP=parent, PROBE_OUT=str(scratch))
        for key in ("ComSpec", "PATHEXT", "ProgramFiles", "ProgramFiles(x86)",
                    "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE"):
            if key in os.environ:
                env[key] = os.environ[key]
        block = c.create_unicode_buffer("\0".join(k+"="+v for k,v in sorted(env.items(),key=lambda p:p[0].lower()))+"\0")
        startup = Startup()
        startup.cb = c.sizeof(startup)
        startup.lpDesktop = object_name(station()) + "\\" + name
        spawn = api(kernel,"CreateProcessW",w.BOOL,w.LPCWSTR,w.LPWSTR,w.LPVOID,w.LPVOID,w.BOOL,
                    w.DWORD,w.LPVOID,w.LPCWSTR,c.POINTER(Startup),c.POINTER(Proc))
        cmd = c.create_unicode_buffer(subprocess.list2cmdline(
            [sys.executable, "-I", "-B", str(HERE / "probe.py"), str(runtime)]))
        job = require(api(kernel,"CreateJobObjectW",w.HANDLE,w.LPVOID,w.LPCWSTR)(None,None))
        limits = ExtendedLimit()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        require(api(kernel,"SetInformationJobObject",w.BOOL,w.HANDLE,c.c_int,w.LPVOID,w.DWORD)(
            job,9,c.byref(limits),c.sizeof(limits)))
        require(spawn(sys.executable,cmd,None,None,False,0x08000404,block,str(scratch),
                      c.byref(startup),c.byref(proc)))  # no console, Unicode env, suspended
        try:
            require(api(kernel,"AssignProcessToJobObject",w.BOOL,w.HANDLE,w.HANDLE)(job,proc.process))
        except BaseException:
            api(kernel,"TerminateProcess",w.BOOL,w.HANDLE,w.UINT)(proc.process,2)
            raise
        if api(kernel,"ResumeThread",w.DWORD,w.HANDLE)(proc.thread) == 0xffffffff:
            raise c.WinError()
        status = api(kernel,"WaitForSingleObject",w.DWORD,w.HANDLE,w.DWORD)(proc.process,120000)
        code = w.DWORD()
        require(api(kernel,"GetExitCodeProcess",w.BOOL,w.HANDLE,c.POINTER(w.DWORD))(proc.process,c.byref(code)))
        record = scratch/"result.json"
        flags = json.loads(record.read_text(encoding="utf-8"))["checks"] if record.exists() else {}
        assert all(type(v) is bool for v in flags.values())
        passed = status == 0 and code.value == 0 and bool(flags) and all(flags.values())
        print(json.dumps(dict(**flags, child_passed=passed),sort_keys=True),flush=True)
        return 0 if passed else 1
    finally:
        if job:
            close(job)
        for handle in (proc.thread, proc.process):
            if handle:
                close(handle)
        require(close_desktop(desktop))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path, help="Extracted PyEmuera runtime ZIP root")
    parser.add_argument("--out", required=True, type=Path, help="Parent directory for a new observation run")
    args = parser.parse_args()
    sys.exit(run(args.runtime.resolve(), args.out.resolve()))
