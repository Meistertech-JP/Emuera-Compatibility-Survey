"""Replay saved Native flag controls in a new temporary game."""
from pathlib import Path
import sys, os, subprocess as sp, tempfile, hashlib, json, platform, time, threading, zipfile
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
versions={'3.2.0':'091f916d89ed7ba1d401739bf7c0fee962a1a17103fcac8c8f9c2f42a24018f0','3.5.0':'f6f46e8aef824440c93ad3db5d04873ec224c5252ad3ec93ac179443b2388c11'}
files={'ERB/TWAITZERO01.ERB':'145cbe73a5bfab8ca529bf8e803df8263a8e42ae15263c202fdd09b8939615fb','emuera.config':'f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc'}
def sha(b):return hashlib.sha256(b).hexdigest()
def run(arg):
    ver,flag=arg
    tape=b'\n'
    with tempfile.TemporaryDirectory(prefix='wait-',dir=out) as folder:
        p=Path(folder)
        (p/'CSV').mkdir()
        with zipfile.ZipFile(root/'controlled-evidence.zip') as z:
            comparison=json.loads(z.read('comparison.json'))
            for name,digest in [('ERB/TWAIT.ERB',comparison['runs'][flag]['fixture_sha256']),('emuera.config',files['emuera.config'])]:
                buf=z.read('native/flag-'+flag+'/'+name)
                assert sha(buf)==digest
                (p/name).parent.mkdir(exist_ok=True)
                (p/name).write_bytes(buf)
        engine=root/ver/'PyEmuera.pyz'
        assert sha(engine.read_bytes())==versions[ver]
        start=time.monotonic()
        env=dict(os.environ,PYEMUERA_CONFIG_HOME=str(p/'prefs'))
        opts={'creationflags':sp.CREATE_NO_WINDOW} if os.name=='nt' else {}
        marker=threading.Event()
        lines=[]
        def stream(pipe):
            for line in iter(pipe.readline,b''):
                lines.append(line)
                if b'BEFORE_TWAIT' in line:marker.set()
                if len(lines)>12:break
        with sp.Popen([sys.executable,'-B','-X','utf8',str(engine),'.'],cwd=p,env=env,
                      stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,**opts) as proc:
            reader=threading.Thread(target=stream,args=(proc.stdout,),daemon=True)
            reader.start()
            try:
                if not tape:proc.stdin.close()
                assert marker.wait(20),ver
                before=time.monotonic()
                time.sleep(0.3)
                if tape:
                    proc.stdin.write(tape)
                    proc.stdin.close()
                sent=time.monotonic()
                try:
                    proc.wait(timeout=5.0)
                    stopped=False
                except sp.TimeoutExpired:
                    stopped=proc.poll() is None
                end=time.monotonic()
            finally:
                if proc.poll() is None:proc.kill()
                proc.wait(timeout=5)
                reader.join(5)
            stdout=b''.join(lines)
            stderr=proc.stderr.read()
            assert not reader.is_alive()
        return dict(flag=flag,version=ver,fixture=sha((p/'ERB/TWAIT.ERB').read_bytes()),pyz_sha256=versions[ver],tape=tape.decode(),marker_ms=round((before-start)*1000),
                    after_input_ms=round((end-sent)*1000),host_stopped=stopped,normal_exit_code=None if stopped else proc.returncode,
                    stdout=stdout.decode('utf8'),stdout_sha256=sha(stdout),stderr_bytes=len(stderr),
                    after_marker=b'AFTER_TWAIT' in stdout,diagnostic_error=b'E_' in stderr,warning_only=stderr.startswith(b'[PyEmuera warning] OUTPUTLOG') and len(stderr.splitlines())==1,log_written=(p/'.pyemuera/logs/emuera.log').exists())
with ThreadPoolExecutor(4) as pool:
    results=list(pool.map(run,[(v,t) for v in versions for t in ('0','1')]))
data=dict(platform=platform.system(),implementation=sys.implementation.name,python=sys.version,
          control_sha256=sha((root/'controlled-evidence.zip').read_bytes()),command=['-B','-X','utf8','PyEmuera.pyz','.'],results=results)
target=out/('control-'+platform.system().lower()+'-'+sys.implementation.name+'.json')
with target.open('x',encoding='utf8') as f:json.dump(data,f,indent=2)
print(target.name,[x['after_input_ms'] for x in results])
assert all(x['host_stopped']==(x['flag']=='1') and x['after_marker']==(x['flag']=='0') and x['warning_only'] and not x['diagnostic_error'] and x['log_written'] and x['normal_exit_code']==(0 if x['flag']=='0' else None) for x in results)
