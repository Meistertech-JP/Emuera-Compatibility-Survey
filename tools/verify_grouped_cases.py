"""Verify case-level BARCONFIG194, GQUERY230 and GMUTATE231 saved comparisons."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

SHARED='evidence/shared-run-readback-20261127/'
LAUNCH=SHARED+'grouped-launch-index.json'
REPLAY=SHARED+'grouped-replay.json'
A='evidence/multi-group-101-20261117'
B='evidence/multi-group-second-72-20261117'
PINS={
    A+'/index.json':'27193a76166965d737eb219bb9417de556496d9e1f416d58d27d86e6895cde1e',
    B+'/index.json':'5e6d5bf4cc105b4253bd71400c364d90fd5a2c5ff4d308bdf211585620f92c9d',
    LAUNCH:'7c6bdd93a525b521796a74cfb074b6e1580dc4ab53f4939928c39bc258bbd873',
    REPLAY:'70e25fb0ae4cd4df681745e87ac783c7b8cff7fd1085308b1d0785df5aefcbe2',
}
PUBLIC='8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
NATIVE='14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
BATCHES={A:(47,48,49,50,53,54,55,56), B:(19,22,24,26,29,31,33)}


def read_checked(read,path,pin,size=None):
    raw=read(path)
    if sha256(raw).hexdigest()!=pin or (size is not None and len(raw)!=size):
        raise ValueError(path)
    return raw


def bar_slice(lines, conditions):
    result=[]
    for token in conditions:
        if token.startswith('CFG_'):
            key,_,_=token.partition('=')
            line,=(line for line in lines if line.startswith(key+'='))
            result.append(line)
            continue
        begin,=(i for i,line in enumerate(lines) if line==token+'_BEGIN')
        stop,=(i for i,line in enumerate(lines) if line.startswith(token+'_END '))
        assert begin<stop
        result.extend(lines[begin:stop+1])
    return result


def verify(read):
    data={name:json.loads(read_checked(read,name,pin)) for name,pin in PINS.items()}
    launch,replay=(data[name] for name in (LAUNCH,REPLAY))
    assert replay['execution_index_sha256']==PINS[LAUNCH] and replay['release_sha256']==PUBLIC
    result={}
    for group,numbers in BATCHES.items():
        source=group+'/index.json'
        for number in numbers:
            batch=data[source]['batches'][number]
            bid=f'{group.rsplit("/",1)[1]}/{number}'
            entry=launch['batches'][bid]
            assert entry['source']==source and entry['source_sha256']==PINS[source] and entry['pointer']==f'/batches/{number}'
            n1,n2,pub=entry['modes']
            rec=replay['runs'][bid+'/'+pub['mode']]
            assert n1['engine_sha256']==n2['engine_sha256']==NATIVE and pub['engine_sha256']==PUBLIC
            assert n1['inputs']==n2['inputs']
            native_only=set(n1['inputs'])-set(pub['inputs'])
            expected_extras={'resources/PIX221.BMP','resources/SPRITES230.csv'} if group==A and number in (50,56) else set()
            assert native_only==expected_extras and all(n1['inputs'][name]==ref for name,ref in pub['inputs'].items())
            assert not any(m['missing_input_pins'] for m in entry['modes'])
            files=[{'label':label,'path':name,'sha256':PINS[name]} for name,label in
                   [(source,'original case index'),(LAUNCH,'launch and input receipt'),(REPLAY,'public replay receipt')]]
            for name,ref in pub['inputs'].items():
                read_checked(read,ref['path'],ref['sha256'],ref['bytes'])
                files.append({'label':name,**ref})
            for name in sorted(native_only):
                ref=n1['inputs'][name]
                read_checked(read,ref['path'],ref['sha256'],ref['bytes'])
                files.append({'label':'Native only '+name,**ref})
            streams={}
            for mode in batch['modes']:
                for a in mode['assets']:
                    role=a['role']
                    if a['status']!='included' or role not in ('history','stdout','stderr'):
                        continue
                    path=group+'/'+a['path']
                    raw=read_checked(read,path,a['sha256'],a['size'])
                    streams[mode['mode'],role]=(a['sha256'],raw.decode(a['encoding']).splitlines())
                    files.append({'label':mode['mode']+' '+role,'path':path,'sha256':a['sha256'],'bytes':len(raw)})
            native=streams['native-01','history']
            assert native==streams['native-02','history']
            assert n1['saved_history_matches_receipt'] and n2['saved_history_matches_receipt']
            out,err=(streams[pub['mode'],s] for s in ('stdout','stderr'))
            assert rec['expected_sha256']==rec['observed_sha256']=={'stdout':out[0],'stderr':err[0]}
            assert rec['expected_sha256']=={name:ref['sha256'] for name,ref in pub['original_outputs'].items()}
            assert rec['expected_returncode']==rec['observed_returncode']==pub['exit_code'] and all(rec['checks'].values())
            for i,case in enumerate(batch['cases']):
                cid=case['case_id']
                verdict=case['verdict']
                assert launch['cases'][cid]=={'batch':bid,'case_pointer':f'/cases/{i}','verdict':verdict}
                assert replay['cases'][cid]=='exact_replay'
                family=cid.split('_',1)[0]
                public_history=streams.get((pub['mode'],'history'))
                end='DONE230' if family=='GQUERY230' else 'DONE'
                assert end in native[1]
                if family=='BARCONFIG194':
                    assert pub['exit_code']==0 and public_history
                    first,second,third=(bar_slice(lines,case['conditions']) for lines in (native[1],public_history[1],out[1]))
                    assert second==third and (first==second)==(verdict=='matched_scoped')
                    scope='Case markers from the shared BAR and configuration batch.'
                    observations={'Native Emuera1824+v24':first,'PyEmuera 3.0.0 history':second,'PyEmuera 3.0.0 stdout':third}
                else:
                    assert len(batch['cases'])==1 and verdict=='different_scoped' and pub['exit_code']==1,cid
                    if family=='GQUERY230':
                        assert case['public_target_values_credited'] is False,cid
                        assert any(line.startswith('OBS230 ') for line in native[1]),cid
                    else:
                        assert case['public_target_body_reached'] is False and case['public_target_return_observed'] is False,cid
                        assert any(line.startswith('MISSING=') for line in native[1]),cid
                    diagnostics=[line for line in err[1] if re.match(r'^ERB/.*:\d+: E_(?:FUNCTION|LOAD|UNSUPPORTED):',line)]
                    assert len(diagnostics)==1 and end not in out[1],cid
                    assert not public_history or end not in public_history[1],cid
                    scope='Public CLI output ends before the target values are observed. Native GUI pixels were not compared.'
                    if native_only:
                        scope+=' Sprite resources are present in the Native runs only.'
                    observations={'Native Emuera1824+v24':native[1],'PyEmuera 3.0.0 stdout':out[1],'PyEmuera 3.0.0 stderr':err[1]}
                result[cid]={'family':family,'historical_verdict':verdict,'files':files,
                   'procedure_scope':scope,'observations':observations}
    assert len(result)==22
    return result


if __name__=='__main__':
    with ZipFile(Path(sys.argv[1])) as archive:
        print(json.dumps(verify(archive.read),ensure_ascii=False,indent=2))


