from pathlib import Path
import ctypes as c
from ctypes import wintypes as w
import subprocess,sys,os,time,json,hashlib,traceback
from datetime import datetime,timezone
P=Path(__file__).resolve().parent
RUN=P/'public-01'
PUBLIC=Path(sys.argv[1])
EXPECTED=sys.argv[2]
RELEASE=Path(sys.argv[3])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
def inputs():return {p.relative_to(RUN).as_posix():{'sha256':sha(p),'size':p.stat().st_size} for p in sorted(RUN.rglob('*')) if p.is_file() and (p.parts[-2] in ('ERB','csv') or p.name=='emuera.config')}
k=c.WinDLL('kernel32',use_last_error=True);u=c.WinDLL('user32',use_last_error=True)
k.GetConsoleWindow.restype=w.HWND
u.GetForegroundWindow.restype=w.HWND
u.IsWindowVisible.argtypes=[w.HWND];u.IsWindowVisible.restype=w.BOOL
u.GetClientRect.argtypes=[w.HWND,c.POINTER(w.RECT)];u.GetClientRect.restype=w.BOOL
k.GetConsoleProcessList.argtypes=[c.POINTER(w.DWORD),w.DWORD];k.GetConsoleProcessList.restype=w.DWORD
k.GetStdHandle.argtypes=[w.DWORD];k.GetStdHandle.restype=w.HANDLE
k.GetConsoleMode.argtypes=[w.HANDLE,c.POINTER(w.DWORD)];k.GetConsoleMode.restype=w.BOOL
class COORD(c.Structure):_fields_=[('X',w.SHORT),('Y',w.SHORT)]
class CSBI(c.Structure):_fields_=[('size',COORD),('cursor',COORD),('attributes',w.WORD),('window',w.SMALL_RECT),('maximum',COORD)]
k.GetConsoleScreenBufferInfo.argtypes=[w.HANDLE,c.POINTER(CSBI)];k.GetConsoleScreenBufferInfo.restype=w.BOOL
k.ReadConsoleOutputCharacterW.argtypes=[w.HANDLE,w.LPWSTR,w.DWORD,COORD,c.POINTER(w.DWORD)];k.ReadConsoleOutputCharacterW.restype=w.BOOL
u.GetWindowRect.argtypes=[w.HWND,c.POINTER(w.RECT)];u.GetWindowRect.restype=w.BOOL
u.IsIconic.argtypes=[w.HWND];u.IsIconic.restype=w.BOOL
u.GetClassNameW.argtypes=[w.HWND,w.LPWSTR,c.c_int];u.GetClassNameW.restype=c.c_int
u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)];u.GetWindowThreadProcessId.restype=w.DWORD
def window_extra(h):
 rect=w.RECT();ok=bool(u.GetWindowRect(h,c.byref(rect)));name=c.create_unicode_buffer(256);u.GetClassNameW(h,name,256);pid=w.DWORD();tid=u.GetWindowThreadProcessId(h,c.byref(pid))
 return {'window_class':name.value,'window_owner_pid':pid.value,'window_owner_thread':tid,'iconic':bool(u.IsIconic(h)),'window_rect':[rect.left,rect.top,rect.right,rect.bottom] if ok else None}
def facts():
 h=k.GetConsoleWindow();fg=u.GetForegroundWindow();rect=w.RECT();ok=bool(u.GetClientRect(h,c.byref(rect)));pids=(w.DWORD*64)();count=k.GetConsoleProcessList(pids,64)
 modes={}
 for label,n in [('stdin',-10),('stdout',-11),('stderr',-12)]:
  mode=w.DWORD();good=bool(k.GetConsoleMode(k.GetStdHandle(n),c.byref(mode)));modes[label]={'ok':good,'mode':mode.value if good else None}
 return {**window_extra(h),'monotonic':time.monotonic(),'console_hwnd':int(h or 0),'visible':bool(u.IsWindowVisible(h)),'foreground_hwnd':int(fg or 0),'active':bool(h and h==fg),'isatty':[sys.stdin.isatty(),sys.stdout.isatty(),sys.stderr.isatty()],'client_rect':[rect.left,rect.top,rect.right,rect.bottom] if ok else None,'console_process_count':count,'console_process_ids':list(pids)[:min(count,64)],'console_modes':modes}
def cells():
 info=CSBI();out=k.GetStdHandle(-11)
 if not k.GetConsoleScreenBufferInfo(out,c.byref(info)):return {'ok':False,'error':c.get_last_error()}
 count=min(info.size.X*info.size.Y,1000000);buf=c.create_unicode_buffer(count+1);got=w.DWORD()
 ok=bool(k.ReadConsoleOutputCharacterW(out,buf,count,COORD(0,0),c.byref(got)))
 if ok:
  raw=c.string_at(c.addressof(buf),got.value*2);(RUN/'console-cells.utf16le.bin').write_bytes(raw)
  text=raw.decode('utf-16le');width=info.size.X
  (RUN/'console-cells.txt').write_text('\n'.join(text[i:i+width] for i in range(0,len(text),width)),encoding='utf-8')
 return {'ok':ok,'columns':info.size.X,'rows':info.size.Y,'cells_read':got.value,'cursor':[info.cursor.X,info.cursor.Y],'raw_sha256':sha(RUN/'console-cells.utf16le.bin') if ok else None}
def main():
 assert not (P/'WORKER_RECEIPT.json').exists()
 r={'started_utc':datetime.now(timezone.utc).isoformat(),'worker_pid':os.getpid(),'python':sys.version,'python_executable':sys.executable,'argv':[sys.executable,'-I',str(PUBLIC),'--debug','.'],'cwd':str(RUN),'public_sha256_before':sha(PUBLIC),'inputs_before':inputs(),'before':facts(),'samples':[],'input_injection':False,'focus_operations':False,'pipes':False,'startup_show':4,'worker_sha256_before':sha(Path(__file__))}
 child=None
 try:
  assert r['public_sha256_before']==EXPECTED
  write(P/'WORKER_STARTED.json',r)
  child=subprocess.Popen(r['argv'],cwd=RUN,stdin=None,stdout=None,stderr=None,close_fds=True)
  r['child_pid']=child.pid;until=time.monotonic()+20
  while child.poll() is None and time.monotonic()<until:
   r['samples'].append(facts());time.sleep(.02)
  if child.poll() is None:
   r['forced_cleanup']=True;child.terminate();child.wait(timeout=5)
  else:r['forced_cleanup']=False
  r['child_returncode']=child.returncode;r['child_terminal']=child.poll() is not None
 except BaseException:r['exception']=traceback.format_exc()
 finally:
  if child and child.poll() is None:child.terminate();child.wait(timeout=5);r['emergency_owned_cleanup']=True
  r['worker_sha256_after']=sha(Path(__file__));r['after']=facts();r['console_capture']=cells();r['inputs_after']=inputs();r['inputs_unchanged']=r['inputs_before']==r['inputs_after'];r['public_sha256_after']=sha(PUBLIC);r['public_unchanged']=r['public_sha256_after']==r['public_sha256_before']==EXPECTED;r['finished_utc']=datetime.now(timezone.utc).isoformat()
  write(P/'WORKER_RECEIPT.json',r)
if __name__=='__main__':main()
