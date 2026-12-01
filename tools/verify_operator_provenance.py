"""Check the 43 corrected observers directly from the pinned survey ZIP."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile


def verify(archive):
    with ZipFile(archive) as source:
        def load(path):
            return json.loads(source.read(path))

        def checked(path, expected):
            raw = source.read(path)
            if sha256(raw).hexdigest() != expected:
                raise ValueError(f'Changed evidence: {path}')
            return raw

        module = {'__file__': str(Path.cwd() / 'tools/verify_operator_followups.py')}
        script = 'tools/verify_operator_followups.py'
        raw = checked(script, 'df839e7ba5a3ef921e1eeadfd27fbaa49070c1f6b4dd3e07fa599abbb692a6bf')
        exec(compile(raw, script, 'exec'), module)
        module.update(load=load, checked=checked)
        registry = {r['case_id']: r['scenario_verdict'] for r in load('results/survey.json')['main_scenarios']}
        related = load('results/related-case-observations.json')
        name = 'evidence/opcont262-followup/index.json'
        continuous = load(name)
        isolated = load('evidence/opretry267-historical/index.json')
        audited = {r['case_id']: r for r in map(json.loads, gzip.decompress(
            source.read('results/case-audit-public.jsonl.gz')).splitlines())
                   if r['case_id'].startswith(('OPCONT262_', 'OPCONT268_', 'OPISOLATED263_', 'OPRETRY267_'))}
        cases = module['continuous'](registry) | module['isolated'](registry)
        assert len(cases) == 43 and len({row['followup'] for row in cases.values()}) == 43
        assert set(cases) == {name for name in related if name.startswith(('OPCONT262_', 'OPISOLATED263_'))}

        def input_refs(row):
            return {(r['path'], r['sha256']) for item in ('config_files', 'fixtures')
                    for r in row['inputs'][item]}

        for old, row in cases.items():
            successor = row['followup']
            link = related[old]
            assert link['cases'] == [successor]
            checked(link['source'], link['source_sha256'])
            earlier, later = audited[old], audited[successor]
            assert earlier['verdict'] == row['original_verdict'] in {'blocked', 'unverified'}
            assert later['verdict'] == row['followup_verdict']
            assert not any(group['files'] for group in earlier['outputs'].values())
            assert all(group['files'] for group in later['outputs'].values())
            for group in later['outputs'].values():
                for ref in group['files']:
                    checked(ref['path'], ref['sha256'])
            if old.startswith('OPCONT262_'):
                inputs = continuous['inputs_by_run']
                old_refs = {(r['original_path'], r['original_sha256']) for group in inputs.values()
                            for r in group.values()}
                new_refs = {(r['followup_path'], r['followup_sha256']) for group in inputs.values()
                            for r in group.values()}
                changes = continuous['observer_changes']
            else:
                entry = isolated['cases'][successor]
                old_refs = {(r['path'], r['sha256']) for r in entry['original_inputs'].values()}
                new_refs = {(r['path'], r['sha256']) for r in entry['inputs'].values()}
                changes = entry['observer_changes']
            assert old_refs == input_refs(earlier) and new_refs <= input_refs(later), old
            row.update(
                original_input=[{'path': path, 'sha256': digest} for path, digest in sorted(old_refs)],
                followup_input=[{'path': path, 'sha256': digest} for path, digest in sorted(new_refs)],
                observer_changed_lines=[change['line'] for change in changes],
                other_followup_input_references=len(input_refs(later) - new_refs),
                original_recorded_output_sides=0,
                historical_verdict_transferred=False,
            )
    return cases


if __name__ == '__main__':
    archive, output = map(Path, sys.argv[1:])
    report = {
        'survey_sha256': sha256(archive.read_bytes()).hexdigest(),
        'scope': 'Saved observer outputs checked against original inputs and case audit rows',
        'cases': verify(archive),
    }
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
