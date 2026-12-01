"""Verify links for case conditions and compared observations from an extracted survey archive."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile

ROOT = Path(sys.argv[1]).resolve(strict=True)
GROUP = 'evidence/case-condition-comparisons/'
assert __debug__


def read(path):
    name = PurePosixPath(path)
    assert not name.is_absolute() and '..' not in name.parts and '\\' not in path and ':' not in path
    resolved = (ROOT / name).resolve(strict=True)
    assert resolved.is_relative_to(ROOT)
    return resolved.read_bytes()


def digest(raw):
    return sha256(raw).hexdigest()


registry = {r['case_id']: r['scenario_verdict'] for r in json.loads(read('results/survey.json'))['main_scenarios']}
assert len(registry) == 2898
index = json.loads(read(GROUP + 'index.json'))
assert len(index['cases']) == 1158
checked = {}
for cid, row in index['cases'].items():
    assert row['historical_verdict'] == registry[cid]
    refs = row['files']
    assert len(refs) == len({ref['path'] for ref in refs})
    assert refs[0]['path'] == f'{GROUP}cases/{cid}.json'
    detail = json.loads(read(refs[0]['path']))
    if detail.get('review_kind') == 'selected_retained_or_followup_observations':
        pointers = [row['source_pointer'] for row in detail['observations']['observations']]
        assert len(refs) > 1 and pointers
        assert all(pointer.startswith('/') for pointer in pointers) and len(pointers) == len(set(pointers)), cid
    else:
        assert any(ref['path'].startswith(GROUP + 'streams/') for ref in refs)
        assert any(not ref['path'].startswith(GROUP) for ref in refs)
    assert detail['case_id'] == cid
    assert detail['observations']['historical_verdict'] == registry[cid]
    assert detail['survey_sha256'] == index['observation_survey_sha256']
    for ref in refs:
        path = ref['path']
        if path not in checked:
            raw = read(path)
            checked[path] = (digest(raw), len(raw))
        assert checked[path] == (ref['sha256'], ref['bytes']), path
def verify_direct_begin(cases):
    for event in ('train', 'shop'):
        cid = 'BEGIN209_direct_' + event
        detail_path = cases[cid]['files'][0]['path']
        detail = json.loads(read(detail_path))['observations']
        expected_states = {'public': 'STATE A=71 STYLE=0 R=0',
                           'candidate': 'STATE A=71 STYLE=0 R=701'}
        native_state = expected_states['candidate']
        for ref in detail['archived_outputs']['Emuera']:
            if ref['path'].endswith('/emuera.log'):
                log = read(ref['path']).decode('utf-16').splitlines()
                assert [line for line in log if line.startswith('STATE ')] == [native_state], cid
        for variant, expected in expected_states.items():
            refs = detail['runs'][variant]['streams']
            selected = detail['comparison'][variant]['selected']
            assert [line for line in selected if line.startswith('STATE ')] == [expected], cid
            for stream, codec in (('stdout.bin', 'cp932'), ('pyemuera-emuera.log', 'utf-16')):
                log = read(refs[stream]['path']).decode(codec).splitlines()
                assert [line for line in log if line.startswith('STATE ')] == [expected], cid
            assert 'EVENT' + event.upper() in selected and 'DONE' in selected, cid
        preview = json.loads(cases[cid]['preview'].split('\n\n', 1)[1])
        assert preview['comparison'] == detail['comparison'], cid


def verify_twaitzero_control(cases):
    cid = 'TWAITZERO01'
    collection = 'evidence/twaitzero-observation-20261117/'
    path = collection + 'controlled-evidence.zip'
    panel = json.loads(read(cases[cid]['files'][0]['path']))['observations']
    control, = [entry for entry in panel['observations'] if entry.get('observation_archive') == path]
    assert control['source_pointer'] == '/runs' and control['source_member'] == 'comparison.json'
    assert any(ref['path'] == path for ref in cases[cid]['files'])
    with ZipFile(BytesIO(read(path))) as archive:
        receipt = json.loads(archive.read(control['source_member']))
        pins = receipt['member_sha256']
        members = [f'native/flag-{flag}/{name}' for flag in (0, 1)
                   for name in ('ERB/TWAIT.ERB', 'emuera.config', 'emuera.log')]
        members += [f'{version}/flag-{flag}/{stream}.bin' for flag in (0, 1)
                    for version in ('public-3.0.0', 'candidate-5ab5') for stream in ('stdout', 'stderr')]
        assert sorted(archive.namelist()) == sorted([*members, 'comparison.json']) and set(pins) == set(members)
        assert all(digest(archive.read(name)) == pins[name] for name in members)
        assert receipt['historical_case_id'] == cid
        original = read(collection + 'fixture/ERB/TWAITZERO01.ERB')
        config = read(collection + 'fixture/emuera.config')
        assert digest(original) == receipt['original_fixture_sha256']
        assert digest(config) == receipt['emuera_config_sha256']
        markers = ('BEFORE_TWAIT', 'AFTER_TWAIT')
        assert control['value']['scope'] == receipt['scope']
        fixtures = []
        for flag in (0, 1):
            prefix = f'native/flag-{flag}/'
            run = receipt['runs'][str(flag)]
            expected = list(markers[:2 - flag])
            fixture = archive.read(prefix + 'ERB/TWAIT.ERB')
            statements = fixture.decode('utf-8-sig').splitlines()
            assert statements[3] == f'TWAIT 0, {flag}'
            fixtures.append(statements[:3] + statements[4:])
            log = archive.read(prefix + 'emuera.log')
            assert archive.read(prefix + 'emuera.config') == config
            assert digest(fixture) == run['fixture_sha256'] and digest(log) == run['log_sha256']
            assert run['input_sent'] and run['bounded_observation_seconds'] >= 5
            assert run['outcome'] == 'forced_termination' and run['exit_code'] is None and run['desktop_closed']
            assert [line for line in log.decode('utf-16').splitlines() if line in markers] == expected
            assert expected == run['markers'] == control['value']['native_markers'][str(flag)]
            for version in ('public-3.0.0', 'candidate-5ab5'):
                mode = f'{version}/flag-{flag}'
                cli = receipt['cli_runs'][mode]
                stdout = archive.read(mode + '/stdout.bin').decode('cp932').splitlines()
                stderr = archive.read(mode + '/stderr.bin').decode('cp932').splitlines()
                selected = [line.removeprefix('> ') for line in stdout]
                assert cli['exit_code'] == flag and cli['stdin_hex'] == '0d0a'
                assert [line for line in selected if line in markers] == expected
                assert any(line.startswith('ERB/TWAIT.ERB:4: E_UNSUPPORTED:') for line in stderr) == bool(flag)
        assert fixtures[0] == fixtures[1]


verify_direct_begin(index['cases'])
verify_twaitzero_control(index['cases'])
print(f'{len(index["cases"])} observations with {len(checked)} distinct verified evidence files')
