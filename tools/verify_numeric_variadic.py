"""Verify and replay the retained NUMLEX05 and VARIADIC261 normal-value batches."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

RELEASED = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
INDEXES = {
    'numeric': ('evidence/numeric-lexical-originals-20261125/manifest.json',
                'ff2b379aff61b3065e0fe05db6a95830e5d806afb1de3ba35fa410a87949e2ae'),
    'variadic': ('evidence/variadic261-originals-20261113/case-index.json',
                 'b57ef59e8e7efb7d46d7857c4be1e06620d89c35b730cae4e0175848c650e939'),
}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def prepare(load, group):
    index, pin = INDEXES[group]
    rows = json.loads(load(index,pin))
    if group == 'variadic':
        rows = {cid: row for cid,row in rows.items() if row['shared_marker_scope']}
    require(len(rows) == (17 if group == 'numeric' else 12), group)
    first = next(iter(rows.values()))
    file_roles = {'original_settings':'emuera.config','original_header':'ERB/ZZ261.ERH',
                  'original_erb':'ERB/SEARCHBOUND01.ERB' if group=='numeric' else 'ERB/ZZ261.ERB'}
    prepared = {file_roles[f['role']]:load(f['path'],f['sha256']) for f in first['fixture_and_settings']}
    require(len(prepared) == (2 if group == 'numeric' else 3),group)
    output = {f['engine']:load(f['path'],f['sha256']).decode(f.get('encoding','utf-16'))
              for f in first['outputs']}
    require(set(output)=={'Emuera','PyEmuera'},group)
    for row in rows.values():
        require(row['fixture_and_settings']==first['fixture_and_settings'] and row['outputs']==first['outputs'],
                'Batch file attribution differs')
    return rows,prepared,output


def observations(rows, text, group):
    lines = text.splitlines()
    result = {}
    for cid,row in rows.items():
        if group == 'numeric':
            prefix = row['marker_prefix']
            selected = [line for line in lines if line.startswith(prefix)]
            require(len(selected)==8 and selected[0]==prefix+'BEGIN' and selected[-1]==prefix+'END',cid)
            fields = {}
            for line in selected[1:-1]:
                name,sep,value = line.removeprefix(prefix+'OBS_').partition('=[')
                require(line.startswith(prefix+'OBS_') and sep and value.endswith(']') and name not in fields,cid)
                fields[name] = value[:-1]
            result[cid] = fields
        else:
            prefix = cid.split('_')[-1]+'_'
            selected = [line for line in lines if line.startswith(prefix)]
            require(selected and selected[0] == prefix+'BEFORE',cid)
            result[cid] = selected
    return result


def evidence_checks(rows, output, group):
    native = observations(rows,output['Emuera'],group)
    public = observations(rows,output['PyEmuera'],group)
    for cid,row in rows.items():
        if group == 'numeric':
            require(native[cid]==row['native'] and public[cid]==row['pyemuera'],cid)
        else:
            expected = row['observation']
            require(row['historical_verdict']=='matched_scoped' and expected['status']=='MATCH_SAFE',cid)
            before = cid.split('_')[-1]+'_BEFORE'
            require(native[cid]==public[cid]==[before,*expected['expected_helpers'],expected['expected_after']],cid)
    return native,public


def execute(pyz, inputs):
    with TemporaryDirectory(prefix='survey-replay-') as tmp:
        game = Path(tmp)
        (game/'CSV').mkdir()
        for name,raw in inputs.items():
            path = game/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        run = subprocess.run([sys.executable,'-X','utf8',str(pyz),'.','--debug'],
                             input=b'',cwd=game,capture_output=True,timeout=60)
        require(run.returncode==0,'Engine did not complete the batch')
        return run.stdout,run.stderr


def verify(read, pyz=None, engine_pin=RELEASED, compare_to='saved'):
    @lru_cache(maxsize=None)
    def load(name,pin):
        raw=read(name)
        require(digest(raw)==pin,name)
        return raw

    if pyz:
        pyz=pyz.resolve()
        require(digest(pyz.read_bytes())==engine_pin,'Engine SHA-256 mismatch')
    batches={}
    for group in INDEXES:
        rows,inputs,saved=prepare(load,group)
        native,old=evidence_checks(rows,saved,group)
        batch={'input_sha256':{name:digest(raw) for name,raw in inputs.items()},'cases':{}}
        observed=None
        if pyz:
            stdout,stderr=execute(pyz,inputs)
            observed=observations(rows,stdout.decode('utf-8'),group)
            batch['replay']={'returncode':0,'stdout_sha256':digest(stdout),'stderr_sha256':digest(stderr)}
        for cid in rows:
            case={'native':native[cid],'historical_pyemuera':old[cid],'historical_match':native[cid]==old[cid]}
            if observed is not None:
                case.update(replay=observed[cid],replay_matches_saved=observed[cid]==old[cid],
                            replay_matches_native=observed[cid]==native[cid])
            batch['cases'][cid]=case
        batches[group]=batch
    case_total=sum(len(row['cases']) for row in batches.values())
    require(case_total==29,'Unexpected case total')
    if not pyz:
        ok=True
    else:
        key='replay_matches_saved' if compare_to=='saved' else 'replay_matches_native'
        ok=all(case[key] for batch in batches.values() for case in batch['cases'].values())
        require(digest(pyz.read_bytes())==engine_pin,'Engine changed during run')
    return {'engine_sha256':engine_pin if pyz else None,'total':case_total,'status':'PASS' if ok else 'FAIL',
            'comparison':compare_to if pyz else 'saved_native_and_pyemuera','batches':batches}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    paths=parser.add_mutually_exclusive_group()
    paths.add_argument('--root',type=Path)
    paths.add_argument('--survey-zip',type=Path)
    parser.add_argument('--pyz',type=Path)
    parser.add_argument('--engine-sha256',default=RELEASED)
    parser.add_argument('--compare-to',choices=['saved','native'],default='saved')
    a=parser.parse_args()
    try:
        if a.survey_zip:
            with ZipFile(a.survey_zip) as z:
                record=verify(z.read,a.pyz,a.engine_sha256,a.compare_to)
        else:
            root=(a.root or Path(__file__).resolve().parents[1]).resolve()
            def read(path):
                full=(root/path).resolve()
                require(full.is_relative_to(root),path)
                return full.read_bytes()
            record=verify(read,a.pyz,a.engine_sha256,a.compare_to)
    except (KeyError,OSError,ValueError,subprocess.TimeoutExpired) as e:
        parser.exit(1,f'{e}\n')
    print(json.dumps(record,ensure_ascii=False,indent=2))
    return record['status']!='PASS'


if __name__=='__main__':
    raise SystemExit(main())
