"""Verify case slices and recorded execution receipts for three display families."""
import argparse
from hashlib import sha256
from functools import lru_cache
import json
from pathlib import Path
import re
from zipfile import ZipFile

EVIDENCE = 'evidence/'
SHARED = EVIDENCE+'shared-run-readback-20261127/'
NATIVE = '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
PUBLIC = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
LAUNCH_PIN = '7c6bdd93a525b521796a74cfb074b6e1580dc4ab53f4939928c39bc258bbd873'
REPLAY_PIN = '70e25fb0ae4cd4df681745e87ac783c7b8cff7fd1085308b1d0785df5aefcbe2'
SELECTION = {'multi-group-second-72-20261117':[0],'multi-group-101-20261117':[58,59,60,61]}


def require(condition,label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def section(lines,begin,end=None):
    require(lines.count(begin)==1,begin)
    start=lines.index(begin)
    if end is None:
        return lines[start:]
    require(lines[start+1:].count(end)==1,end)
    return lines[start:lines.index(end,start+1)+1]


def selected(case, group, history):
    condition, = case['conditions']
    condition = condition['id'] if isinstance(condition,dict) else condition
    if group.startswith('print-character'):
        if condition.startswith('guard_'):
            return section(history,'GUARD_ENTER_'+condition.removeprefix('guard_'))
        if condition=='skip_all_seven':
            start, = [line for line in history if line.startswith('STATE_BEFORE_SKIP=')]
            stop, = [line for line in history if line.startswith('STATE_AFTER_SKIP=')]
            return section(history,start,stop)
        return section(history,'BEGIN_'+condition,'END_'+condition)
    return section(history,condition+'_BEGIN',None if condition=='C202_20' else condition+'_END')


def diagnostic(native,stderr,cid):
    n=re.findall(r'^SEARCHBOUND01\.ERBの(\d+)行目でエラー', '\n'.join(native), re.M)
    p=re.findall(r'^ERB/SEARCHBOUND01\.ERB:(\d+): (E_[A-Z_]+): (.+)$','\n'.join(stderr),re.M)
    require(len(n)==len(p)==1 and n[0]==p[0][0],cid)
    message, = [line.removeprefix('エラー内容：') for line in native if line.startswith('エラー内容：')]
    return {'line':int(n[0]),'native_message':message,'public_code':p[0][1],'public_message':p[0][2]}


def verify(read):
    @lru_cache(maxsize=None)
    def load(name,pin):
        raw=read(name)
        require(digest(raw)==pin,name)
        return raw

    launch=json.loads(load(SHARED+'grouped-launch-index.json',LAUNCH_PIN))
    replay=json.loads(load(SHARED+'grouped-replay.json',REPLAY_PIN))
    require(replay['execution_index_sha256']==LAUNCH_PIN and replay['release_sha256']==PUBLIC,'replay identity')
    result={'cases':{},'batches':{}}
    for folder, numbers in SELECTION.items():
        for number in numbers:
            batch_key=f'{folder}/{number}'
            batch=launch['batches'][batch_key]
            old_index=json.loads(load(batch['source'],batch['source_sha256']))
            require(batch['pointer']==f'/batches/{number}',batch_key)
            index=old_index['batches'][number]
            n1,n2,public=index['modes']
            require((n1['mode'],n2['mode'])==('native-01','native-02'),batch_key)
            nrun1,nrun2,prun=batch['modes']
            require([m['mode'] for m in batch['modes']]==[m['mode'] for m in index['modes']],batch_key)
            require(nrun1['engine_sha256']==nrun2['engine_sha256']==NATIVE and prun['engine_sha256']==PUBLIC,batch_key)
            require(nrun1['inputs']==nrun2['inputs']==prun['inputs'],batch_key)
            require(all(not m['missing_input_pins'] for m in batch['modes']),batch_key)
            require(nrun1['saved_history_matches_receipt'] and nrun2['saved_history_matches_receipt'],batch_key)
            files=prun['inputs']
            for entry in files.values():
                require(len(load(entry['path'],entry['sha256']))==entry['bytes'],entry['path'])
            streams={}
            refs={}
            for mode in (n1,n2,public):
                label=mode['mode']
                refs[label]={}
                for ref in mode['assets']:
                    role=ref['role']
                    if role not in ('history','stdout','stderr','outputlog'):continue
                    name=f'{EVIDENCE}{folder}/{ref["path"]}'
                    raw=load(name,ref['sha256'])
                    require(len(raw)==ref['size'],name)
                    refs[label][role]={'path':name,'sha256':ref['sha256']}
                    streams[label,role]=raw.decode(ref['encoding']).splitlines()
            require(refs['native-01']['history']['sha256']==refs['native-02']['history']['sha256'],batch_key)
            check=replay['runs'][batch_key+'/'+public['mode']]
            pin={role:item['sha256'] for role,item in prun['original_outputs'].items()}
            require(pin==check['expected_sha256']==check['observed_sha256'] and all(check['checks'].values()),batch_key)
            require({role:refs[public['mode']][role]['sha256'] for role in pin}==pin,batch_key)
            require(check['observed_returncode']==check['expected_returncode']==prun['exit_code'],batch_key)
            result['batches'][batch_key]={'original_run_inputs':files,'raw_outputs':refs,
                 'exit_code':prun['exit_code'],'launch_pointer':'/batches/'+batch_key.replace('/','~1'),
                 'replay_pointer':'/runs/'+(batch_key+'/'+public['mode']).replace('/','~1')}
            for i,case in enumerate(index['cases']):
                cid=case['case_id']
                require(launch['cases'][cid]=={'batch':batch_key,'case_pointer':f'/cases/{i}','verdict':case['verdict']},cid)
                require(replay['cases'][cid]=='exact_replay',cid)
                native=selected(case,index['group'],streams['native-01','history'])
                recorded=selected(case,index['group'],streams[public['mode'],'history'])
                stdout=selected(case,index['group'],streams[public['mode'],'stdout'])
                row={'group':index['group'],'batch':batch_key,'verdict':case['verdict'],
                     'historical_case_pointer':f'/batches/{number}/cases/{i}',
                     'scope':index['scope'],'native_history':native,'public_history':recorded,'public_stdout':stdout,
                     'history_slice_equal':native==recorded}
                if cid.endswith(('C202_20','guard_negative','guard_count')):
                    row['stop']=diagnostic(native,streams[public['mode'],'stderr'],cid)
                result['cases'][cid]=row
    require(len(result['cases'])==55 and len(result['batches'])==5,'case count')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    config=parser.add_mutually_exclusive_group()
    config.add_argument('--root',type=Path)
    config.add_argument('--survey-zip',type=Path)
    args=parser.parse_args()
    try:
        if args.survey_zip:
            with ZipFile(args.survey_zip) as z:
                result=verify(z.read)
        else:
            root=(args.root or Path(__file__).resolve().parents[1]).resolve()
            def read(name):
                path=(root/name).resolve()
                require(path.is_relative_to(root),name)
                return path.read_bytes()
            result=verify(read)
    except (ValueError,KeyError,OSError) as exc:
        parser.exit(1,f'{exc}\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
