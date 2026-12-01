"""Replay historical CASE228 bytes in explicit classic conhost on a private desktop."""
from hashlib import sha256
import json,os,re,shutil,sys
from pathlib import Path

import argparse
parser=argparse.ArgumentParser(description=__doc__)
for name in ('prior-runs','public','candidate','lock-dir','out'):
    parser.add_argument('--'+name,required=True,type=Path)
args=parser.parse_args()
here=Path(__file__).resolve().parent
out=args.out.resolve()
out.mkdir(exist_ok=False)
sys.path.insert(0,str(here.parents[1]/'harness'))
from isolated_launcher import run
from harness import shared_lock,check_lock
history=json.loads((args.prior_runs/'readback.json').read_bytes())
inputs=history['inputs']
original=args.prior_runs/'Native-1'
worker=(here/'conhost_worker.py').read_text(encoding='utf-8')
conhost=Path(os.environ['SystemRoot'])/'System32/conhost.exe'
engines={'PyEmuera-3.0.0':args.public.resolve(),'PyEmuera-3.1.0.dev1':args.candidate.resolve()}
seq=[]
def digest(p):return sha256(p.read_bytes()).hexdigest()
with shared_lock(args.lock_dir) as lock:
 for engine,pyz in engines.items():
  expected=next(x['engine_sha256'] for x in history['runs'] if x['engine']==engine)
  assert digest(pyz)==expected
  for n in (1,2):
   work=out/'conhost'/f'{engine}-{n}'
   game=work/'public-01'
   (game/'csv').mkdir(parents=True)
   script=work/'worker.py'
   script.write_text(worker,encoding='utf-8')
   for f,sha in inputs.items():
    actual=original/f
    assert digest(actual)==sha
    destination=game/f
    destination.parent.mkdir(exist_ok=True)
    shutil.copyfile(actual,destination)
   check_lock(args.lock_dir,lock)
   observed=run(conhost,work,[sys.executable,'-I','-B',str(script),str(pyz),expected,str(args.lock_dir)])
   check_lock(args.lock_dir,lock)
   assert observed['desktop_closed'] and not observed['input_sent'] and observed['exit_code']==0
   rec=json.loads((work/'WORKER_RECEIPT.json').read_bytes())
   assert rec['child_returncode']==0 and rec['inputs_unchanged'] and rec['public_unchanged']
   log=game/'.pyemuera/logs/emuera.log'
   raw=log.read_bytes()
   text=raw.decode('utf-16')
   assert 'DONE_CASE228' in text
   dims={key:int(v) for key,v in re.findall(r'(CLIENT(?:WIDTH|HEIGHT))=(\d+)',text)}
   bounds={(q['client_rect'][2]-q['client_rect'][0],q['client_rect'][3]-q['client_rect'][1])
           for q in [rec['before'],*rec['samples'],rec['after']]
           if q['visible'] and q['client_rect']}
   assert len(bounds)==1 and bounds=={(dims['CLIENTWIDTH'],dims['CLIENTHEIGHT'])}
   rel=log.relative_to(out).as_posix()
   seq.append({'case_id':history['case_id'],'engine':engine,'engine_sha256':expected,'run_id':work.name,
               'started_utc':rec['started_utc'],'process_exit':rec['child_returncode'],'input_sent':False,
               'isolated_desktop':True,'measurement':dims,'own_console_dimensions':list(bounds),
               'finished_observed':True,'log':rel,'sha256':digest(log)})
(out/'conhost-readback.json').write_text(json.dumps({'runs':seq,'conhost_sha256':digest(conhost)},indent=2),encoding='utf-8')
print([(row['engine'],row['measurement']) for row in seq],flush=True)
