"""Replay the original eight-wait fixture on an isolated Native desktop."""
from argparse import ArgumentParser
import ctypes as ct
from ctypes import wintypes as win
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

SURVEY_SHA = "464b8cd036958d9b6f3c017b71c5f2370092082b8aafe48485c110607bffcd44"
NATIVE_SHA = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
SHARED = "evidence/shared-run-readback-20261127/grouped-launch-index.json"
BATCH = "multi-group-second-72-20261117/35"
STAGES = ("PRINTFORMSKW", "PRINTDATAKW", "PRINTDW", "PRINTVDW", "PRINTSDW", "PRINTFORMDW", "PRINTFORMSDW", "PRINTDATADW")


def digest(raw):
    return sha256(raw).hexdigest()


def observe(desk, _, pid, process, folder):
    user = ct.WinDLL("user32", use_last_error=True)
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    visit = ct.WINFUNCTYPE(win.BOOL, win.HWND, win.LPARAM)
    user.EnumDesktopWindows.argtypes = [win.HANDLE,visit,win.LPARAM]
    user.EnumDesktopWindows.restype = win.BOOL
    user.EnumChildWindows.argtypes = [win.HWND,visit,win.LPARAM]
    user.GetWindowThreadProcessId.argtypes = [win.HWND,ct.POINTER(win.DWORD)]
    user.GetClassNameW.argtypes = [win.HWND,win.LPWSTR,ct.c_int]
    user.SendMessageTimeoutW.argtypes = [win.HWND,win.UINT,win.WPARAM,win.LPARAM,
                                        win.UINT,win.UINT,ct.POINTER(ct.c_size_t)]
    user.SendMessageTimeoutW.restype = win.LPARAM
    user.PostMessageW.argtypes = [win.HWND,win.UINT,win.WPARAM,win.LPARAM]
    user.PostMessageW.restype = win.BOOL
    kernel.WaitForSingleObject.argtypes = [win.HANDLE,win.DWORD]
    kernel.WaitForSingleObject.restype = win.DWORD

    def alive():
        return kernel.WaitForSingleObject(process,0) == 0x102

    def owns(window):
        owner = win.DWORD()
        user.GetWindowThreadProcessId(window,ct.byref(owner))
        return owner.value == pid

    def find_editor():
        parents, editors = [], []

        @visit
        def parent(hwnd, _):
            if owns(hwnd):
                parents.append(hwnd)
            return True

        @visit
        def child(hwnd, _):
            classname = ct.create_unicode_buffer(256)
            user.GetClassNameW(hwnd,classname,len(classname))
            if owns(hwnd) and "RICHEDIT" in classname.value.upper():
                editors.append(hwnd)
            return True

        if not user.EnumDesktopWindows(desk,parent,0):
            raise OSError(ct.get_last_error(),"Cannot enumerate owned desktop")
        for hwnd in parents:
            user.EnumChildWindows(hwnd,child,0)
        if len(editors) != 1:
            raise RuntimeError(f"Expected one owned input editor, found {len(editors)}")
        return editors[0]

    path = folder / "emuera.log"
    def snapshot():
        if not path.is_file():
            return b"", []
        raw = path.read_bytes()
        try:
            return raw, raw.decode("utf-16").splitlines()
        except UnicodeError:
            return b"", []

    records = []
    input_sent = False
    error = None
    try:
        for number, stage in enumerate(STAGES,1):
            before = f"ARM240 {number} {stage}"
            after = f"AFTER240 {number} {stage}"
            deadline = time.monotonic() + 8
            while alive() and time.monotonic() < deadline:
                raw, lines = snapshot()
                if before in lines:
                    break
                time.sleep(.06)
            else:
                raise RuntimeError(f"Did not reach {before}")
            # Allow the script to reach its wait after saving the ARM marker.
            time.sleep(.40)
            raw, lines = snapshot()
            if not alive() or before not in lines or after in lines:
                raise RuntimeError(f"Stage moved without owned input: {before}")
            editor = find_editor()
            if not owns(editor) or not alive():
                raise RuntimeError("Owned input target changed")
            (folder / f"before-{number}.log").write_bytes(raw)
            text = ct.create_unicode_buffer("")
            reply = ct.c_size_t()
            if not user.SendMessageTimeoutW(editor,0x000c,0,ct.cast(text,ct.c_void_p).value,
                                            2,3000,ct.byref(reply)) or not reply.value:
                raise RuntimeError("Could not clear the owned input editor")
            if not owns(editor) or not alive():
                raise RuntimeError("Owned input target changed after clearing")
            if not user.PostMessageW(editor,0x0100,13,0x001C0001):
                raise RuntimeError("Could not post Return key-down to owned editor")
            input_sent = True
            if not user.PostMessageW(editor,0x0101,13,0xC01C0001):
                raise RuntimeError("Could not post Return key-up to owned editor")
            records.append({"stage":number,"before":before,"after_absent_before_input":True,
                            "pre_input_log_sha256":digest(raw),"key":"Return","text":""})
    except (RuntimeError,OSError) as failure:
        error = str(failure)
    return {"input_sent":input_sent,"stages":records,"error":error,
            "method":"PostMessage to verified process-owned RichEdit on an isolated desktop; no desktop switch"}


def main():
    p=ArgumentParser(description=__doc__)
    for key in ("survey","exe","lock","out"):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    assert sys.platform=="win32" and digest(a.survey.read_bytes())==SURVEY_SHA
    binary=a.exe.read_bytes()
    assert digest(binary)==NATIVE_SHA
    a.out=a.out.resolve()
    a.out.mkdir()
    with ZipFile(a.survey) as z, TemporaryDirectory(dir=a.out,prefix="harness-") as scratch:
        manifest={r["path"]:(r["size"],r["sha256"]) for r in
                  json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def read(name, pin=None):
            raw=z.read(name)
            assert manifest[name]==(len(raw),digest(raw)) and (pin is None or digest(raw)==pin),name
            return raw
        pkg=Path(scratch)
        for n in ("harness.py","native.py","validator.py","audit.py","core.py"):
            (pkg/n).write_bytes(read("harness/"+n))
        sys.path.insert(0,str(pkg))
        from harness import shared_lock,check_lock,wait_for_native_absence
        import native
        sys.path.pop(0)
        book=json.loads(read(SHARED))
        batch=book["batches"][BATCH]
        [cli]=[m for m in batch["modes"] if m["receipt_kind"]=="verified_public_receipt"]
        inputs={name:read(r["path"],r["sha256"]) for name,r in cli["inputs"].items()}
        assert set(inputs)=={"ERB/SEARCHBOUND01.ERB","emuera.config"}
        original=json.loads(read(batch["source"],batch["source_sha256"]))["batches"][35]
        [first]=[m for m in original["modes"] if m["mode"]=="native-01"]
        [ref]=[r for r in first["assets"] if r["role"]=="history" and r["status"]=="included"]
        base_path=batch["source"].rsplit("/",1)[0]+"/"+ref["path"]
        old=read(base_path,ref["sha256"])
        recorded={}
        with shared_lock(a.lock) as nonce:
            for ordinal in (1,2):
                check_lock(a.lock,nonce)
                assert not wait_for_native_absence()
                folder=a.out/f"native-{ordinal:02d}"
                (folder/"ERB").mkdir(parents=True)
                (folder/"CSV").mkdir()
                for name,raw in inputs.items():
                    (folder/name).write_bytes(raw)
                exe=folder/a.exe.name
                exe.write_bytes(binary)
                receipt=native.run(exe,folder,timeout=6,
                                   observe=lambda desk,label,pid,proc:observe(desk,label,pid,proc,folder))
                assert not wait_for_native_absence()
                capture=(folder/"emuera.log").read_bytes()
                assert all((folder/n).read_bytes()==r for n,r in inputs.items())
                recorded[folder.name]={"receipt":receipt,"log_sha256":digest(capture),
                    "archive_log_byte_equal":capture==old}
                (folder/"receipt.json").write_text(json.dumps(recorded[folder.name],indent=2)+"\n",encoding="utf8")
                assert receipt["desktop_closed"]
                obs=receipt["observation"]
                assert obs["error"] is None and len(obs["stages"])==8,(folder.name,obs)
                lines=capture.decode("utf-16").splitlines()
                assert [t for t in lines if t.startswith(("ARM240 ","AFTER240 ","STATE240 "))] == [
                    t for t in old.decode("utf-16").splitlines() if t.startswith(("ARM240 ","AFTER240 ","STATE240 "))]
                assert lines.count("DONE240")==1
                print(folder.name,receipt["outcome"],recorded[folder.name]["archive_log_byte_equal"],flush=True)
    expected={key:{"historical_verdict":entry["verdict"],"case_pointer":entry["case_pointer"]}
              for key,entry in book["cases"].items() if key.startswith("PRINTNORMAL240_") and entry["batch"]==BATCH}
    assert len(expected)==6
    result={"survey_sha256":SURVEY_SHA,"native_sha256":NATIVE_SHA,"input_sha256":{k:digest(v) for k,v in inputs.items()},
            "scope":"New fixed-input Native runs. No retrospective assignment to the archived Native launch.",
            "archived_native_log":{"path":base_path,"sha256":digest(old)},"registered_cases":expected,"runs":recorded}
    (a.out/"readback.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()

