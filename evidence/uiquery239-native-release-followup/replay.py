"""Observe the recovered INPUTMOUSEKEY fixtures on an owned private desktop."""
import ctypes as c
from ctypes import wintypes as w
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import time

import argparse
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--native',type=Path,required=True)
parser.add_argument('--lock-dir',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args()
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=False)
survey=Path(__file__).resolve().parents[2]
source=survey/'evidence/historical-partial-observations'
exe=args.native.resolve()
exe_sha='14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
sys.path.insert(0,str(survey/'harness'))
from harness import shared_lock, check_lock, wait_for_native_absence
import native

def sha(data):
    return sha256(data).hexdigest()

def write(path, value):
    with path.open('x',encoding='utf-8') as fp:
        json.dump(value,fp,ensure_ascii=False,indent=2)

def observe(desk, desktop, pid, process, work, case):
    user=c.WinDLL('user32',use_last_error=True)
    kernel=c.WinDLL('kernel32',use_last_error=True)
    kernel.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD]
    kernel.WaitForSingleObject.restype=w.DWORD
    callback=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    user.EnumDesktopWindows.argtypes=[w.HANDLE,callback,w.LPARAM]
    user.EnumChildWindows.argtypes=[w.HWND,callback,w.LPARAM]
    user.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
    user.GetClientRect.argtypes=[w.HWND,c.POINTER(w.RECT)]
    user.IsWindowVisible.argtypes=[w.HWND]
    user.SendMessageTimeoutW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM,w.UINT,w.UINT,c.POINTER(c.c_size_t)]
    user.SendMessageTimeoutW.restype=w.LPARAM

    def owns(hwnd):
        checked=w.DWORD()
        return bool(user.GetWindowThreadProcessId(hwnd,c.byref(checked))) and checked.value==pid

    def log():
        target=work/'emuera.log'
        try:
            return target.read_bytes()
        except (FileNotFoundError,PermissionError):
            return b''

    def contains(raw, marker):
        try:
            return marker in raw.decode('utf-16').splitlines()
        except UnicodeError:
            return False

    begin='BEGIN239 '+case.removeprefix('UIQUERY239_')
    deadline=time.monotonic()+9
    while not contains(log(),begin):
        if time.monotonic()>=deadline or kernel.WaitForSingleObject(process,0)!=0x102:
            raise RuntimeError('Native pre-wait checkpoint not reached')
        time.sleep(.05)
    start=time.monotonic()
    time.sleep(.7)
    before=log()
    assert contains(before,begin) and not contains(before,'OBS239')
    (work/'no-input-checkpoint.log').write_bytes(before)
    held_ms=round((time.monotonic()-start)*1000)

    parents=[]
    @callback
    def parent(hwnd,_):
        if owns(hwnd) and user.IsWindowVisible(hwnd):
            parents.append(hwnd)
        return True
    assert user.EnumDesktopWindows(desk,parent,0)
    main,=parents
    surfaces=[]
    @callback
    def child(hwnd,_):
        rect=w.RECT()
        if owns(hwnd) and user.GetClientRect(hwnd,c.byref(rect)) and rect.right>=700 and rect.bottom>=400:
            surfaces.append((hwnd,rect.right,rect.bottom))
        return True
    user.EnumChildWindows(main,child,0)
    surface,width,height=surfaces[0]
    x,y=32,40
    point=x | (y<<16)
    assert kernel.WaitForSingleObject(process,0)==0x102 and owns(surface)
    reply=c.c_size_t()
    assert user.SendMessageTimeoutW(surface,0x0201,1,point,2,3000,c.byref(reply)),c.get_last_error()
    deadline=time.monotonic()+4
    while True:
        after=log()
        if contains(after,'DONE239'):
            break
        if time.monotonic()>=deadline:
            raise RuntimeError('No continuation after delivered mouse-down')
        time.sleep(.05)
    raw_lines=after.decode('utf-16').splitlines()
    a,b=raw_lines.index('OBS239'),raw_lines.index('ENDOBS239')
    seen=dict(line.split('=',1) for line in raw_lines[a+1:b])
    expected={'A':'1','R0':'1','R1':'1048576','R2':str(x),'R3':str(y-height),'R4':'-1',
              'R5':'706','RS':'sentinel239'}
    assert seen==expected,(seen,expected,height)
    return {'input_sent':True,'input_protocol':'WM_LBUTTONDOWN to the process-owned main picture box on an isolated desktop',
            'input_client_xy':[x,y],'surface_dimensions':[width,height],
            'before_sha256':sha(before),'bounded_no_input_ms':held_ms,
            'after_sha256':sha(after),'after_values':seen,'done':True}

base=json.loads((source/'index.json').read_bytes())['cases']
exe_bytes=exe.read_bytes()
assert sha(exe_bytes)==exe_sha
result={'schema':'inputmousekey-native-release.v1','native_sha256':exe_sha,
        'windows':platform.platform(),'observations':{}}
for cid in ('UIQUERY239_no-timeout-zero','UIQUERY239_no-timeout-negative'):
    original=base[cid]
    inputs={}
    for item in original['inputs']:
        path=item['file']
        raw=(source/path).read_bytes()
        assert sha(raw)==item['sha256']
        inputs[path.split('/',1)[1]]=raw
    runs=[]
    for repeat in (1,2):
        work=out/cid/f'native-{repeat}'
        (work/'CSV').mkdir(parents=True)
        for rel,raw in {**inputs,exe.name:exe_bytes}.items():
            dest=work/rel
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(raw)
        started=datetime.now(timezone.utc).isoformat()
        with shared_lock(args.lock_dir) as lock:
            assert not wait_for_native_absence()
            check_lock(args.lock_dir,lock)
            rec=native.run(work/exe.name,work,timeout=2,observe=lambda *items: observe(*items,work,cid))
            check_lock(args.lock_dir,lock)
            assert not wait_for_native_absence()
        assert rec['outcome'] in ('natural_rc0','forced_termination') and rec['desktop_closed'] and rec['input_sent']
        assert rec['observation']['done']
        assert all((work/p).read_bytes()==raw for p,raw in inputs.items())
        assert sha((work/'emuera.log').read_bytes())==rec['observation']['after_sha256']
        rec.update(run_id=f'{cid}-native-{repeat}',started_utc=started,log_path=(work/'emuera.log').relative_to(out).as_posix())
        write(work/'result.json',rec)
        runs.append(rec)
    assert runs[0]['observation']['after_values']==runs[1]['observation']['after_values']
    result['observations'][cid]={'historical_verdict':original['historical_verdict'],
                                 'original_input_sha256':{p:sha(raw) for p,raw in inputs.items()},'runs':runs}
write(out/'readback.json',result)
print(json.dumps({c:r['runs'][0]['observation']['after_values'] for c,r in result['observations'].items()}))
