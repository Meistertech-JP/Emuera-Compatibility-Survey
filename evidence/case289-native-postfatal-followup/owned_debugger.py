import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import time
HARNESS=Path(__file__).resolve().parents[2]/'harness'
COMMANDS=()
def native_debug_runner():
    # Reuse the isolated launch and cleanup code with only the debugger argument added.
    source = (HARNESS / 'native.py').read_text(encoding='utf-8')
    command = 'subprocess.list2cmdline([str(exe)])'
    assert source.count(command) == 1
    scope = {}
    exec(compile(source.replace(command, 'subprocess.list2cmdline([str(exe), "-Debug"])'),
                 str(HARNESS / 'native.py'), 'exec'), scope)
    return scope['run']


def observe(desk, name, pid, process, out, *, commands=COMMANDS,
            diagnostic=('4行目', 'ADDCHARA'), fatal_line=4,
            result_field='character_counts', parse=int):
    u = ct.WinDLL('user32', use_last_error=True)
    callback = ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    u.EnumDesktopWindows.argtypes = [w.HANDLE, callback, w.LPARAM]
    u.EnumChildWindows.argtypes = [w.HWND, callback, w.LPARAM]
    u.GetWindowThreadProcessId.argtypes = [w.HWND, ct.POINTER(w.DWORD)]
    u.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ct.c_int]
    u.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ct.c_int]
    u.GetWindowLongW.argtypes = [w.HWND, ct.c_int]
    u.SendMessageTimeoutW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM,w.UINT,w.UINT,ct.POINTER(ct.c_size_t)]
    u.SendMessageTimeoutW.restype = w.LPARAM
    u.PostMessageW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    u.PostMessageW.restype = w.BOOL

    def owned(h):
        process_id = w.DWORD()
        u.GetWindowThreadProcessId(h, ct.byref(process_id))
        return process_id.value == pid

    def name_of(h, reader):
        b = ct.create_unicode_buffer(512)
        reader(h,b,len(b))
        return b.value

    def message(h, code, wp, lp):
        assert owned(h)
        ret = ct.c_size_t()
        if not u.SendMessageTimeoutW(h,code,wp,lp,2,1500,ct.byref(ret)):
            raise OSError(ct.get_last_error(),'owned window message failed')
        return ret.value

    def post(h, code, wp, lp):
        assert owned(h)
        if not u.PostMessageW(h,code,wp,lp):
            raise OSError(ct.get_last_error(),'owned window message was not queued')

    def read(h):
        n = message(h,0x000E,0,0)
        assert n < 100000
        buf = ct.create_unicode_buffer(n+1)
        message(h,0x000D,len(buf),ct.addressof(buf))
        return buf.value

    def windows(parent=None):
        rows=[]
        @callback
        def each(h,_):
            if owned(h):
                rows.append((h,name_of(h,u.GetClassNameW),u.GetWindowLongW(h,-16)))
            return True
        if parent is None:
            if not u.EnumDesktopWindows(desk,each,0):
                assert not rows
        else:
            assert owned(parent)
            u.EnumChildWindows(parent,each,0)
        return rows

    bounded = time.monotonic() + 8
    log = out/'game/emuera.log'
    while time.monotonic() < bounded:
        if log.is_file() and 'CASE289 PREFATAL_READY' in log.read_text(encoding='utf-16'):
            break
        time.sleep(.05)
    else:
        raise RuntimeError('Original WAIT checkpoint missing')
    before_wait = log.read_bytes()
    assert not all(term in before_wait.decode('utf-16') for term in diagnostic)
    (out/'wait-checkpoint.log').write_bytes(before_wait)
    parents = [h for h, cls, style in windows()
               if style & 0x10000000 and 'デバッグウインドウ' not in name_of(h,u.GetWindowTextW)]
    time.sleep(.7)
    rect=w.RECT()
    u.GetClientRect.argtypes=[w.HWND,ct.POINTER(w.RECT)]
    surfaces=[]
    for parent in parents:
        for h, cls, style in windows(parent):
            if u.GetClientRect(h,ct.byref(rect)) and rect.right>=700 and rect.bottom>=400:
                surfaces.append(h)
    assert surfaces
    post(surfaces[0],0x0201,1,(40<<16)|32)
    post(surfaces[0],0x0202,0,(40<<16)|32)

    deadline = time.monotonic()+8
    hit = None
    while time.monotonic()<deadline:
        for h, cls, style in windows():
            if 'デバッグウインドウ' in name_of(h,u.GetWindowTextW):
                hit=h
                break
        if hit:
            break
        time.sleep(.1)
    if not hit:
        inventory=[(cls,style,name_of(h,u.GetWindowTextW)) for h,cls,style in windows()]
        (out/'top-windows.json').write_text(json.dumps(inventory,ensure_ascii=True),encoding='utf-8')
        raise AssertionError(inventory)
    tabs = [h for h, cls, style in windows(hit) if 'SYSTABCONTROL32' in cls.upper()]
    tab, = tabs
    assert message(tab,0x1304,0,0)==3
    # WinForms updates the selected TabPage after the actual tab control click.
    # Use bounded coordinates inside the third item; no desktop-wide input is used.
    for x in (178,205,150,225,250):
        point=(10<<16)|x
        post(tab,0x0201,1,point)
        post(tab,0x0202,0,point)
        time.sleep(.16)
        if message(tab,0x130B,0,0)==2:
            break
    children=windows(hit)
    inventory=[{'class':cls,'style':style} for _,cls,style in children]
    (out/'controls.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
    assert message(tab,0x130B,0,0)==2, 'Console tab was not selected'
    console_controls=[(h,style) for h,cls,style in children if '.EDIT.' in cls.upper() and style & 0x10000000]
    inp, = [h for h,style in console_controls if not style & 0x0004 and not style & 0x0800]
    console, = [h for h,style in console_controls if style & 0x0004 and style & 0x0800]
    deadline=time.monotonic()+8
    original=out/'game/emuera.log'
    baseline=''
    while time.monotonic()<deadline:
        if original.is_file():
            baseline=original.read_text(encoding='utf-16')
            if all(term in baseline for term in diagnostic):
                break
        time.sleep(.1)
    (out/'before-debugger-query.txt').write_text(baseline,encoding='utf-8')
    assert all(term in baseline for term in diagnostic)
    values=[]
    for i,command in enumerate(commands,1):
        buf=ct.create_unicode_buffer(command)
        assert message(inp,0x000C,0,ct.addressof(buf))
        assert read(inp)==command
        post(inp,0x0100,0x0D,0x001C0001)
        post(inp,0x0101,0x0D,0xC01C0001)
        marker=f'OBS31{"AB"[i-1]} N='
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            content=read(console)
            hits=[row for row in content.splitlines() if row.startswith(marker)]
            if hits:
                break
            time.sleep(.05)
        (out/f'debugger-query-{i}.txt').write_text(content,encoding='utf-8')
        value, = hits
        values.append(parse(value.removeprefix(marker)))
    return {'input_sent':True,result_field:values,'fatal_line':fatal_line,
            'input_delivery':'owned tab and Edit control messages; isolated desktop',
            'retained_screenshots':0}

