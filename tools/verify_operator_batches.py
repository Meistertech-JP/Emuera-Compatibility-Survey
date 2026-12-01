"""Check saved OPCONT268 and compound assignment evidence and replay the public CLI."""
import argparse
from hashlib import sha256
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

OP='evidence/opcont268-historical'
COMPOUND='evidence/compound-assignment-10-20261117'
REPLAY='evidence/shared-run-readback-20261127/operator-compound-replay.json'
PINS={
    OP+'/index.json':'a76d91f71854a813b4917fa8cd9dffb3f1f4bb852e3e61c7159a089b65875f1f',
    COMPOUND+'/records.json':'c743de9716e845daf8937efbec5fe4b585e94541926dc3db141446a544c034ed',
    REPLAY:'bbae64d972e86905f65c8fd1e5bb6efe145583a8df430f0548f9ef3032dc0d6d',
}
PUBLIC='8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
NATIVE='14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
MODES=('native-01','native-02','public-01')
ASSIGNMENT=re.compile(r'(ASSIGN\d+) VALUE=(-?\d+) OTHER=(-?\d+) COUNT=(\d+) ORDER=(\d+)')


def require(condition,label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def load_reference(read,folder,ref):
    path=folder+'/'+(ref.get('file') or ref['path'])
    raw=read(path)
    pin=ref['sha256']
    size=ref.get('bytes',ref.get('size'))
    require(digest(raw)==pin and (size is None or len(raw)==size),path)
    return {'path':path,'sha256':pin,'bytes':len(raw)},raw


def op_section(lines, start, size, markers):
    block=lines[start-1:start-1+size]
    require(len(block)==size and block[0].endswith(' BEFORE'),markers[0])
    prefix=markers[0].removesuffix('BEFORE')
    return ([row for row in block if row.startswith(prefix)],
            [row for row in block if row.startswith('EVENT ')])


def op_cases(read,index,prior):
    run_files={}
    lines={}
    for mode in MODES:
        run=index['runs'][mode]
        require(run['engine_sha256']==(PUBLIC if mode=='public-01' else NATIVE),mode)
        inputs={name:load_reference(read,OP,ref)[0] for name,ref in run['inputs'].items()}
        require({name:f['sha256'] for name,f in inputs.items()}==prior['fixture_sha256'],mode)
        output,raw=load_reference(read,OP,run['output'])
        if mode=='public-01':
            require(output['sha256']==prior['archived_output_sha256']['stdout'] and run['engine_exit_code']==prior['archived_returncode'],mode)
        lines[mode]=raw.decode('cp932' if mode=='public-01' else 'utf-16').splitlines()
        run_files[mode]={'inputs':inputs,'output':output}
    require(lines['native-01']==lines['native-02'],'Native repeat difference')
    rows={}
    for cid,case in index['cases'].items():
        require(prior['cases'][cid]['source_pointer']=='/cases/'+cid,cid)
        observations={}
        for mode in MODES:
            markers=case['selected_lines'][mode]
            helpers=case['helper_order'][mode]
            start=case['first_line_1_based'][mode]
            count=case['line_count'][mode]
            require(op_section(lines[mode],start,count,markers)==(markers,helpers),cid)
            observations[mode]={'lines':markers,'helper_order':helpers}
        historical=case['historical_verdict']
        require(historical==prior['cases'][cid]['historical_verdict'],cid)
        require((observations['native-01']==observations['public-01'])==(historical=='matched_scoped'),cid)
        rows[cid]={'historical_verdict':historical,'source_pointer':'/cases/'+cid,'observations':observations}
    return run_files,rows


def assignment_lines(raw,codec):
    values={}
    for line in raw.decode(codec).splitlines():
        match=ASSIGNMENT.fullmatch(line)
        if match:
            marker,value,other,count,order=match.groups()
            require(marker not in values,marker)
            values[marker]={'marker':marker,'value':int(value),'other':int(other),'count':int(count),'order':int(order)}
    require(len(values)==60,'Compound marker count')
    return values


def compound_cases(read,index,prior):
    run_files={}
    modes={}
    for row in index['modes']:
        mode=row['mode']
        assets={role:load_reference(read,COMPOUND,ref) for role,ref in row['assets'].items()}
        pin={name:assets[role][0]['sha256'] for name,role in
             [('ERB/SEARCHBOUND01.ERB','fixture'),('emuera.config','config')]}
        require(pin==prior['fixture_sha256'],mode)
        run_files[mode]={role:value[0] for role,value in assets.items()}
        run_files[mode]['receipt']=load_reference(read,COMPOUND,row['receipt'])[0]
        modes[mode]=assignment_lines(assets['history'][1],'utf-16')
        if mode=='py-verified-01':
            for kind in ('stdout','stderr'):
                require(assets[kind][0]['sha256']==prior['archived_output_sha256'][kind],kind)
            require(assignment_lines(assets['stdout'][1],'cp932')==modes[mode],mode)
    expected={row['marker']:row['observed'] for row in index['conditions']}
    require(len(expected)==60 and all(d==expected for d in modes.values()),'Compound observation differs')
    rows={}
    for i,case in enumerate(index['cases']):
        cid=case['case_id']
        markers=case['condition_markers']
        require(markers and case['verdict_recorded']==prior['cases'][cid]['historical_verdict'],cid)
        rows[cid]={'historical_verdict':case['verdict_recorded'],'source_pointer':f'/cases/{i}',
                   'observations':{mode:[d[marker] for marker in markers] for mode,d in modes.items()}}
    return run_files,rows


def verify(read,replay_engine=None):
    read=lru_cache(maxsize=None)(read)
    documents={}
    for name,expected in PINS.items():
        raw=read(name)
        require(digest(raw)==expected,name)
        documents[name]=json.loads(raw)
    saved=documents[REPLAY]
    require(saved['baseline_sha256']==PUBLIC,'Previous PyEmuera release')
    operators=saved['batches']['OPCONT268']
    compound=saved['batches']['compound_assignment']
    o_runs,o_cases=op_cases(read,documents[OP+'/index.json'],operators)
    c_runs,c_cases=compound_cases(read,documents[COMPOUND+'/records.json'],compound)
    evidence={
        'OPCONT268':{'source':OP+'/index.json','runs':o_runs,'cases':o_cases},
        'compound_assignment':{'source':COMPOUND+'/records.json','runs':c_runs,'cases':c_cases},
    }
    require(len(o_cases)==33 and len(c_cases)==10,'Case counts')
    if replay_engine:
        engine=replay_engine.resolve()
        require(digest(engine.read_bytes())==PUBLIC,'Expected published PyEmuera 3.0.0 SHA-256')
        for group,inputs in (
            ('OPCONT268',o_runs['public-01']['inputs']),
            ('compound_assignment',{'ERB/SEARCHBOUND01.ERB':c_runs['py-verified-01']['fixture'],
                                    'emuera.config':c_runs['py-verified-01']['config']}),
        ):
            old=saved['batches'][group]
            with TemporaryDirectory(prefix='operator-survey-replay-') as folder:
                game=Path(folder)
                (game/'CSV').mkdir()
                for target,ref in inputs.items():
                    dest=game/target
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(read(ref['path']))
                args=[str(engine) if token=='<pyz>' else token for token in old['args']]
                run=subprocess.run([sys.executable,*args],cwd=game,input=b'',capture_output=True,timeout=60)
                raw={'stdout':digest(run.stdout),'stderr':digest(run.stderr)}
                require(run.returncode==old['archived_returncode'] and raw==old['archived_output_sha256'],group)
                evidence[group]['replayed_public']={'engine_sha256':PUBLIC,'exit_code':run.returncode,'streams':raw}
        require(digest(engine.read_bytes())==PUBLIC,'Engine changed during replay')
    return evidence


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    config=parser.add_mutually_exclusive_group()
    config.add_argument('--root',type=Path)
    config.add_argument('--survey-zip',type=Path)
    parser.add_argument('--pyz',type=Path)
    args=parser.parse_args()
    try:
        if args.survey_zip:
            with ZipFile(args.survey_zip) as z:
                result=verify(z.read,args.pyz)
        else:
            root=(args.root or Path(__file__).resolve().parents[1]).resolve()
            def read(name):
                path=(root/name).resolve()
                require(path.is_relative_to(root),name)
                return path.read_bytes()
            result=verify(read,args.pyz)
    except (KeyError,ValueError,OSError,subprocess.TimeoutExpired) as e:
        parser.exit(1,f'{e}\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
