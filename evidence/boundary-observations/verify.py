"""Verify boundary observations and their links in an extracted survey."""

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

INDEX = 'evidence/boundary-observations/index.json'
REQUIREMENTS = 'evidence/694-target-trace-20261117/requirements/requirements.jsonl'
CONFIG_GETTER_REQUIREMENTS = ('REQ1549', 'REQ1554', 'REQ1559')


ENGINE_PINS = {
    'native': '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964',
    'public': '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35',
    'f034': 'f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5',
}


def verify_config_getters(read, requirements, assets):
    source = 'evidence/verified-grouped-graphics-bar/index.json'
    records = json.loads(read(source))['cases']
    for rid in CONFIG_GETTER_REQUIREMENTS:
        requirement = requirements[rid]
        name = requirement['typed_key']['name']
        witness, = requirement['scoped_witnesses']
        case_id = f'BARCONFIG194_expression_function_{name}'
        assert witness['case_id'] == case_id
        assert witness['record_pointer'] == f'/cases/{case_id}'
        assert witness['source_member'] == source and witness['record_sha256'] == assets[source]
        record = records[case_id]
        files = {}
        for ref in record['files']:
            location = ref['path']
            assert assets[location] == ref['sha256']
            files[ref['label']] = read(location)
        fixture = files['ERB/SEARCHBOUND01.ERB'].decode('utf-8-sig').splitlines()
        prefix = f'CFG_{name}_EXPR='
        assert fixture[witness['fixture_line'] - 1] == f'PRINTFORML {prefix}{{{name}()}}'
        assert f"{witness['configuration_key']}:{witness['value']}" in (
            files['emuera.config'].decode('cp932').splitlines())
        expected = [prefix + str(witness['value'])]
        for label in ('native-01 history', 'native-02 history', 'public history', 'public stdout'):
            encoding = 'cp932' if label.endswith('stdout') else 'utf-16'
            rows = files[label].decode(encoding).splitlines()
            assert [line for line in rows if line.startswith(prefix)] == expected, (rid, label)
        assert all(markers == expected for markers in record['observations'].values()), rid


def verify_character_save_replay(read, replay, assets, manifest):
    member = replay['source_member']
    assert member in assets
    record = json.loads(read(member))
    assert record['requirement'] == 'REQ1539' and record['run_id'] == replay['run_id']
    fixture_dir = member.rsplit('/', 1)[0]
    assert f'{fixture_dir}/probe.erb' in assets and f'{fixture_dir}/save.erb' in assets
    source = record['input_origin'].split('#', 1)[0]
    assert hashlib.sha256(read(source)).hexdigest() == manifest[source]['sha256']
    originals = json.loads(read(source))['cases']['CHARQUERY_CORRUPT_METHOD_20261116_FIND']['inputs']
    shared = {}
    for name, original in originals.items():
        if name == 'emuera.config' or name.startswith('csv/'):
            assert hashlib.sha256(read(original['path'])).hexdigest() == original['sha256'], name
            shared[name] = original['sha256']
    assert set(record['engines']) == set(ENGINE_PINS) == set(record['assets'])
    query = 'R1539_FIND=1|777|778|779|req1539_own|S1|S2|1'
    binary_magic = bytes.fromhex('894552410d0a1a0a')
    corrupt_markers = {}
    for engine, receipts in record['engines'].items():
        save = receipts['character_save']
        location = save['relative_path']
        phases = record['assets'][engine]
        assert set(phases) == {'generate', 'intact', 'corrupt'}
        for phase, files in phases.items():
            receipt = receipts[phase]
            assert receipt['engine_sha256'] == ENGINE_PINS[engine]
            assert all(path in assets for path in files.values())
            raw_files = {name: read(path) for name, path in files.items()}
            original_log = raw_files.get('emuera.log')
            if original_log is not None:
                assert hashlib.sha256(original_log).hexdigest() == receipt['output_log_sha256']
            if engine == 'native':
                assert receipt['process']['desktop_closed'] and not receipt['process']['input_sent']
                log = original_log.decode('utf-16')
            else:
                for stream in ('stdout', 'stderr'):
                    assert hashlib.sha256(raw_files[stream + '.bin']).hexdigest() == receipt['process'][stream + '_sha256']
                assert receipt['process']['exit_code'] == 0
                log = raw_files['stdout.bin'].decode('cp932')
            markers = [line for line in log.splitlines() if line.startswith('R1539_')]
            assert markers == receipt['markers']
            inputs = dict(shared)
            fixture = 'save.erb' if phase == 'generate' else 'probe.erb'
            inputs['ERB/MAIN.ERB'] = assets[f'{fixture_dir}/{fixture}']
            if phase == 'generate':
                assert markers == ['R1539_SAVED=0']
            else:
                data = raw_files[location]
                inputs[location] = hashlib.sha256(data).hexdigest()
                assert markers[:2] == [query, 'R1539_CONTINUED'] and markers[-1] == 'R1539_DONE'
                assert len(markers) == 4
                if phase == 'intact':
                    assert inputs[location] == save['sha256'] and len(data) == save['bytes']
                    assert data.startswith(binary_magic) and markers[2] == 'R1539_CHECK=0|req1539 metadata'
                else:
                    assert data == b'REQ1539 deliberate invalid header\r\n'
                    assert markers[2].startswith('R1539_CHECK=4|')
                    corrupt_markers[engine] = markers[2]
            assert inputs == receipt['inputs_sha256']
    assert corrupt_markers['native'] == corrupt_markers['f034']
    assert corrupt_markers['native'] != corrupt_markers['public']


    followup = replay['header_corruption']
    assert followup in assets
    modified = json.loads(read(followup))
    assert modified['requirement'] == 'REQ1539' and modified['run_id'] != record['run_id']
    assert set(modified['engines']) == set(ENGINE_PINS)
    for engine, row in modified['engines'].items():
        original = record['engines'][engine]
        assert row['intact_source'] == original['character_save']
        location = original['character_save']['relative_path']
        intact = read(record['assets'][engine]['intact'][location])
        paths = row['assets']
        assert all(path in assets for path in paths.values())
        corrupt = read(paths[location])
        assert corrupt == bytes((intact[0] ^ 0xff,)) + intact[1:]
        receipt = row['header_corrupt']
        assert receipt['engine_sha256'] == ENGINE_PINS[engine]
        expected_inputs = dict(original['intact']['inputs_sha256'])
        expected_inputs[location] = hashlib.sha256(corrupt).hexdigest()
        assert receipt['inputs_sha256'] == expected_inputs
        proc = receipt['process']
        if engine == 'native':
            assert proc['desktop_closed'] and not proc['input_sent']
            output = read(paths['emuera.log'])
            assert hashlib.sha256(output).hexdigest() == receipt['output_log_sha256']
            log = output.decode('utf-16')
        else:
            assert proc['exit_code'] == 0
            for stream in ('stdout', 'stderr'):
                assert hashlib.sha256(read(paths[stream + '.bin'])).hexdigest() == proc[stream + '_sha256']
            log = read(paths['stdout.bin']).decode('cp932')
        markers = [line for line in log.splitlines() if line.startswith('R1539_')]
        assert markers == receipt['markers'] == original['corrupt']['markers']


def verify_strlensu_replay(read, replays, assets, manifest):
    assert replays[0] == replays[1]
    replay = replays[0]
    member = replay['source_member']
    fixture_dir = member.rsplit('/', 1)[0]
    record = json.loads(read(member))
    assert record['run_id'] == replay['run_id'] and record['requirements'] == ['REQ1759', 'REQ2534']
    assert record['fixture_sha256'] == assets[f'{fixture_dir}/probe.erb']
    config = 'harness/fixtures/emuera.config'
    assert hashlib.sha256(read(config)).hexdigest() == record['config_sha256'] == manifest[config]['sha256']
    expected = [
        'SPACE_EXPR C=1 R0=701 R1=702 S=[KEEP] A=1',
        'SPACE_METHOD C=907 R0=1 R1=702 S=[KEEP] A=1',
        'SPACE_DONE',
    ]
    assert set(record['engines']) == set(ENGINE_PINS)
    for engine, result in record['engines'].items():
        assert result['engine_sha256'] == ENGINE_PINS[engine]
        raw = read(f"{fixture_dir}/{result['output']}")
        assert hashlib.sha256(raw).hexdigest() == result['output_sha256']
        assert [line for line in raw.decode(result['encoding']).splitlines() if line.startswith('SPACE_')] == expected
        assert result['markers'] == expected
        proc = result['process']
        if engine == 'native':
            assert proc['desktop_closed'] and not proc['input_sent']
        else:
            assert proc['exit_code'] == 0
            assert proc['stderr_sha256'] == assets[f'{fixture_dir}/{engine}/stderr.bin']
    verify_strlensu_length_conditions(read, record, manifest)
    current_member = replay['supplementary_current']
    assert current_member in assets
    current = json.loads(read(current_member))
    assert current['engine_sha256'] == ENGINE_PINS['f034'] and current['exit_code'] == 0
    assert current['encoding'] == 'cp932'
    assert set(current['streams']) == {'stdout.bin', 'stderr.bin', 'pyemuera-emuera.log'}
    for output in current['streams'].values():
        raw = read(output['path'])
        assert len(raw) == output['size']
        assert hashlib.sha256(raw).hexdigest() == output['sha256'] == manifest[output['path']]['sha256']
    current_lines = read(current['streams']['stdout.bin']['path']).decode(current['encoding']).splitlines()
    assert 'F276 ALL_DONE' in current_lines
    assert set(current['cases']) == {row['case_id'] for row in record['supplementary_character'].values()}
    for item in record['supplementary_character'].values():
        comparison = item['comparison']
        assert hashlib.sha256(read(comparison)).hexdigest() == item['sha256'] == manifest[comparison]['sha256']
        obs = json.loads(read(comparison))['observations']
        assert obs['historical_verdict'] == 'matched_scoped'
        assert current['options'] == obs['options'] and current['stdin_hex'] == obs['stdin_hex']
        def destinations(inputs):
            return {row['destination']: (row['sha256'], row['size']) for row in inputs}
        assert destinations(current['inputs']) == destinations(obs['inputs'])
        for source in obs['inputs']:
            raw = read(source['path'])
            assert len(raw) == source['size']
            assert hashlib.sha256(raw).hexdigest() == source['sha256'] == manifest[source['path']]['sha256']
        assert current['cases'][item['case_id']] == obs['comparison']
        before, after, done = obs['comparison']['native_markers']
        assert after == item['marker']
        selected = current_lines[current_lines.index(before):current_lines.index(done)]
        assert after in selected
        assert selected.count('F276 HELPER A=1') == obs['comparison']['selected_helper_calls']
        log = read(current['streams']['pyemuera-emuera.log']['path']).decode('utf-16').splitlines()
        assert all(marker in log for marker in (before, after, done, 'F276 ALL_DONE'))
        erb = next(row for row in obs['inputs'] if row['destination'].endswith('.ERB'))
        data = read(erb['path'])
        assert hashlib.sha256(data).hexdigest() == erb['sha256']
        assert b'RETURNF "\xf0\x9f\x98\x80"' in data
        for output in obs['archived_outputs']:
            raw = read(output['path'])
            assert hashlib.sha256(raw).hexdigest() == output['sha256']
            assert item['marker'] in raw.decode('utf-16').splitlines()
        for run in obs['runs'].values():
            output = run['streams']['stdout.bin']
            raw = read(output['path'])
            assert hashlib.sha256(raw).hexdigest() == output['sha256']
            assert item['marker'] in raw.decode('cp932').splitlines()



def verify_strlensu_length_conditions(read, record, manifest):
    def checked(path):
        raw = read(path)
        assert hashlib.sha256(raw).hexdigest() == manifest[path]['sha256']
        return raw

    source = record['source_semantics']
    html = checked(source['path']).decode('utf-8').splitlines()
    for key, expression in (('byte_length_line', 'LangManager.GetStrlenLang(str)'),
                            ('utf16_length_line', 'str.Length')):
        assert any(f'id="L{source[key]}"' in line and expression in line for line in html)
    for requirement, rows in record['length_conditions'].items():
        assert [row['condition'] for row in rows] == ['empty', 'mixed']
        for row in rows:
            fixture = checked(row['fixture']).decode('cp932').splitlines()
            invocation = fixture[row['line'] - 1]
            if requirement == 'REQ1759':
                assert 'STRLENSU(' in invocation
            else:
                assert invocation.startswith('STRLENSU ')
            assert {'native', 'public'} <= row['outputs'].keys()
            for stream in row['outputs'].values():
                assert row['marker'] in checked(stream['path']).decode(stream['encoding']).splitlines()
            if 'f034' in row['outputs']:
                receipt = json.loads(checked(row['replay']))
                assert receipt['requirements'] == [requirement]
                assert receipt['fixture_sha256'] == manifest[row['fixture']]['sha256']
                assert receipt['config_sha256'] == manifest['harness/fixtures/emuera.config']['sha256']
                assert set(receipt['engines']) == set(ENGINE_PINS) == set(row['outputs'])
                directory = row['replay'].rsplit('/', 1)[0]
                assert 'RETURNF "A' + chr(0x3042) + 'B"' in fixture
                for engine, result in receipt['engines'].items():
                    assert result['engine_sha256'] == ENGINE_PINS[engine]
                    stream = row['outputs'][engine]
                    assert stream['path'] == f"{directory}/{result['output']}"
                    assert result['output_sha256'] == manifest[stream['path']]['sha256']
                    assert stream['encoding'] == result['encoding']
                    assert result['markers'] == [row['marker'], 'MIXED_DONE']
                    assert 'MIXED_DONE' in checked(stream['path']).decode(stream['encoding']).splitlines()
                    process = result['process']
                    if engine == 'native':
                        assert process['desktop_closed'] and not process['input_sent']
                    else:
                        assert process['exit_code'] == 0
                        stderr = f'{directory}/{engine}/stderr.bin'
                        assert hashlib.sha256(checked(stderr)).hexdigest() == process['stderr_sha256']


def verify_engine_markers(read, record, folder, assets, prefix, expected):
    assert set(record['engines']) == set(ENGINE_PINS)
    for engine, replay in record['engines'].items():
        assert replay['engine_sha256'] == ENGINE_PINS[engine]
        output = f"{folder}/{replay['output']}"
        assert replay['output_sha256'] == assets[output]
        raw = read(output).decode(replay['encoding']).splitlines()
        assert [line for line in raw if line.startswith(prefix)] == replay['markers'] == expected
        process = replay['process']
        if engine == 'native':
            assert process['desktop_closed'] and not process['input_sent']
        else:
            assert process['exit_code'] == 0
            assert process['stderr_sha256'] == assets[f'{folder}/{engine}/stderr.bin']


def verify_case_conversion(read, requirements, assets):
    ids = ['REQ1799', 'REQ1804']
    replay = requirements[ids[0]]['supplemental_replay']
    assert replay == requirements[ids[1]]['supplemental_replay']
    member = replay['source_member']
    record = json.loads(read(member))
    assert record['requirements'] == ids and record['run_id'] == replay['run_id']
    folder = member.rsplit('/', 1)[0]
    fixture = f'{folder}/probe.erb'
    assert record['fixture_sha256'] == assets[fixture]
    assert record['config_sha256'] == hashlib.sha256(read('harness/fixtures/emuera.config')).hexdigest()
    lines = read(fixture).decode('cp932').splitlines()
    assert 'RETURNF "Az\u3042"' in lines
    source = record['source']
    source_lines = read(source['path']).decode('utf-8').splitlines()
    expected = []
    for name, value, operation in [('TOUPPER', 'AZ\u3042', 'ToUpper'), ('TOLOWER', 'az\u3042', 'ToLower')]:
        assert lines.count(f"ANSWER '= {name}(ZZKANA())") == 1
        assert any(f'id="L{source[name]}"' in line and f'str.{operation}()' in line for line in source_lines)
        expected.append(f'CASE_{name}_EXPR VALUE=[{value}] R0=701 R1=702 S=[KEEP] A=1')
    verify_engine_markers(read, record, folder, assets, 'CASE_', [*expected, 'CASE_DONE'])


def verify_escaping(read, requirements, assets):
    regex = requirements['REQ1849']['supplemental_replay']
    assert regex == requirements['REQ2624']['supplemental_replay']
    member = regex['source_member']
    record = json.loads(read(member))
    folder = member.rsplit('/', 1)[0]
    assert record['run_id'] == regex['run_id']
    assert record['requirements'] == ['REQ1849', 'REQ2624']
    assert record['fixture_sha256'] == assets[f'{folder}/probe.erb']
    assert hashlib.sha256(read('harness/fixtures/emuera.config')).hexdigest() == record['config_sha256']
    source, anchor = record['source'].split('#', 1)
    assert any(f'id="{anchor}"' in line and 'Regex.Escape(' in line
               for line in read(source).decode('utf-8').splitlines())
    expected = []
    for label, value in [('ANGLE', '<a>'), ('ENTITY', '&amp;&'), ('QUOTES', chr(34) + chr(39))]:
        expected.append(f'ESC_{label}_EXPR VALUE=[{value}] R0=701 R1=702 S=[KEEP] A=1')
        expected.append(f'ESC_{label}_CMD VALUE=[KEEP_ANSWER] R0=701 R1=702 S=[{value}] A=1')
    expected.append('ESC_DONE')
    verify_engine_markers(read, record, folder, assets, 'ESC_', expected)

    folder = 'evidence/display-data-html-batches-historical'
    source = f'{folder}/index.json'
    cases = json.loads(read(source))['cases']
    witnesses = {row['case_id']: row for row in requirements['REQ1904']['scoped_witnesses']}
    expected = {'01': 'abc 123', '03': '', '05': '&lt;a&gt;', '07': '&amp;amp;&amp;',
                '09': '\u65e5\u672c\u8a9e&quot;&apos;'}
    for number, value in expected.items():
        case = f'HTMLTEXT201_C201_{number}'
        assert witnesses[case]['source_member'] == source
        assert witnesses[case]['record_sha256'] == assets[source]
        row = cases[case]
        assert row['historical_verdict'] == witnesses[case]['historical_verdict']
        for input_file in row['inputs']:
            path = f"{folder}/{input_file['file']}"
            assert assets[path] == input_file['sha256']
        for channel, count in [('Emuera', 2), ('PyEmuera', 1)]:
            assert len(row['outputs'][channel]) == count
            for entry in row['outputs'][channel]:
                output = f"{folder}/{entry['file']}"
                assert assets[output] == entry['sha256']
                lines = read(output).decode('utf-16').splitlines()
                begin, end = lines.index(f'C201_{number}_BEGIN'), lines.index(f'C201_{number}_END')
                assert all(line in lines[begin + 1:end] for line in (
                    f'VALUE=[{value}]', 'EVAL A=1 B=1', 'STATE R0=701 R1=702 R2=703 C=704', 'S0=[S0]'))


def verify_frozen_slice(read, requirements, assets):
    source = 'evidence/slice-utf16-frozen/index.json'
    cases = json.loads(read(source))['cases']
    for rid, name, form in (
        ('REQ1764', 'SUBSTRING', 'EXPR'), ('REQ1769', 'SUBSTRINGU', 'EXPR'),
        ('REQ2539', 'SUBSTRING', 'METHOD'), ('REQ2544', 'SUBSTRINGU', 'METHOD'),
    ):
        for half in ('HIGH', 'LOW'):
            case = f'{name}_{form}_UTF16_{half}'
            entry = cases[case]
            witness, = (row for row in requirements[rid]['scoped_witnesses']
                        if row['case_id'] == case)
            assert witness['source_member'] == source and entry['requirement_id'] == rid
            assert entry['historical_verdict'] == witness['historical_verdict'] == 'matched_scoped'
            assert entry['typed_target'] == requirements[rid]['typed_key']
            assert not entry['native_natural_exit_observed'] and entry['public_exit_code'] == 0
            assert set(entry['observations']) == {'native-01', 'native-02', 'public-01'}
            assets_by_run = entry['original_files']
            assert len(assets_by_run) == 9
            input_pins = []
            start = 1 if half == 'HIGH' else 2
            after = (f'AFTER {case} COUNT=3 ORDER=123 INT=777 LEN=1 '
                     f'HIGH={int(half == "HIGH")} LOW={int(half == "LOW")} '
                     'REPLACEMENT=0 CTRL_A=1 CTRL_B=0')
            if form == 'EXPR':
                after += ' RS=[SENTINEL]'
            expected = ['Now Loading...', f'BEFORE {case}',
                        'ARG1 COUNT=1 ORDER=1 INT=777 STR=[SENTINEL]',
                        'ARG2 COUNT=2 ORDER=12 INT=777 STR=[SENTINEL]',
                        'ARG3 COUNT=3 ORDER=123 INT=777 STR=[SENTINEL]', after]
            for mode, markers in entry['observations'].items():
                def part(relative):
                    ref = assets_by_run[f'{case}/{mode}/{relative}']
                    assert assets[ref['path']] == ref['sha256']
                    return read(ref['path'])

                fixture = part('ERB/SLICE_RADIX.ERB')
                config = part('emuera.config')
                input_pins.append((fixture, config))
                lines = fixture.decode('utf-8-sig').splitlines()
                invocation = f'{name} ZZARG1(),ZZARG2(),ZZARG3()'
                if form == 'EXPR':
                    invocation = f"STR:0 '= {name}(ZZARG1(),ZZARG2(),ZZARG3())"
                assert lines[entry['call_line'] - 1] == invocation
                assert [line for line in lines if line.startswith('RETURNF ')] == [
                    'RETURNF "A\U0001f600B"', f'RETURNF {start}', 'RETURNF 1']
                native = mode.startswith('native-')
                stream, encoding = ('emuera.log', 'utf-16') if native else ('stdout.bin', 'cp932')
                raw = part(stream).decode(encoding).splitlines()
                selected = [line for line in raw
                            if line and not (line.startswith('\u203b') and 'emuera.log' in line)]
                if native:
                    assert len(selected) == 7 and selected[-2:] == entry['raw_native_fold'][mode]
                    selected = selected[:-2] + [''.join(selected[-2:])]
                assert selected == markers == expected
            assert len(set(input_pins)) == 1



def verify_setfont(read, requirement, assets, manifest):
    witness, = requirement['scoped_witnesses']
    source = witness['source_member']
    report = json.loads(read(source))
    assert assets[source] == witness['record_sha256']
    assert report['case_id'] == witness['case_id'] and report['requirement'] == 'REQ0704'
    assert report['requirement_text_sha256'] == requirement['original_text_sha256']
    assert report['historical_verdict'] == witness['historical_verdict']
    actual = {}
    for name, pin in report['archived_fixture_and_observation_pins'].items():
        assert assets[name] == pin
        actual[PurePosixPath(name).name] = read(name)
    assert set(actual) == {'SEARCHBOUND01.ERB', 'emuera.config', 'native.log', 'public.log'}
    assert b'SETFONT "zz_missing_font"' in actual['SEARCHBOUND01.ERB']
    assert actual['native.log'] == actual['public.log']
    expected = ['BEFORE', 'STORED=[zz_missing_font]', 'TEXT_RENDER_PROBE', 'AFTER']
    assert actual['native.log'].decode('utf-16').splitlines() == ['Now Loading...', *expected]
    assert report['both_saved_logs_markers'] == expected

    vendor = 'vendor/emuera/Emuera1824-v24-with-notices.zip'
    bundled = read(vendor)
    assert hashlib.sha256(bundled).hexdigest() == manifest[vendor]['sha256']
    with ZipFile(BytesIO(bundled)) as wrapper:
        inner = wrapper.read('Emuera1824+v24.zip')
    assert hashlib.sha256(inner).hexdigest() == report['native_v24_archive_sha256']
    source_contract = {
        'Process.ScriptProc.cs': (491, 'exm.Console.SetFont(str)'),
        'EmueraConsole.Print.cs': (60, 'userStyle.Fontname = fontname'),
        'Creator.Method.cs': (635, 'GlobalStatic.Console.StringStyle.Fontname'),
        'ConsoleStyledString.cs': (23, 'Config.GetFont(style.Fontname, style.FontStyle)'),
        'Config.cs': (200, 'new Font(fn, fontsize, style, GraphicsUnit.Pixel)'),
    }
    assert {PurePosixPath(name).name for name in report['source_members']} == source_contract.keys()
    with ZipFile(BytesIO(inner)) as files:
        for member, part in report['source_members'].items():
            raw = files.read(member)
            assert hashlib.sha256(raw).hexdigest() == part['sha256'], member
            line, fragment = source_contract[PurePosixPath(member).name]
            assert line in part['checked_lines']
            assert fragment.encode('ascii') in raw.splitlines()[line - 1]

    probe = report['platform_constructor_probe']
    assert probe['requested_name'] == probe['original_font_name'] == 'zz_missing_font'
    assert probe['matching_installed_family_count'] == 0
    assert probe['returned_name'] == 'Microsoft Sans Serif'
    assert (probe['size'], probe['unit'], probe['style']) == (18, 'Pixel', 'Regular')
    assert probe['clr'].startswith('4.0.') and probe['drawing_assembly'].startswith('System.Drawing, Version=4.0.0.0')


def verify(root):
    def read(member):
        path = PurePosixPath(member)
        if path.is_absolute() or '..' in path.parts or ':' in member or '\\' in member:
            raise ValueError(f'Unsafe member: {member}')
        target = root.joinpath(*path.parts)
        if not target.resolve().is_relative_to(root):
            raise ValueError(f'Member leaves the survey: {member}')
        return target.read_bytes()

    doc = json.loads(read(INDEX))
    assert doc['schema'] == 'emuera-scoped-boundary-observations/1'
    requirements = {r['requirement_id']: r for r in map(json.loads, read(REQUIREMENTS).splitlines())}
    cases = {r['case_id']: r for r in json.loads(read('results/survey.json'))['main_scenarios']}
    manifest = {r['path']: r for r in json.loads(read('manifests/public-file-set.json'))['files']}
    assets = doc['asset_sha256']
    for name, sha in assets.items():
        data = read(name)
        assert hashlib.sha256(data).hexdigest() == sha == manifest[name]['sha256'], name
        assert len(data) == manifest[name]['size'], name
    assert len(requirements) == 3359 and len(cases) == 2898
    assert len(doc['requirements']) == 116
    typed = 0
    for rid, row in doc['requirements'].items():
        key = row['typed_key']
        req = requirements[rid]
        assert key == req['typed_key'] and row['original_text_sha256'] == req['original_text_sha256']
        assert row['requirement'] == req['verification_requirement']
        for witness in row['scoped_witnesses']:
            case = cases[witness['case_id']]
            assert witness['scope'] and case['scenario_verdict'] == witness['historical_verdict']
            if witness['attribution'] == 'typed_case':
                assert key in case['targets'], (rid, witness['case_id'])
            else:
                assert rid == 'REQ2344' and witness['attribution'] == 'shared_fixture_selected_getter'
                assert witness['case_id'] == 'BARCONFIG194_method_command_matched_scoped'
            if 'source_member' in witness:
                assert witness['source_member'] in assets
        assert row['scoped_witnesses'], rid
        typed += any(w['attribution'] == 'typed_case' for w in row['scoped_witnesses'])
    assert typed == len(doc['requirements'])
    verify_config_getters(read, doc['requirements'], assets)
    verify_setfont(read, doc['requirements']['REQ0704'], assets, manifest)
    verify_character_save_replay(read, doc['requirements']['REQ1539']['supplemental_replay'], assets, manifest)
    verify_strlensu_replay(read, [doc['requirements'][rid]['supplemental_replay']
                                for rid in ('REQ1759', 'REQ2534')], assets, manifest)
    verify_escaping(read, doc['requirements'], assets)
    verify_case_conversion(read, doc['requirements'], assets)
    verify_frozen_slice(read, doc['requirements'], assets)
    return len(doc['requirements']), typed, len(assets)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    print('Boundary requirements / same typed target / assets:', *verify(args.root.resolve()))
