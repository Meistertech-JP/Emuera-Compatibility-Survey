"""Read the archived single-case graphics runs without opening a graphics host."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re
from zipfile import ZipFile

GROUP='evidence/multi-group-101-20261117'
SHARED='evidence/shared-run-readback-20261127'
PINS={
    GROUP+'/index.json':'27193a76166965d737eb219bb9417de556496d9e1f416d58d27d86e6895cde1e',
    SHARED+'/grouped-launch-index.json':'7c6bdd93a525b521796a74cfb074b6e1580dc4ab53f4939928c39bc258bbd873',
    SHARED+'/grouped-replay.json':'70e25fb0ae4cd4df681745e87ac783c7b8cff7fd1085308b1d0785df5aefcbe2',
}
NATIVE='14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
PUBLIC='8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
BATCH_NUMBERS=(25,35,28,38,30,40,32,34,42,44,6,7,5,3,0,4,1,14,15,13,11,8,12,9)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def checked(read,name,pin,size=None):
    raw=read(name)
    check(digest(raw)==pin and (size is None or len(raw)==size),name)
    return raw


def verify(read):
    docs={name:json.loads(checked(read,name,pin)) for name,pin in PINS.items()}
    original=docs[GROUP+'/index.json']
    launch=docs[SHARED+'/grouped-launch-index.json']
    replay=docs[SHARED+'/grouped-replay.json']
    check(replay['execution_index_sha256']==PINS[SHARED+'/grouped-launch-index.json'] and replay['release_sha256']==PUBLIC,'replay pin')
    cases={}
    for number in BATCH_NUMBERS:
        batch=original['batches'][number]
        case,=batch['cases']
        cid=case['case_id']
        batch_id=f'{GROUP.split("/")[-1]}/{number}'
        launch_case=launch['cases'][cid]
        check(case['verdict']=='different_scoped' and launch_case=={
            'batch':batch_id,'case_pointer':'/cases/0','verdict':'different_scoped'},cid)
        check(replay['cases'][cid]=='exact_replay',cid)
        entry=launch['batches'][batch_id]
        check(entry['pointer']==f'/batches/{number}' and entry['source']==GROUP+'/index.json'
              and entry['source_sha256']==PINS[GROUP+'/index.json'],cid)
        n1,n2,public=batch['modes']
        r1,r2,prun=entry['modes']
        check([r['mode'] for r in entry['modes']]==[r['mode'] for r in batch['modes']],cid)
        check(r1['engine_sha256']==r2['engine_sha256']==NATIVE and prun['engine_sha256']==PUBLIC,cid)
        for mode in entry['modes']:
            check(not mode['missing_input_pins'] and mode['inputs']==prun['inputs'],cid)
        refs=[]
        for name,ref in prun['inputs'].items():
            raw=checked(read,ref['path'],ref['sha256'],ref['bytes'])
            refs.append({'label':name,**ref})
        found={}
        for mode in batch['modes']:
            for asset in mode['assets']:
                role=asset['role']
                if role not in ('history','stdout','stderr') or asset['status']!='included':
                    continue
                path=GROUP+'/'+asset['path']
                raw=checked(read,path,asset['sha256'],asset['size'])
                found[mode['mode'],role]=(raw,raw.decode(asset['encoding']).splitlines())
                refs.append({'label':mode['mode']+' '+role,'path':path,'sha256':asset['sha256'],'bytes':len(raw)})
        left,native=found[n1['mode'],'history']
        right,repeat=found[n2['mode'],'history']
        check(left==right and native==repeat and r1['saved_history_matches_receipt'] and r2['saved_history_matches_receipt'],cid)
        out,stdout=found[public['mode'],'stdout']
        err,stderr=found[public['mode'],'stderr']
        result_key=batch_id+'/'+public['mode']
        rec=replay['runs'][result_key]
        pins={'stdout':digest(out),'stderr':digest(err)}
        check(pins==rec['expected_sha256']==rec['observed_sha256'],cid)
        check(pins=={k:v['sha256'] for k,v in prun['original_outputs'].items()},cid)
        check(all(rec['checks'].values()) and rec['expected_returncode']==rec['observed_returncode']==prun['exit_code']==1,cid)
        receipt_note=case.get('public_target_body_executed',case.get('public_target_execution_observed'))
        check(receipt_note is False,cid)
        if cid.startswith('GRAPHICS233_'):
            check('GRAPHICS233.ERB' in '\n'.join(native) and any(line.startswith('BEGIN_') for line in native),cid)
        else:
            check('BEGIN234' in native and any(line.startswith('B234 ') for line in native),cid)
        native_stops=[line for line in native if re.search(r'\.ERBの\d+行目で(?:予期しない)?エラーが発生',line)]
        native_completed=any(line in ('DONE','DONE234') for line in native)
        check(bool(native_stops)!=native_completed,cid)
        public_diagnostics=[line for line in stderr if re.match(r'^ERB/.*:\d+: E_[A-Z_]+:',line)]
        check(len(public_diagnostics)==1 and not any(line in ('DONE','DONE234') for line in stdout),cid)
        kind=public_diagnostics[0].split(': ',2)[1]
        check(kind in ('E_LOAD','E_FUNCTION','E_UNSUPPORTED'),cid)
        cases[cid]={'batch':batch_id,'historical_verdict':case['verdict'],'original_case_pointer':f'/batches/{number}/cases/0',
             'native_history':native,'native_completed':native_completed,'native_stops':native_stops,
             'public_stdout':stdout,'public_diagnostics':public_diagnostics,'public_code':kind,
             'public_target_execution_observed':False,'native_natural_exit_observed':False,
             'receipt_pointer':'/runs/'+result_key.replace('/','~1'),'files':refs}
    check(len(cases)==24,'case count')
    return cases


def main():
    p=argparse.ArgumentParser(description=__doc__)
    paths=p.add_mutually_exclusive_group()
    paths.add_argument('--root',type=Path)
    paths.add_argument('--survey-zip',type=Path)
    a=p.parse_args()
    if a.survey_zip:
        with ZipFile(a.survey_zip) as z: cases=verify(z.read)
    else:
        root=(a.root or Path(__file__).resolve().parents[1]).resolve()
        def read(name):
            path=(root/name).resolve()
            check(path.is_relative_to(root),name)
            return path.read_bytes()
        cases=verify(read)
    print(json.dumps({'cases':cases},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
