"""Join typed graphics requirements to named observations in the retained Native logs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile


REPLAY = 'evidence/graphics38-native-replay-20261126/index.json'
REQUIREMENTS = 'evidence/694-target-trace-20261117/requirements/requirements.jsonl'
PREFIXES = ('GQUERY230_', 'GRAPHICS234_', 'GRAPHICS235_', 'UIQUERY236_')


def text(raw):
    return raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig').splitlines()


def position(lines, anchor, first=0):
    hits = [i for i in range(first, len(lines)) if anchor(lines[i])]
    if len(hits) != 1:
        raise ValueError(f'Expected a unique observation anchor, got {len(hits)}')
    return hits[0]


def take_block(lines, start, end):
    first = position(lines, lambda line: line == start)
    last = lines.index(end, first + 1)
    return lines[first:last + 1]


def observations(case_id, fixture, log, target):
    name, form = target['name'], target['kind']
    if form == 'method_as_command':
        pattern = re.compile(r'^' + name + r'(?:\s|$)')
    else:
        pattern = re.compile(r'^[A-Z][A-Z0-9_]*\s*=\s*' + name + r'\(')
    calls = [(n, line) for n, line in enumerate(fixture) if pattern.search(line)]
    assert calls
    result = []
    for n, call in calls:
        if case_id.startswith('GQUERY230_'):
            before = next(line.removeprefix('PRINTL ') for line in reversed(fixture[:n])
                          if line.startswith('PRINTL BEFORE230 '))
            match = re.fullmatch(r'BEFORE230 (\d+) (\w+) (\S+)', before)
            assert match and match[2] == name
            marker = f'OBS230 {match[1]} {match[3]} '
            line = log[position(log, lambda line: line.startswith(marker))]
            assert re.fullmatch(re.escape(marker) + r'VALUE=-?\d+ RESULT=-?\d+ RESULTS=\[sentinel230\] EVAL=\d+', line)
            assert [before] == [line for line in log if line == before]
            selected = [before, line]
        elif case_id.startswith('GRAPHICS234_'):
            before = next(line.removeprefix('PRINTL ') for line in reversed(fixture[:n])
                          if line.startswith('PRINTL B234 '))
            marker = 'O234 ' + before.split()[1]
            assert any(line == 'PRINTL ' + marker for line in fixture[n + 1:n + 4])
            selected = take_block(log, marker, 'ENDOBS234')
            assert len(selected) == 6 and all(line.startswith(label) for label, line in
                                              zip(('V=', 'R=', 'S=', 'E='), selected[1:5], strict=True))
            assert before in log and selected[3] == 'S=sent234'
            selected = [before, *selected]
        elif case_id.startswith('GRAPHICS235_'):
            assert len(calls) == 1 and 'PRINTL OBS235' in fixture[n + 1:n + 4]
            selected = take_block(log, 'OBS235', 'ENDOBS235')
            assert len(selected) == 8 and all(line.startswith(label) for label, line in zip(
                ('RET=', 'RESULT=', 'RESULTS=', 'EVAL=', 'P00=', 'P32='), selected[1:7], strict=True))
            assert selected[3] == 'RESULTS=sentinel235'
        else:
            assert case_id.startswith('UIQUERY236_')
            marker = f'STEP236 {name} '
            assert fixture[n + 1].startswith('PRINTFORML ' + marker)
            line = log[position(log, lambda line: line.startswith(marker))]
            assert re.fullmatch(re.escape(marker) + r'V=-?\d+ R=-?\d+', line)
            selected = [line]
        result.append({'fixture_line': n + 1, 'call': call, 'output': selected})
    return result


def public_rejection(side, target, check):
    if 'proofs' in side:
        witness = next(item for item in side['proofs'] if item['public_diagnostic_matches_typed_target'])
        ref = witness['public_streams']['stderr_sha256']
    else:
        witness = side
        assert witness['classification'] == 'exact_public_target_stop_native_reached'
        ref = witness['outputs']['stderr.bin']
    report = check(ref.get('member', ref.get('path')), ref['sha256'])
    try:
        diagnostic = report.decode('utf-8-sig')
    except UnicodeDecodeError:
        diagnostic = report.decode('cp932')
    line = witness['public_stop_line']
    code = witness['public_diagnostic']
    relevant, = [row for row in diagnostic.splitlines()
                 if re.search(rf'\.ERB:{line}: {code}:', row, flags=re.IGNORECASE)]
    source, = [ref for name, ref in witness['inputs'].items() if name.casefold().endswith('.erb')]
    erb = text(check(source.get('member', source.get('path')), source['sha256']))
    call = erb[line - 1].strip()
    name = target['name']
    pattern = rf'^{name}(?:\s|$)' if target['kind'] == 'method_as_command' else rf'\b{name}\s*\('
    assert re.search(pattern, call), (name, call)
    if code == 'E_FUNCTION':
        assert re.search(rf'@{name}\b', relevant, flags=re.IGNORECASE), relevant
    return {'case_id': witness['case_id'], 'fixture_call': call, 'fixture_line': line,
            'diagnostic_code': code, 'diagnostic': relevant, 'source_sha256': source['sha256'],
            'source_path': source.get('member', source.get('path')), 'stderr_sha256': ref['sha256'],
            'stderr_path': ref.get('member', ref.get('path'))}


def verify(path, ledgers, pinned_report=None):
    with ZipFile(path) as z:
        manifest = {row['path']: (row['size'], row['sha256'])
                    for row in json.loads(z.read('manifests/public-file-set.json'))['files']}
        files = {}

        def check(member, pinned=None):
            data = z.read(member)
            digest = sha256(data).hexdigest()
            assert manifest[member] == (len(data), digest) and pinned in (None, digest), member
            files[member] = digest
            return data

        requirements = {}
        for line in check(REQUIREMENTS).splitlines():
            row = json.loads(line)
            if row['verification_requirement'].startswith('For unavailable public APIs document availability and selected Native result'):
                target = row['typed_key']
                requirements[target['kind'], target['name']] = row['requirement_id']
        catalog = {r['case_id']: r for r in json.loads(check('results/survey.json'))['main_scenarios']}
        index = json.loads(check(REPLAY))
        evidence = {}
        for case_id, row in index['cases'].items():
            if not case_id.startswith(PREFIXES):
                continue
            saved = row['native_replay']
            assert row['historical_verdict'] == catalog[case_id]['scenario_verdict']
            assert saved['binary_sha256'] == '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
            assert saved['outcome'] == 'forced_termination'
            refs = saved['reference_outputs']
            assert len(refs) == 2 and refs[0]['sha256'] == refs[1]['sha256'] == saved['new_output_sha256']
            logs = [check(ref['path'], ref['sha256']) for ref in refs]
            assert logs[0] == logs[1]
            log = text(logs[0])
            assert len([line for line in log if line.startswith('DONE')]) == 1
            root = PurePosixPath(refs[0]['path']).parents[1] / 'inputs'
            inputs = {name: check(str(root / name), pin) for name, pin in saved['inputs_sha256'].items()}
            fixture, = [text(raw) for name, raw in inputs.items() if name.casefold().endswith('.erb')]
            done = next(line for line in log if line.startswith('DONE'))
            assert 'PRINTL ' + done in fixture
            for target in catalog[case_id]['targets']:
                rid = requirements[target['kind'], target['name']]
                rows = observations(case_id, fixture, log, target)
                assert all(log.index(item['output'][-1]) < log.index(done) for item in rows)
                evidence.setdefault(rid, {'typed_key': target, 'cases': []})['cases'].append({
                    'case_id': case_id, 'historical_verdict': row['historical_verdict'],
                    'inputs_sha256': saved['inputs_sha256'], 'native_log_paths': [ref['path'] for ref in refs],
                    'observations': rows, 'continuation_marker': done,
                    'fixture_observes_helper_markers': not case_id.startswith('UIQUERY236_'),
                    'fixture_observes_results_sentinel': not case_id.startswith('UIQUERY236_'),
                })
        assert len(evidence) == 38
        availability = {}
        for ledger in ledgers:
            for rid, side in json.loads(ledger.read_bytes())['requirements'].items():
                key = side['typed_key']
                availability[key['kind'], key['name']] = (rid, side)
        if pinned_report:
            for row in pinned_report['requirements'].values():
                key = row['typed_key']
                prior = row['public_3_0_rejection']
                availability[key['kind'], key['name']] = (prior['source_requirement_id'], {
                    'classification': 'exact_public_target_stop_native_reached',
                    'case_id': prior['case_id'], 'public_stop_line': prior['fixture_line'],
                    'public_diagnostic': prior['diagnostic_code'],
                    'inputs': {'source.ERB': {'path': prior['source_path'], 'sha256': prior['source_sha256']}},
                    'outputs': {'stderr.bin': {'path': prior['stderr_path'], 'sha256': prior['stderr_sha256']}},
                })
        for row in evidence.values():
            target = row['typed_key']
            rid, side = availability[target['kind'], target['name']]
            row['public_3_0_rejection'] = public_rejection(side, target, check)
            row['public_3_0_rejection']['source_requirement_id'] = rid
    return {
        'survey_sha256': sha256(path.read_bytes()).hexdigest(), 'asset_sha256': files, 'requirements': evidence,
        'scope': 'Archived Native return and execution markers and independently observed public 3.0.0 direct rejection. '
                 'UIQUERY236 records RESULT and continuation, without a RESULTS sentinel, dynamic argument helper or render observation.',
    }


def verify_remaining(path):
    member = 'evidence/graphics-typed-results/remaining-observations.json'
    with ZipFile(path) as z:
        files = {row['path']: (row['size'], row['sha256'])
                 for row in json.loads(z.read('manifests/public-file-set.json'))['files']}

        def read(name, expected=None):
            raw = z.read(name)
            pin = sha256(raw).hexdigest()
            assert files[name] == (len(raw), pin) and expected in (None, pin), name
            return raw

        def cli_text(raw):
            try:
                return text(raw)
            except UnicodeDecodeError:
                return raw.decode('cp932').splitlines()

        archived = json.loads(read(member))
        assert not archived['unresolved_direct_rejection']
        for file, pin in archived['asset_sha256'].items():
            read(file, pin)
        original = {row['requirement_id']: row for row in map(json.loads, read(REQUIREMENTS).splitlines())}
        catalog = {row['case_id']: row for row in json.loads(read('results/survey.json'))['main_scenarios']}
        same_condition = archived['requirement_evidence']
        conditional = archived['resource_dependent_availability']
        assert len(same_condition) == 42 and len(conditional) == 2
        assert same_condition.keys().isdisjoint(conditional)
        for rid, row in same_condition.items():
            target = row['typed_key']
            assert target == original[rid]['typed_key']
            native, public = row['native'], row['public_3_0']
            cid = native['case_id']
            assert public['case_id'] == cid and target in catalog[cid]['targets']
            assert native['historical_verdict'] == catalog[cid]['scenario_verdict']
            fixture = text(read(native['input_path'], native['input_sha256']))
            assert fixture[public['fixture_line'] - 1].strip() == public['fixture_call'] == native['direct_call']
            assert 'PRINTL ' + native['continuation'] in fixture
            name = target['name']
            pattern = rf'^{name}(?:\s|$)' if target['kind'] == 'method_as_command' else rf'\b{name}\s*\('
            assert re.search(pattern, public['fixture_call'])
            assert public['diagnostic'] in cli_text(read(public['stderr_path'], public.get('stderr_sha256')))
            assert re.search(rf'\.ERB:{public["fixture_line"]}: {public["diagnostic_code"]}:',
                             public['diagnostic'], re.IGNORECASE)
            for log, observations in native['observations_by_log'].items():
                source = text(read(log, native['log_files'][log]))
                assert observations and native['continuation'] in source
                stop = source.index(native['continuation'])
                assert all(line in source[:stop] for line in observations)
        for rid, row in conditional.items():
            target = row['typed_key']
            assert target == original[rid]['typed_key'] and target['name'] == 'SPRITECREATED'
            absent, active = row['absent_resource'], row['active_resource']
            assert all(target in catalog[case['case_id']]['targets'] for case in (absent, active))
            assert any('SPRITECREATED' in line for line in text(read(absent['input'])))
            assert absent['observed'] == ['AFTER=0', 'DONE']
            for path in absent['native_and_public']:
                lines = cli_text(read(path))
                assert all(marker in lines for marker in absent['observed'])
            assert text(read(active['input']))[active['target_line'] - 1] == active['target_call']
            assert active['native_marker'] in text(read(active['native']))
            assert cli_text(read(active['public_stderr'])) == active['public_diagnostic']
            assert any('E_UNSUPPORTED: SPRITECREATED with active resource declarations' in line
                       for line in active['public_diagnostic'])
        return {'direct_rejection_requirements': len(same_condition),
                'resource_dependent_requirements': len(conditional), 'assets': len(archived['asset_sha256'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--availability-ledger', type=Path, action='append', default=[])
    parser.add_argument('--verify-published', action='store_true')
    parser.add_argument('--verify-remaining', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O')
    if args.verify_remaining:
        if args.output or args.availability_ledger or args.verify_published:
            parser.error('--verify-remaining takes only the archive')
        print(json.dumps(verify_remaining(args.archive)))
        return
    if args.verify_published:
        if args.availability_ledger:
            parser.error('Choose either the published report or local availability ledgers')
        member = 'evidence/graphics-typed-results/observations.json'
        with ZipFile(args.archive) as survey:
            manifest = {row['path']: row for row in json.loads(survey.read('manifests/public-file-set.json'))['files']}
            raw = survey.read(member)
            assert manifest[member]['sha256'] == sha256(raw).hexdigest() and manifest[member]['size'] == len(raw)
            archived = json.loads(raw)
        report = verify(args.archive, [], archived)
        assert {k: v for k, v in report.items() if k != 'survey_sha256'} == {
            k: v for k, v in archived.items() if k != 'survey_sha256'}
    else:
        if not args.availability_ledger:
            parser.error('Supply --verify-published or the original --availability-ledger inputs')
        report = verify(args.archive, args.availability_ledger)
    if args.output:
        with args.output.open('x', encoding='utf-8') as output:
            json.dump(report, output, ensure_ascii=False, indent=2)
            output.write('\n')
    rows = [case for r in report['requirements'].values() for case in r['cases']]
    print(json.dumps({'requirements': len(report['requirements']), 'cases': len({c['case_id'] for c in rows}),
                      'conditions': sum(len(c['observations']) for c in rows), 'assets': len(report['asset_sha256'])}))


if __name__ == '__main__':
    main()
