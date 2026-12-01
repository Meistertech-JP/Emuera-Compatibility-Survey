"""Verify the retained Native and historical CLI observations for named conditions."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path, PurePosixPath
import json
from zipfile import ZipFile

GROUP = 'evidence/priority-multi-condition-inputs-176'


def digest(raw):
    return sha256(raw).hexdigest()


def verify_member(archive, member, checksum):
    path = PurePosixPath(member)
    if path.is_absolute() or not path.parts or '..' in path.parts or ':' in member or '\\' in member:
        raise ValueError(f'Invalid archive-relative path: {member}')
    raw = archive.read(member)
    if digest(raw) != checksum:
        raise ValueError(f'File SHA-256 differs: {member}')
    return raw


def verify(actual, expected):
    if actual != expected:
        raise ValueError(f'Observation mismatch: {actual!r}, expected {expected!r}')


def original_references(value, role=()):
    if isinstance(value, dict):
        if 'member' in value and 'sha256' in value:
            yield role, (value['member'], value['sha256'])
        else:
            for field, child in value.items():
                yield from original_references(child, (*role, field))
    elif isinstance(value, list):
        for field, child in enumerate(value):
            yield from original_references(child, (*role, field))


def verify_associations(condition, refs):
    expected = {(engine, role): pin for engine, run in condition['runs'].items()
                for role, pin in original_references(run)}
    actual = {(ref['engine'], tuple(ref['role'])): (ref['original_member'], ref['sha256'])
              for ref in refs}
    if len(actual) != len(refs) or actual != expected:
        raise ValueError(f'Original engine and role association differs: {condition["id"]}')


def observations(archive, refs, side, names):
    matches = []
    for ref in refs:
        if (ref['engine'] != side or ref['role'][0] != 'observations'
                or not ref['public_member'] or PurePosixPath(ref['original_member']).name not in names):
            continue
        raw = verify_member(archive, ref['public_member'], ref['sha256'])
        encoding = 'utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'cp932'
        matches.append(raw.decode(encoding).splitlines())
    if not matches:
        raise ValueError(f'No associated observations: {side}, {names}')
    for repeat in matches[1:]:
        verify(repeat, matches[0])
    return matches[0]


def prefixed(lines, prefixes):
    return [line for line in lines if line.startswith(prefixes)]


def global_values(lines):
    pairs = [line.split('=', 1) for line in prefixed(lines, 'CORRUPT_') if '=' in line]
    values = dict(pairs)
    verify(len(pairs), len(values))
    verify(len(values), 10)
    verify(lines[-1], 'CORRUPT_LOAD_CONTINUED')
    return values


def verify_condition(archive, refs, record):
    case = record['case_id']
    expected = record['compared']
    native = observations(archive, refs, 'Emuera', {'emuera.log'})
    if case.startswith('LOADGLOBAL_'):
        cli = observations(archive, refs, 'PyEmuera', {'emuera.log'})
        a, b = global_values(native), global_values(cli)
        verify(a.keys(), b.keys())
        verify(a['CORRUPT_RESULT'], '0')
        verify({key: [value, b[key]] for key, value in a.items() if value != b[key]},
               expected['changed_values'])
    elif case.startswith('LOADCHARA_'):
        cli = observations(archive, refs, 'PyEmuera', {'verified.stdout.bin'})
        prefixes = ('BEFORE=', 'AFTER=', 'DONE_LOADCHARA')
        verify(prefixed(native, prefixes), expected['native_markers'])
        verify(prefixed(cli, prefixes), expected['public_markers'])
        if stop := expected['native_stop_line']:
            verify(prefixed(native, 'SEARCHBOUND01.ERBの'),
                   [f'SEARCHBOUND01.ERBの{stop}行目で予期しないエラーが発生しました:Emuera1824+v24'])
            verify(prefixed(native, 'MinorShift.Emuera.Sub.FileEE:'),
                   ['MinorShift.Emuera.Sub.FileEE:ファイルデータ型異常'])
    elif case.startswith('VARSIZE_'):
        cli = observations(archive, refs, 'PyEmuera', {'verified.stdout.bin'})
        markers = expected['markers']
        verify(prefixed(native, ('BEFORE_', 'AFTER_')), markers)
        verify(prefixed(cli, ('BEFORE_', 'AFTER_')), markers)
        if stop := expected.get('both_stop_line'):
            verify(prefixed(native, 'SEARCHBOUND01.ERBの'),
                   [f'SEARCHBOUND01.ERBの{stop}行目でエラーが発生しました:Emuera1824+v24'])
            verify(prefixed(native, 'エラー内容：'),
                   ['エラー内容：VARSIZE命令:第１引数に配列でない変数を指定することはできません'])
            error = observations(archive, refs, 'PyEmuera', {'verified.stderr.bin'})
            verify(error[0], f'ERB/SEARCHBOUND01.ERB:{stop}: E_VARIABLE: Unknown variable RAND')
    else:
        raise ValueError(f'Unsupported case: {case}')


def verify_setcolor_launches(archive, condition_filter=None):
    report = json.loads(archive.read(f'{GROUP}/setcolor-original-launches.json'))
    historical = json.loads(archive.read(f'{GROUP}/index.json'))['cases'][report['case_id']]
    verify(report['historical_verdict'], historical['historical_verdict'])
    verify(report['engines'], {
        'native_exe_sha256': '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964',
        'public_pyz_sha256': '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35',
    })
    verify(report['source_members']['COMPARISON.json']['sha256'], historical['comparison']['sha256'])
    conditions = {row['id']: row['runs'] for row in historical['conditions']}
    verify(report['cases'].keys(), conditions.keys())
    verify(len(conditions), 15)
    verify(len(report['source_members']), 47)

    checked = []
    for name, row in report['cases'].items():
        if condition_filter and name != condition_filter:
            continue
        native, cli = (conditions[name][engine] for engine in ('Emuera', 'PyEmuera'))
        verify(row['native_probe'], report['source_members'][f'{name}/native/probe.json'])
        verify(row['native_exit_observed'], False)
        verify(row['inputs'], native['inputs'])
        for filename, ref in row['inputs'].items():
            verify(cli['inputs'][filename]['sha256'], ref['sha256'])
            verify_member(archive, ref['public_member'], ref['sha256'])
        verify([row['native_log']], native['observations'])
        native_log = row['native_log']
        observed = verify_member(archive, native_log['public_member'], native_log['sha256'])
        verify(observed.decode('utf-16').splitlines(), row['native_selected_lines'])
        expected_streams = {PurePosixPath(ref['member']).name: ref['sha256'] for ref in cli['observations']}
        verify(row['public_streams'].keys(), expected_streams.keys())
        for filename, ref in row['public_streams'].items():
            actual = verify_member(archive, ref['path'], expected_streams[filename])
            verify(ref['sha256'], expected_streams[filename])
            field = 'public_selected_' + filename.removesuffix('.bin')
            verify(actual.decode('cp932').splitlines(), row[field])
        checked.append(name)
    return {'case': report['case_id'], 'conditions_verified': checked,
            'scope': 'Public files and observation projection checked. Original raw launch receipts remain in the frozen survey.'}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('--paths', type=Path, help='Use an external copy of the condition path index')
    parser.add_argument('--observations', type=Path, help='Use an external copy of the reviewed markers')
    parser.add_argument('--case')
    parser.add_argument('--condition')
    parser.add_argument('--setcolor-launches', action='store_true',
                        help='verify the original color-setting launch and observation projection')
    args = parser.parse_args()
    if args.setcolor_launches:
        if args.paths or args.observations or args.case:
            parser.error('--setcolor-launches is used with SURVEY_ZIP and optional --condition')
        with ZipFile(args.survey) as archive:
            result = verify_setcolor_launches(archive, args.condition)
        if not result['conditions_verified']:
            parser.error('No selected conditions')
        print(json.dumps(result, ensure_ascii=False))
        return
    with ZipFile(args.survey) as archive:
        paths_raw = (args.paths.read_bytes() if args.paths else archive.read(f'{GROUP}/public-evidence.json'))
        path_index = json.loads(paths_raw)
        paths = path_index['cases']
        expectation_raw = (args.observations.read_bytes() if args.observations
                           else archive.read(f'{GROUP}/observed-conditions.json'))
        expected = json.loads(expectation_raw)
        verify(digest(paths_raw), expected['path_readback_sha256'])
        index = json.loads(archive.read(f'{GROUP}/index.json'))
        verify(index['archive_sha256'], path_index['historical_archive_sha256'])
        results = []
        for condition, record in expected['cases'].items():
            case = record['case_id']
            if (args.case and args.case != case) or (args.condition and args.condition != condition):
                continue
            historical = index['cases'][case]
            verify(historical['historical_verdict'], record['archived_verdict'])
            [original_condition] = [row for row in historical['conditions'] if row['id'] == condition]
            refs = paths[case]['conditions'][condition]
            verify_associations(original_condition, refs)
            included = [ref for ref in refs if ref['public_member']]
            for ref in included:
                verify_member(archive, ref['public_member'], ref['sha256'])
            verify_condition(archive, refs, record)
            results.append({'case': case, 'condition': condition, 'stored_comparison_verified': True,
                            'packaged_references_checked': len(included),
                            'historical_original_references_pending': len(refs) - len(included)})
    if not results:
        parser.error('No selected conditions')
    print(json.dumps({'conditions': results, 'scope': expected['scope']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
