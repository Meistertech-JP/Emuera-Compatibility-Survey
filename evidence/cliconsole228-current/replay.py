"""Replay CLICONSOLE228 with unchanged fixture on Native GUI and redirected CLI."""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import subprocess
import sys

p=argparse.ArgumentParser(description=__doc__)
for name in ('survey','native','public','candidate','lock-dir','out'):
    p.add_argument('--'+name,required=True,type=Path)
a=p.parse_args()
root=a.survey.resolve()
sys.path.insert(0,str(root/'harness'))
import harness
import native

cid='CLICONSOLE228_PRECONDITION'
src=root/'evidence/console-host-observations-originals'
original=json.loads((src/'index.json').read_bytes())['cases'][cid]
pins={
    'Native': '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964',
    'PyEmuera-3.0.0': '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35',
    'PyEmuera-3.1.0.dev1': '3db83247711c749795022a324c2d2237a882604450758be67b4cffd7f7c1b10b'
}
paths={key:path.resolve() for key,path in zip(pins,(a.native,a.public,a.candidate))}
def digest(b):
    return sha256(b).hexdigest()
for key,path in paths.items():
    assert digest(path.read_bytes())==pins[key]
inputs={}
for row in original['inputs']:
    file=row['file']
    blob=(src/file).read_bytes()
    assert digest(blob)==row['sha256']
    inputs[file.split('/',1)[1]]=blob

out=a.out.resolve()
out.mkdir(exist_ok=False)
runs=[]
def now():
    return datetime.now(timezone.utc).isoformat()

for engine in ('Native','PyEmuera-3.0.0','PyEmuera-3.1.0.dev1'):
    for repeat in (1,2):
        work=out/f'{engine}-{repeat}'
        (work/'CSV').mkdir(parents=True)
        for name,data in inputs.items():
            target=work/name
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(data)
        start=now()
        path=paths[engine]
        if engine=='Native':
            copy=work/path.name
            copy.write_bytes(path.read_bytes())
            with harness.shared_lock(a.lock_dir) as lock:
                assert not harness.wait_for_native_absence()
                harness.check_lock(a.lock_dir,lock)
                receipt=native.run(copy,work,timeout=4)
                harness.check_lock(a.lock_dir,lock)
                assert not harness.wait_for_native_absence()
            receipt.pop('pid',None)
            assert receipt['desktop_closed'] and not receipt['input_sent']
            log=work/'emuera.log'
            raw=log.read_bytes()
            txt=raw.decode('utf-16')
            assert 'DONE_CASE228' in txt
            dims={name:int(v) for name,v in re.findall(r'(CLIENT(?:WIDTH|HEIGHT))=(\d+)',txt)}
            assert set(dims)=={'CLIENTWIDTH','CLIENTHEIGHT'} and min(dims.values())>0
            receipt.update(measurement=dims,host='isolated Native GUI',outputs={'emuera.log':digest(raw)})
        else:
            proc=subprocess.run([sys.executable,'-I','-B',str(path),'.'],cwd=work,input=b'',capture_output=True,timeout=10)
            output={'stdout.bin':proc.stdout,'stderr.bin':proc.stderr}
            for name,raw in output.items():
                (work/name).write_bytes(raw)
            assert proc.returncode==1 and b'CASE228.ERB:5' in proc.stderr and b'E_PLATFORM' in proc.stderr
            assert b'DONE_CASE228' not in proc.stdout
            receipt={'exit_code':proc.returncode,'host':'non-interactive redirected stdin/stdout',
                     'argv_options':['-I','-B','.'],'diagnostic':'E_PLATFORM','stop_line':5,
                     'outputs':{name:digest(blob) for name,blob in output.items()}}
        assert all((work/name).read_bytes()==data for name,data in inputs.items())
        receipt.update(run_id=work.name,engine=engine,engine_sha256=pins[engine],started_utc=start)
        runs.append(receipt)

assert runs[0]['measurement']==runs[1]['measurement']
record={'case_id':cid,'historical_verdict':original['historical_verdict'],
        'inputs':{name:digest(raw) for name,raw in inputs.items()},'windows':platform.platform(),
        'initial_csv_empty':True,'initial_save':'none','stdin_hex':'','runs':runs}
(out/'readback.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print([(x['run_id'],x.get('measurement',x.get('diagnostic'))) for x in runs],flush=True)
