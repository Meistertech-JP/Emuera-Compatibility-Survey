"""Recover case-level excerpts from the saved print-wait and character-array runs."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

SHARED = 'evidence/shared-run-readback-20261127/'
PRINT = 'evidence/multi-group-second-72-20261117/'
ARRAY = 'evidence/chara-array-invocation-161/'
PINS = {
    SHARED+'grouped-launch-index.json':'7c6bdd93a525b521796a74cfb074b6e1580dc4ab53f4939928c39bc258bbd873',
    SHARED+'grouped-replay.json':'70e25fb0ae4cd4df681745e87ac783c7b8cff7fd1085308b1d0785df5aefcbe2',
    SHARED+'array-catch-replay.json':'c5730f0517902f58058d037960280d01bbf7ca840b0171d6ddd02b719038412a',
    SHARED+'cli-streams.json':'48effe0e5d63b9d8bfe081960a3028b58d810cbbfb0a0042e929078ad0eb1999',
    PRINT+'index.json':'5e6d5bf4cc105b4253bd71400c364d90fd5a2c5ff4d308bdf211585620f92c9d',
    ARRAY+'manifest.json':'1d0841b43d6ed8cbce807e16964d1831bfaded88ccffd2bd58a0971121c23b9b',
}
PUBLIC = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'


def record(read, ref, label, links=None):
    raw = read(ref['path'])
    if sha256(raw).hexdigest() != ref['sha256'] or len(raw) != ref.get('bytes',len(raw)):
        raise ValueError(ref['path'])
    if links is not None:
        links.append({'label':label,'path':ref['path'],'sha256':ref['sha256'],'bytes':len(raw)})
    return raw


def slice_wait(lines, name):
    at, = (i for i,line in enumerate(lines) if line.startswith('ARM240 ') and line.endswith(' '+name))
    arm = lines[at]
    stage = arm.split()[1]
    finish, = (i for i,line in enumerate(lines) if line == 'HTMLEND240 '+stage)
    block = lines[at:finish+1]
    after, = (line for line in block if line.removeprefix('> ') == f'AFTER240 {stage} {name}')
    assert any(line.startswith(f'STATE240 {stage} ') for line in block)
    assert f'HTMLBEGIN240 {stage}' in block
    comparable = [line.removeprefix('> ') if line == after else line for line in block
                  if 'ログファイルをemuera.logに出力しました' not in line]
    return block, comparable


def print_results(read, doc):
    source = PRINT+'index.json'
    grouped = SHARED+'grouped-launch-index.json'
    replay = SHARED+'grouped-replay.json'
    original = doc[source]['batches'][35]
    batch_id = PRINT.rstrip('/').split('/')[-1]+'/35'
    launch = doc[grouped]['batches'][batch_id]
    rec = doc[replay]['runs'][batch_id+'/public']
    assert doc[replay]['execution_index_sha256']==PINS[grouped]
    n1,n2,pub = launch['modes']
    assert n1['ui_input']['keys_by_stage']==n2['ui_input']['keys_by_stage']==['Return']*8
    assert pub['stdin']['hex']=='0a'*8 and rec['stdin_sha256']==pub['stdin']['sha256']
    assert pub['engine_sha256']==doc[replay]['release_sha256']==PUBLIC
    assert launch['source']==source and launch['source_sha256']==PINS[source] and launch['pointer']=='/batches/35'
    links = [{'path':name,'sha256':PINS[name],'label':label} for name,label in
             [(source,'original case index'),(grouped,'input and action index'),(replay,'public replay receipt')]]
    for name, ref in pub['inputs'].items():
        assert all(ref in mode['fixture_and_config'] for mode in (n1,n2))
        record(read,ref,name,links)
    histories = []
    for mode in original['modes']:
        asset, = (a for a in mode['assets'] if a['role']=='history' and a['status']=='included')
        raw = record(read,{'path':PRINT+asset['path'],'sha256':asset['sha256'],'bytes':asset['size']},
                     mode['mode']+' history',links)
        histories.append(raw.decode(asset['encoding']).splitlines())
    assert histories[0]==histories[1]
    stdout = record(read,pub['original_outputs']['stdout'],'public stdout',links).decode('cp932').splitlines()
    record(read,pub['original_outputs']['stderr'],'public stderr',links)
    assert rec['expected_sha256']==rec['observed_sha256']=={name:ref['sha256'] for name,ref in pub['original_outputs'].items()}
    assert pub['exit_code']==rec['expected_returncode']==rec['observed_returncode']==0 and all(rec['checks'].values())
    result = {}
    for i, case in enumerate(original['cases']):
        cid=case['case_id']
        assert case['verdict']=='matched_scoped'
        assert doc[grouped]['cases'][cid]=={'batch':batch_id,'case_pointer':f'/cases/{i}','verdict':'matched_scoped'}
        assert doc[replay]['cases'][cid]=='exact_replay'
        name=cid.split('_',1)[1]
        native, normalized_native=slice_wait(histories[0],name)
        public_log, _=slice_wait(histories[2],name)
        public_cli, normalized_cli=slice_wait(stdout,name)
        assert native==public_log and normalized_native==normalized_cli
        result[cid]={'family':'PRINTNORMAL240','historical_verdict':case['verdict'],'files':links,
            'procedure_scope':'Eight Return keys in the Native batch and eight line feeds in the public CLI replay.',
            'observations':{'Native Emuera1824+v24 (two saved runs)':native,
                            'PyEmuera 3.0.0 history':public_log,'PyEmuera 3.0.0 stdout':public_cli}}
    assert len(result)==6
    return result


def array_results(read, doc):
    source=ARRAY+'manifest.json'
    receipt=SHARED+'array-catch-replay.json'
    cli=SHARED+'cli-streams.json'
    original=doc[source]
    rec=doc[receipt]['batches']['CHARARRAYINVOKE']
    runs=doc[cli]['runs']['CHARARRAYINVOKE/default']
    assert rec['input_sha256']==rec['fixture_sha256']=={name:ref['sha256'] for name,ref in runs['inputs'].items()}
    links = [{'path':name,'sha256':PINS[name],'label':label} for name,label in
             [(source,'original case index'),(receipt,'case comparison receipt'),(cli,'raw stream index')]]
    assert original['shared_input_refs']['empty_directories']==['CSV']
    for label in rec['input_sha256']:
        ref=original['shared_input_refs'][label]
        assert ref['sha256']==rec['input_sha256'][label]
        record(read,ref,label,links)
    native_entry=original['outputs']['Emuera']
    assert native_entry['repeated_log_sha256']==[native_entry['sha256']]*2
    native=record(read,native_entry,'Native history',links).decode('utf-16').splitlines()
    saved_public=record(read,original['outputs']['PyEmuera_3.0.0'],'public archived history',links).decode('utf-16').splitlines()
    streams={}
    for key, version in runs['versions'].items():
        assert version['returncode']==rec[key+'_returncode']==0
        assert {n:r['sha256'] for n,r in version['outputs'].items()}==rec[key+'_output_sha256']
        for channel, ref in version['outputs'].items():
            raw=record(read,ref,key+' '+channel,links)
            if channel=='stdout':
                streams[key]=raw.decode(ref.get('encoding','cp932')).splitlines()
    assert runs['versions']['archived']['engine_sha256']==doc[receipt]['baseline_sha256']==PUBLIC
    assert runs['versions']['candidate']['engine_sha256']==doc[receipt]['candidate_sha256']
    result={}
    for case in original['cases']:
        cid=case['case_id']
        row=rec['cases'][cid]
        def markers(lines):
            return [line for line in lines if line.startswith(tuple(case['marker_prefixes']))]
        assert row['native']==markers(native) and row['public_3_0']==markers(saved_public)==markers(streams['archived'])
        assert row['candidate']==markers(streams['candidate'])
        assert row['candidate_matches_native']==(row['candidate']==row['native'])
        result[cid]={'family':'CHARARRAYINVOKE','historical_verdict':row['historical_verdict'],'files':links,
            'procedure_scope':'The archived public invocation did not record input hashes. The saved rerun used the pinned Native inputs.',
            'observations':{'Native Emuera1824+v24':row['native'],'PyEmuera 3.0.0':row['public_3_0'],
                            'Earlier 3.1.0.dev1 candidate ('+doc[receipt]['candidate_sha256'][:12]+')':row['candidate']}}
    assert len(result)==4
    return result


def verify(read):
    doc={name:json.loads(record(read,{'path':name,'sha256':pin},name)) for name,pin in PINS.items()}
    return print_results(read,doc) | array_results(read,doc)


if __name__=='__main__':
    with ZipFile(Path(sys.argv[1])) as archive:
        print(json.dumps(verify(archive.read),ensure_ascii=False,indent=2))

