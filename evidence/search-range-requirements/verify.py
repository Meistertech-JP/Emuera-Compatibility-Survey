"""Bind selected search/range requirement results to the shipped ERB and recorded streams."""

import argparse
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile


CASES = {
    'REQ1718': 'ARRAYSEARCHINVOKE_FINDELEMENTEXPR',
    'REQ1733': 'ARRAYRANGEINVOKE_INRANGEARRAYEXPR',
    'REQ2428': 'ARRAYSEARCHINVOKE_MATCHCMD',
    'REQ2493': 'ARRAYSEARCHINVOKE_FINDELEMENTCMD',
    'REQ2498': 'ARRAYSEARCHINVOKE_FINDLASTELEMENTCMD',
    'REQ2508': 'ARRAYRANGEINVOKE_INRANGEARRAYCMD',
    'REQ2548': 'STRINGINVOKE_STRFINDCMD',
    'REQ2553': 'STRINGINVOKE_STRFINDUCMD',
}
PREFIX = 'evidence/search-range-requirements/'
CASE_PREFIX = 'evidence/case-condition-comparisons/cases/'
REQUIREMENT = ('Read selected return, relevant mutation, helper count and post-target '
               'continuation; statement form must read correct RESULT/RESULTS.')
PUBLIC_PYZ = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
CANDIDATE_PYZ = 'c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff'


def lines(raw):
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        return raw.decode('utf-16').splitlines()
    try:
        return raw.decode('utf-8-sig').splitlines()
    except UnicodeDecodeError:
        return raw.decode('cp932').splitlines()


def observations(archive):
    manifest = {row['path']: row for row in json.loads(
        archive.read('manifests/public-file-set.json'))['files']}
    requirements = {row['requirement_id']: row for row in map(json.loads, archive.read(
        'evidence/694-target-trace-20261117/requirements/requirements.jsonl').splitlines())}
    catalog = {row['case_id']: row for row in json.loads(
        archive.read('results/survey.json'))['main_scenarios']}
    assets = {}

    def read(ref):
        path = ref['path']
        raw = archive.read(path)
        digest = hashlib.sha256(raw).hexdigest()
        assert manifest[path]['sha256'] == ref.get('sha256', digest) == digest, path
        assert manifest[path]['size'] == ref.get('size', len(raw)) == len(raw), path
        assets[path] = digest
        return raw

    result = {}
    for rid, cid in CASES.items():
        requirement = requirements[rid]
        typed = requirement['typed_key']
        assert requirement['verification_requirement'] == REQUIREMENT, rid
        assert typed in catalog[cid]['targets'], (cid, typed)
        record = CASE_PREFIX + cid + '.json'
        panel = json.loads(read({'path': record}))
        assert panel['case_id'] == cid
        assert panel['engines'] == {'public': PUBLIC_PYZ, 'candidate': CANDIDATE_PYZ}
        saved = panel['observations']
        assert saved['historical_verdict'] == catalog[cid]['scenario_verdict']
        inputs = saved.get('inputs') or list(saved['archived_inputs'].values())
        fixtures = [(ref['path'], read(ref)) for ref in inputs]
        (fixture_path, fixture_raw), = [(p, b) for p, b in fixtures if p.upper().endswith('.ERB')]
        erb = lines(fixture_raw)
        outputs = saved['archived_outputs']
        native_refs = outputs['Emuera'] if 'Emuera' in outputs else [outputs['native.log']]
        native_runs = [read(ref) for ref in native_refs]
        assert all(raw == native_runs[0] for raw in native_runs)
        native = lines(native_runs[0])
        expected_selected = saved.get('native') or saved.get('native_lines')
        if expected_selected is None:
            expected_selected = saved['comparison']['candidate']['selected']
        expected_count = 8 if cid.startswith('ARRAYRANGE') else 6
        assert len(expected_selected) == expected_count, cid
        output_lines = {'native': native}
        run_metadata = {}
        for key in ('public', 'candidate'):
            run = saved['runs'][key]
            assert run['exit_code'] == 0, (cid, key)
            stdout = run['streams']['stdout.bin']
            stderr = run['streams']['stderr.bin']
            output_lines[key] = lines(read(stdout))
            read(stderr)
            run_metadata[key] = {'exit_code': run['exit_code'], 'stdout': stdout, 'stderr': stderr}
        assert all(output.count('DONE') == 1 for output in output_lines.values()), cid
        conditions = []
        for expected in expected_selected:
            marker = expected.split()[0]
            (index, print_line), = [
                (i, line) for i, line in enumerate(erb)
                if line.startswith(f'PRINTFORML {marker} ')
            ]
            call = erb[index - 1]
            name = typed['name']
            call_pattern = rf'^RESULT\s*=\s*{name}\(' if cid.endswith('EXPR') else rf'^{name}\s+'
            assert re.search(call_pattern, call), (cid, call)
            assert 'INT={RESULT} STR=[%RESULTS%] COUNT={A} ORDER={B}' in print_line, print_line
            observed = {}
            for key, output in output_lines.items():
                (position, line), = [
                    (i, line) for i, line in enumerate(output) if line.startswith(marker + ' ')
                ]
                assert position < output.index('DONE'), (cid, marker, key)
                observed[key] = line
            assert observed['native'] == expected == observed['candidate'], (cid, marker)
            conditions.append({'marker': marker, 'fixture_line': index, 'call': call, **observed})
        result[rid] = {
            'case_id': cid, 'case_record': record, 'typed_key': typed,
            'original_text_sha256': requirement['original_text_sha256'],
            'historical_verdict': saved['historical_verdict'], 'fixture': fixture_path,
            'inputs': inputs, 'native_logs': native_refs, 'cli_runs': run_metadata,
            'conditions': conditions, 'continuation_marker': 'DONE',
        }
    return {'requirements': result, 'asset_sha256': assets,
            'engine_sha256': {'public': PUBLIC_PYZ, 'candidate': CANDIDATE_PYZ}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey_zip', type=Path)
    parser.add_argument('--write', type=Path)
    args = parser.parse_args()
    with ZipFile(args.survey_zip) as archive:
        result = observations(archive)
        if args.write:
            args.write.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                  encoding='utf-8')
        else:
            assert json.loads(archive.read(PREFIX + 'observations.json')) == result
            cards = json.loads(archive.read('reference/requirement-observations.json'))['requirements']
            for rid, item in result['requirements'].items():
                assert cards[rid]['groups'] == groups(item), rid
    rows = [row for item in result['requirements'].values() for row in item['conditions']]
    print(json.dumps({'requirements': len(result['requirements']), 'conditions': len(rows),
                      'assets': len(result['asset_sha256']),
                      'public_differences': sum(row['public'] != row['native'] for row in rows)}))


def groups(item):
    return [{'case': item['case_id'], 'runs': [
        {'engine': label, 'lines': [row[key] for row in item['conditions']] +
                                  [item['continuation_marker']]}
        for key, label in (('native', 'Emuera1824+v24'), ('public', 'PyEmuera 3.0.0'),
                           ('candidate', 'PyEmuera 3.1.0.dev1 (c038)'))
    ]}]


if __name__ == '__main__':
    main()
