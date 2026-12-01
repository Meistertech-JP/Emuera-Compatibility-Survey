"""Reobserve selected CASE289 variables after the original fatal expressions."""
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import argparse
parser=argparse.ArgumentParser(description=__doc__)
for name in ('native','public','candidate','lock-dir','out'):
    parser.add_argument('--'+name,required=True,type=Path)
args=parser.parse_args()
out=args.out.resolve()
out.mkdir(exist_ok=False)
s=Path(__file__).resolve().parents[2]
history=s/'evidence/historical-partial-observations'
history_cases=json.loads((history/'index.json').read_bytes())['cases']
replay=s/'evidence/case289-exact-replays-188'
replay_cases=json.loads((replay/'index.json').read_bytes())['cases']
exe=args.native.resolve()
pyz={'3.0.0':args.public.resolve(),'3.1.0.dev1':args.candidate.resolve()}
def digest(p):return sha256(p.read_bytes()).hexdigest()

sys.path[:0]=[str(Path(__file__).resolve().parent),str(s/'harness')]
import owned_debugger as deb
import harness

cases=['CASE289_SUPP_INC_NONLVALUE_POSTFATAL','CASE289_SUPP_DEC_READONLY_POSTFATAL']
results={}
for cid in cases:
  actual=history_cases[cid]
  rec=replay_cases[cid]
  pins={name:info['sha256'] for name,info in rec['native_session']['input_hashes'].items()}
  assert rec['native_session']['engine_sha256']==digest(exe)
  fixtures={}
  for item in actual['inputs']+rec['inputs']:
    name=item['file'].split('/',1)[1]
    path=(history if item in actual['inputs'] else replay)/item['file']
    assert digest(path)==pins[name]==item['sha256']
    fixtures[name]=path.read_bytes()
  vars=['A:0',*[v for v in actual['observed_post_values'] if v!='A:0']]
  form='|'.join(f'{v}={{{v}}}' for v in vars)
  diagnostic=(f"REVIEW.ERBの{actual['fault_line']}行目",actual['fault_statement'])
  commands=tuple(f'DEBUGPRINTFORML OBS31{letter} N={form}' for letter in 'AB')
  native_results=[]
  for i in (1,2):
    dest=out/cid/f'native-{i}'
    game=dest/'game'
    (game/'CSV').mkdir(parents=True)
    for name,value in {**fixtures,exe.name:exe.read_bytes()}.items():
      p=game/name
      p.parent.mkdir(exist_ok=True)
      p.write_bytes(value)
    now=datetime.now(timezone.utc).isoformat()
    with harness.shared_lock(args.lock_dir) as lock:
      assert not harness.wait_for_native_absence()
      harness.check_lock(args.lock_dir,lock)
      receipt=deb.native_debug_runner()(game/exe.name,game,timeout=.2,observe=lambda *args:deb.observe(
          *args,out=dest,commands=commands,diagnostic=diagnostic,fatal_line=actual['fault_line'],
          result_field='post_error_values',parse=lambda v:dict(item.split('=',1) for item in v.split('|'))))
      harness.check_lock(args.lock_dir,lock)
      assert not harness.wait_for_native_absence()
    assert receipt['desktop_closed'] and receipt['input_sent']
    a,b=receipt['observation']['post_error_values']
    assert a==b and all(a[k]==v for k,v in actual['observed_post_values'].items())
    for name,digest_value in pins.items():assert digest(game/name)==digest_value
    receipt.pop('pid',None)
    receipt.update(engine_sha256=digest(exe),started_utc=now,values=a,files={
        name:digest(dest/name) for name in ('wait-checkpoint.log','game/emuera.log','debugger-query-2.txt')})
    (dest/'readback.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    native_results.append(receipt)
  wanted=native_results[0]['values']
  assert wanted==native_results[1]['values']
  actual_pyz={}
  for label,engine in pyz.items():
    expected=rec['replay_versions'][label]['engine_sha256']
    assert digest(engine)==expected
    source=out/cid/'native-1/game'
    parsed=subprocess.run([sys.executable,'-I','-B',str(replay/'replay.py'),str(engine),str(source),json.dumps(wanted)],
                          capture_output=True,check=True,timeout=20)
    data=json.loads(parsed.stdout)
    assert data['matches_supported_native_values'] and data['diagnostic']['line']==actual['fault_line']
    file=out/cid/f'pyemuera-{label}.json'
    file.write_bytes(parsed.stdout)
    actual_pyz[label]={'engine_sha256':expected,'result_sha256':digest(file),'diagnostic':data['diagnostic'],
                       'values':data['selected_post_error_values']}
  results[cid]={'historical_verdict':actual['historical_verdict'],'input_pins':pins,
                'native':native_results,'pyemuera':actual_pyz}
  print(cid,wanted,flush=True)
(out/'readback.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
