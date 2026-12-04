"""Verify the additional paired-run collection in place within the survey."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def digest(raw):
    return sha256(raw).hexdigest()


def blob(archive, ref):
    raw = archive.read('bytes/' + ref['sha256'])
    assert len(raw) == ref['bytes'] and digest(raw) == ref['sha256']
    return raw


def output_files(archive, result):
    files = dict(result['written'])
    manifest = '.pyemuera/logs/outputlog-manifest.json'
    if manifest in files:
        meta = json.loads(blob(archive, files.pop(manifest)))
        assert meta['schema'] == 'pyemuera-outputlog-order-1'
        for index, row in enumerate(meta['records']):
            name = row['file']
            assert re.fullmatch(r'output-\d{8}-\d{6}-\d{6}\.txt', name)
            assert files.pop('.pyemuera/logs/' + name) == {'sha256':row['sha256'], 'bytes':row['bytes']}
            row['file'] = str(index)
        files[manifest] = meta
    return files


def fixture_identity(r):
    dirs = {d.casefold() for d in r['empty_dirs']} | {'csv'}
    for name in r['files']:
        dirs.update(str(p).casefold() for p in PurePosixPath(name).parents if str(p)!='.')
    return {n.casefold():v['sha256'] for n,v in r['files'].items()}, dirs


def main():
    metadata = read(HERE/'summary.json')
    for name, field in [('executions.zip','archive_sha256'),('conditions.jsonl','conditions_sha256')]:
        assert digest((HERE/name).read_bytes()) == metadata[field]
    rows = [json.loads(line) for line in (HERE/'conditions.jsonl').read_bytes().splitlines()]
    assert len(rows) == len({r['key'] for r in rows}) == metadata['unique_conditions']
    counts = Counter(r['source'] for r in rows)
    assert counts == metadata['source_counts']
    assert sum(len(r['labels']) for r in rows) == metadata['source_declarations']
    summary = Counter(r['comparison'] for r in rows if r['source']!='main')
    assert summary == metadata['fresh_comparisons']
    assert (len(rows)-counts['main'])*2 == metadata['fresh_processes']
    tables = {tuple(label):r for r in rows for label in r['labels']}
    required = {'observer.py'}
    with ZipFile(HERE/'executions.zip') as own, ZipFile(HERE.parent/'executions.zip') as main_zip:
        previous = {r['run_key']:r for r in map(json.loads,main_zip.read('pairs.jsonl').splitlines())}
        recipes = json.loads(main_zip.read('recipes.json'))
        for r in rows:
            rec = r['recipe']
            for name, ref in rec['files'].items():
                if 'path' in ref:
                    path = (ROOT/ref['path']).resolve()
                    assert path.is_relative_to(ROOT) and digest(path.read_bytes()) == ref['sha256']
                    assert path.stat().st_size == ref['bytes']
                else:
                    blob(own,ref)
                    required.add('bytes/'+ref['sha256'])
            if 'python_observer' in rec:
                assert digest(own.read('observer.py')) == rec['python_observer']['sha256']
            if r['source']=='main':
                source = recipes[r['key']]
                assert fixture_identity(source)==fixture_identity(rec)
                assert source['stdin_hex']==rec['stdin_hex'] and not source.get('clock_control')
                assert [x for x in source['arguments'] if x!='.']==[x for x in rec['arguments'] if x!='.']
                assert ['-I','-B',*source['python_flags']]==rec['python_flags']
                results = previous[r['key']]['results']
                archive = main_zip
            else:
                results = r['results']
                archive = own
            assert set(results) == set(metadata['engines_sha256'])
            for side, result in results.items():
                for category in ('written','reports','streams'):
                    for ref in result.get(category,{}).values():
                        blob(archive,ref)
                        if archive is own:
                            required.add('bytes/'+ref['sha256'])
                if rec['mode']=='stream-matrix':
                    lines = blob(archive,result['streams']['stdout']).decode('utf8').splitlines()
                    reports = result['reports']
                    report = json.loads(blob(archive,reports['session.json']))
                    assert report['engine_version'] == side
                    assert {i['file']:i['sha256'] for i in report['sources']} == {n:v['sha256'] for n,v in rec['files'].items()}
                    expected = result['actual']
                    assert ('PROBE_COMPLETED' in lines)==expected['completed'] and result['exit']==expected['rc']
                    assert [[int(n) for n in line.split(',')[1:]] for line in lines if line.startswith('OBSERVED,')]==expected['values']
                    if expected['error']:
                        error = json.loads(blob(archive,reports['error.json']))['error']
                        assert all(error[k]==v for k,v in expected['error'].items())
                    else:
                        assert report['error'] is None
            left,right = results.values()
            assert left['streams']==right['streams'] and left['exit']==right['exit']
            if rec['mode']=='stream-matrix':
                assert left['actual']==right['actual']
            else:
                for n in ('termination','removed','directories'):
                    assert left[n]==right[n]
                assert left['termination']=='exit'
                if r['comparison']=='identical':
                    assert left['written']==right['written']
                else:
                    assert r['comparison']=='outputlog_timestamp_only' and left['written']!=right['written']
                    assert output_files(archive,left)==output_files(archive,right)
        assert required == set(own.namelist()) and len(required)==len(own.namelist())
        assert len(required)-1==metadata['archived_raw_objects']
    dated = 'charquery226-command-registration-20261201'
    for side in metadata['engines_sha256']:
        for name in ['probe','control']:
            obs=tables[(dated,name)]['readbacks'][0][side]
            assert obs['exit']==1 and any('E_NO_CSV' in s for s in obs['stderr'])
            obs=tables[(dated,name+'-empty-csv')]['readbacks'][0][side]
            assert obs['exit']==0 and obs['stdout'][-3:]==['D02=0|1226|-2226','S02=S0|S1|S2|S3','DONE226']
        registry=tables[(dated,'registry-11-lines')]['readbacks'][0][side]
        assert len(registry)==11 and all(s['command'] and not s['syntax'] for s in registry)
        for collection,label in [('convert-postfatal-followup-20261201','postfatal'),('unicode-result-preservation-20261201','sentinels')]:
            expected=read(ROOT/'evidence'/collection/'readback.json')
            obs=tables[(collection,label)]['readbacks'][0][side]
            if label=='postfatal':
                assert obs['diagnostic']['line']==11 and obs['diagnostic']['code']=='E_ARGUMENT'
                assert obs['values_after_error']==expected['candidate']
            else:
                markers=expected['observations']['candidate']
                assert len(markers)==9 and [s for s in obs['stdout'] if s in markers]==markers
    print(f"Verified {len(rows)} conditions, {metadata['fresh_processes']} fresh processes, "
          f"{counts['main']} main receipt references and {len(required)-1} SHA-256 objects.")


if __name__=='__main__':
    main()
