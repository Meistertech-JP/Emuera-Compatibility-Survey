"""Read the three additional canonical case ledgers without changing their rows."""
from collections import Counter
from contextlib import ExitStack
from datetime import datetime
from functools import cache
import hashlib
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
from zipfile import ZipFile

from legacy_evidence import resolve_pointer

SUITES = ('syntax', 'supplemental-items', 'supplemental-modes')
SUPPLEMENTAL_REPLAY = 'evidence/native-v24/supplemental-diagnostics-review05'
SYNTAX_REPLAY = 'evidence/native-v24/syntax-diagnostics-review05/latest-replay.json'
NATIVE_PLAYLIST_DIRECTORY = 'evidence/native-v24/playlist-replays-review05'
MAIN_OBSERVATION_FOLLOWUP = 'evidence/native-v24/main-review06/summary.json'


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON field {key!r}')
        result[key] = value
    return result


def _strings(value, field):
    if not isinstance(value, list) or any(not isinstance(s, str) or not s.strip() for s in value):
        raise ValueError(f'{field} must be a list of nonempty strings')
    if len(value) != len(set(value)):
        raise ValueError(f'duplicate {field} entry')
    return value


def load_native_playlist_replay(root, suite):
    """Read the independently pinned Native verdicts for a complete playlist."""
    ledger_name, id_key = {'main': ('cases.jsonl', 'case_id'),
                           'supplemental': ('supplemental-modes.jsonl', 'id')}[suite]
    receipt = f'{NATIVE_PLAYLIST_DIRECTORY}/{suite}.json'
    if not (root / receipt).is_file():
        return {}
    report = json.loads(repository_file(root, receipt).read_bytes(), object_pairs_hook=_unique_keys)
    engines = json.loads((root / 'compatibility/engines.json').read_bytes())['engines']
    engine_pins = {(entry['kind'], build['sha256']) for entry in engines for build in entry['builds']}
    if (report['schema'] != 'native-playlist-replay-dual-os-1' or report['suite'] != suite
            or not {('native', report['native_sha256']), ('pyemuera', report['engine_sha256'])} <= engine_pins):
        raise ValueError(f'Incorrect {suite} Native replay engine identity')
    case_ids = {json.loads(line)[id_key] for line in (root / 'cases' / ledger_name).read_bytes().splitlines()}
    results = {cid: dict(engine_sha256=report['engine_sha256'], native_sha256=report['native_sha256'],
                         platforms={}) for cid in sorted(case_ids)}
    for capture in (report, *report.get('followups', ())):
        engine = capture.get('engine_sha256', report['engine_sha256'])
        if ('pyemuera', engine) not in engine_pins:
            raise ValueError(f'Unknown {suite} follow-up engine')
        restored = capture.get('restored_conditions', {})
        if restored and (suite != 'main' or capture is report):
            raise ValueError(f'Unexpected {suite} Native recipe correction')
        if restored:
            source = repository_file(root, 'harness/fixtures/main/recovered.jsonl')
            recovered = {}
            for line in source.read_bytes().splitlines():
                row = json.loads(line, object_pairs_hook=_unique_keys)
                cid = row.pop('id')
                if cid in restored and row.get('replaces_condition'):
                    canonical = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
                    recovered[cid] = [row['replaces_condition'], hashlib.sha256(canonical).hexdigest()]
            if recovered != restored:
                raise ValueError('Native recipe correction does not follow the recovered case inputs')
        first_host_ids = None
        for host, records in _native_playlist_records(root, report, capture, engine):
            ids = {row['id'] for row in records}
            if ((capture is report and ids != case_ids) or not ids <= case_ids or not restored.keys() <= ids
                    or (first_host_ids is not None and ids != first_host_ids)):
                raise ValueError(f'Incorrect {suite} Native replay case roster: {host}')
            first_host_ids = ids
            for record in records:
                target = results[record['id']]
                previous = target['platforms'].get(host)
                conditions = []
                for row in record['conditions']:
                    obs = row['native']
                    conditions.append(dict(
                        condition_key=row['condition_key'], outcome=obs['outcome'],
                        scope_ja=obs.get('scope_ja'), scope_en=obs.get('scope_en'),
                        missing=obs.get('missing', []),
                        check_counts=dict(Counter(check['outcome'] for check in obs['checks'])),
                        evidence=sorted({check['source']['path'] for check in obs['checks']}),
                    ))
                    if capture.get('raw_streams_included') is True or capture.get('show_recorded_checks') is True:
                        conditions[-1]['observations'] = [
                            {key: check[key] for key in ('channel', 'outcome', 'expected', 'actual')}
                            for check in obs['checks']
                        ]
                old_keys = [row['condition_key'] for row in previous['conditions']] if previous else []
                new_keys = [row['condition_key'] for row in conditions]
                if previous and old_keys != new_keys:
                    choice = restored.get(record['id'])
                    if (previous['outcome'] != 'unverified' or len(old_keys) != 1 or len(new_keys) != 1
                            or choice != [*old_keys, *new_keys]):
                        raise ValueError(f'Follow-up changed the Native replay conditions for {record["id"]}: {host}')
                target['receipt'] = capture['archive']['path']
                target['engine_sha256'] = engine
                target['platforms'][host] = dict(outcome=record['outcome'], conditions=conditions)
    for host in ('windows', 'linux'):
        if Counter(row['platforms'][host]['outcome'] for row in results.values()) != report.get(
                'combined_outcomes', report['outcomes']):
            raise ValueError(f'Incorrect {suite} Native replay total: {host}')
    if suite == 'main':
        if 'gui_followups' in report:
            gui_followups = report['gui_followups']
            if not isinstance(gui_followups, list) or 'gui_followup' in report:
                raise ValueError('Invalid saved GUI comparison list')
        else:
            gui_followups = [report['gui_followup']] if 'gui_followup' in report else []
        for followup in gui_followups:
            _attach_native_gui_followup(root, followup, report['native_sha256'], engine_pins, results)
        if (root / MAIN_OBSERVATION_FOLLOWUP).is_file():
            _attach_main_observation_followup(root, report, results)
    return results


def _attach_main_observation_followup(root, original, results):
    """Attach a Native recomparison and scoped observations to the preserved review records."""
    report = json.loads(repository_file(root, MAIN_OBSERVATION_FOLLOWUP).read_bytes(), object_pairs_hook=_unique_keys)
    historical = {case: result for case, result in results.items()
                  if any(host['outcome'] == 'unverified' for host in result['platforms'].values())}
    if (report['schema'] != 'main-observation-followup-1'
            or report['native_sha256'] != original['native_sha256'] or report['case_count'] != len(historical)
            or any(row['engine_sha256'] != report['engine_sha256'] for row in results.values())):
        raise ValueError('Case observation follow-up does not match the published main replay')
    capture = report['recomparison']
    for host, recorded in _native_playlist_records(root, original, capture, report['engine_sha256']):
        if {row['id'] for row in recorded} != results.keys():
            raise ValueError(f'Case observation follow-up omits main replay results: {host}')
        for row in recorded:
            target = results[row['id']]
            prior = target['platforms'][host]
            updated = row['conditions']
            if ([condition['condition_key'] for condition in updated] !=
                    [condition['condition_key'] for condition in prior['conditions']]):
                raise ValueError(f'Case observation follow-up changes condition keys: {row["id"]}')
            if row['id'] not in historical:
                if row['outcome'] != prior['outcome']:
                    raise ValueError(f'Case observation follow-up changes a verdict outside the review scope: {row["id"]}')
                continue
            observations = target.setdefault('current_recomparison', {'platforms': {}, 'receipt': capture['archive']['path']})
            observations['platforms'][host] = {'outcome': row['outcome'], 'conditions': [
                {'condition_key': condition['condition_key'], **condition['native']} for condition in updated]}
    address = report['cases']
    raw = repository_file(root, address['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != address['sha256']:
        raise ValueError('Incorrect case observation follow-up digest')
    rows = [json.loads(line, object_pairs_hook=_unique_keys) for line in raw.splitlines()]
    indexes = {row['id']: n for n, row in enumerate(rows, 1)}
    if indexes.keys() != historical.keys() or len(indexes) != len(rows):
        raise ValueError('Case observation follow-up has missing, duplicate or foreign case IDs')
    checked = {}
    supplemental_archives = {}
    for number, row in enumerate(rows, 1):
        target = results[row['id']]
        selected = target['current_recomparison']['platforms']
        if (row['original_replay'] != {host: item['outcome'] for host, item in target['platforms'].items()}
                or row['current_replay'] != {host: item['outcome'] for host, item in selected.items()}):
            raise ValueError(f'Case follow-up disagrees with the verified replay: {row["id"]}')
        if (not row['scope_ja'] or not row['scope_en']
                or (row['result'] not in ('unverified', 'partial', 'different') and not row['evidence'])):
            raise ValueError(f'Case follow-up scope or evidence is absent: {row["id"]}')
        for evidence in row['evidence']:
            path = evidence['path']
            if path not in checked:
                checked[path] = hashlib.sha256(repository_file(root, path).read_bytes()).hexdigest()
            if checked[path] != evidence['sha256']:
                raise ValueError(f'Incorrect case follow-up evidence digest: {path}')
        extra = row.get('supplemental_execution')
        if extra is not None:
            archive = extra['archive']
            path = archive['path']
            if not any(entry['path'] == path and entry['sha256'] == archive['sha256']
                       for entry in row['evidence']):
                raise ValueError(f'Missing supplemental execution evidence: {row["id"]}')
            if path not in supplemental_archives:
                with ZipFile(repository_file(root, path)) as bundle:
                    metadata = json.loads(bundle.read('observations.json'), object_pairs_hook=_unique_keys)
                    supplemental_archives[path] = (metadata, set(bundle.namelist()))
            metadata, members = supplemental_archives[path]
            conditions = _strings(extra['conditions'], 'supplemental conditions')
            documented = {case['id']: case for case in metadata['plan']['cases']}
            if 'condition_platforms' in extra:
                by_condition = extra['condition_platforms']
                valid_engine = (set(by_condition) == set(conditions)
                                and all(set(platforms) == {'windows', 'linux'}
                                        and platforms == documented.get(condition, {}).get('platforms')
                                        for condition, platforms in by_condition.items()))
            else:
                valid_engine = (extra['engine_sha256'] == metadata.get('pyz_sha256')
                                and extra['product_commit'] == metadata.get('product_commit'))
            if (not valid_engine or metadata['native_sha256'] != report['native_sha256'] or not conditions
                    or any(condition not in documented or f'{condition}/native-outputlog.bin' not in members
                           for condition in conditions)):
                raise ValueError(f'Invalid supplemental execution identity: {row["id"]}')
        target['observation_followup'] = {**row, 'record': {**address, 'line': number}}
    if Counter(row['result'] for row in rows) != report['outcomes']:
        raise ValueError('Incorrect observation follow-up outcome counts')


def _attach_native_gui_followup(root, followup, native_sha, engine_pins, results):
    """Attach the already observed GUI scope without replacing the terminal verdict."""
    path = followup['path']
    raw = repository_file(root, path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != followup['sha256']:
        raise ValueError('Saved Native GUI comparison digest differs')
    report = json.loads(raw, object_pairs_hook=_unique_keys)
    if report['native_engine_sha256'] != native_sha:
        raise ValueError('Saved GUI comparison has a different Native engine')
    ids = followup['case_ids']
    observations = {row['case_id']: row for row in report['cases']}
    if len(observations) != len(report['cases']) or ids != sorted(set(ids)):
        raise ValueError('Saved GUI comparison contains duplicate case IDs')
    for cid in ids:
        if cid not in results or cid not in observations:
            raise ValueError(f'Unknown saved GUI comparison: {cid}')
        if 'gui_followup' in results[cid]:
            raise ValueError(f'Duplicate saved GUI comparison: {cid}')
        row = observations[cid]
        platforms = {host: row[f'{host}_engine_sha256'] for host in ('windows', 'linux')}
        if (row['outcome'] != 'matched_scoped'
                or any(('pyemuera', pin) not in engine_pins for pin in platforms.values())
                or any(platform['outcome'] != 'unverified' for platform in results[cid]['platforms'].values())):
            raise ValueError(f'Invalid saved GUI comparison scope: {cid}')
        results[cid]['gui_followup'] = {'receipt': path, 'receipt_sha256': followup['sha256'],
                                        'outcome': row['outcome'], 'native': row['native'],
                                        'engine_sha256_by_host': platforms,
                                        'registered_case_id': row['related_record'],
                                        'stop_observed': row['stop_observed']}


def _verify_shared_streams(captures, declared, verified, run):
    streams = run.get('streams', {})
    if run.get('termination') == 'exit' and not {'stdout', 'stderr'} <= streams.keys():
        raise ValueError('Missing standard streams from an executed condition')
    for info in streams.values():
        pin, size = info['sha256'], info['size']
        if not isinstance(pin, str) or len(pin) != 64 or any(c not in '0123456789abcdef' for c in pin):
            raise ValueError('Invalid replay stream SHA-256')
        member = 'objects/' + pin
        if type(size) is not int or size < 0 or declared.get(member) != pin or captures.getinfo(member).file_size != size:
            raise ValueError('Replay stream size or digest disagrees with its receipt')
        if member not in verified:
            if hashlib.sha256(captures.read(member)).hexdigest() != pin:
                raise ValueError('Replay stream content disagrees with its SHA-256')
            verified.add(member)


def _native_playlist_records(root, report, capture, engine):
    suite = report['suite']
    archive = capture['archive']
    path = repository_file(root, archive['path'])
    hosts = {'windows': 'win32', 'linux': 'linux'}
    # A follow-up may have its own comparator. Each history entry remains bound
    # to the specific implementation that produced its two host receipts.
    comparator = capture.get('comparator_sha256', report['comparator_sha256'])
    if (not isinstance(comparator, dict) or comparator.keys() != report['comparator_sha256'].keys()
            or any(not isinstance(pin, str) or len(pin) != 64
                   or any(digit not in '0123456789abcdef' for digit in pin) for pin in comparator.values())):
        raise ValueError(f'Invalid {suite} comparator pin set')
    members = {f'{host}/{name}' for host in hosts for name in ('summary.json', 'cases.jsonl')}
    declared = archive['members'].keys()
    include_streams = capture.get('raw_streams_included') is True
    storage = capture.get('raw_stream_storage', 'per_case')
    if storage not in ('per_case', 'by_sha256') or (storage == 'by_sha256' and not include_streams):
        raise ValueError('Invalid replay stream storage')
    if ((not include_streams and members != declared) or not members <= declared
            or hashlib.sha256(path.read_bytes()).hexdigest() != archive['sha256']):
        raise ValueError(f'Incorrect {suite} Native replay archive')
    with ExitStack() as stack:
        captures = stack.enter_context(ZipFile(path))
        origin = capture.get('candidate_capture_source')
        if origin is not None:
            if include_streams:
                raise ValueError('Recomparison must refer to the original streams')
            original = repository_file(root, origin['path'])
            if hashlib.sha256(original.read_bytes()).hexdigest() != origin['sha256']:
                raise ValueError('Incorrect original candidate capture digest')
            observed = stack.enter_context(ZipFile(original))
            if len(observed.namelist()) != len(set(observed.namelist())):
                raise ValueError('Duplicate member in original candidate capture')
        if len(captures.infolist()) != len(declared) or set(captures.namelist()) != declared:
            raise ValueError(f'Incorrect {suite} Native replay archive members')
        for host, os_name in hosts.items():
            def read(name):
                member = f'{host}/{name}'
                raw = captures.read(member)
                if hashlib.sha256(raw).hexdigest() != archive['members'][member]:
                    raise ValueError(f'Incorrect {suite} Native replay digest: {member}')
                return raw
            summary = json.loads(read('summary.json'), object_pairs_hook=_unique_keys)
            inputs = summary['replay_inputs']
            records = [json.loads(line, object_pairs_hook=_unique_keys) for line in read('cases.jsonl').splitlines()]
            keys = {record['id']: [row['condition_key'] for row in record['conditions']] for record in records}
            canonical = json.dumps(keys, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
            observer_inputs = inputs
            if origin is not None:
                prior = json.loads(observed.read(f'{host}/summary.json'), object_pairs_hook=_unique_keys)
                observer_inputs = prior['replay_inputs']
                if (inputs['candidate_capture'] != 'reused' or observer_inputs['candidate_capture'] != 'executed'
                        or prior['mode'] != 'compatibility' or prior['engine_sha256'] != engine
                        or prior['native_sha256'] != report['native_sha256'] or observer_inputs['suite'] != suite
                        or summary['candidate_capture_source'] != {'sha256': origin['sha256'],
                            'platform': host, 'run': observer_inputs}):
                    raise ValueError(f'Incorrect {suite} original candidate capture context: {host}')
                prior_rows = [json.loads(line, object_pairs_hook=_unique_keys)
                              for line in observed.read(f'{host}/cases.jsonl').splitlines()]
                prior_receipts = {row['id']: {x['condition_key']: x['candidate_run'] for x in row['conditions']}
                                  for row in prior_rows}
                if len(prior_receipts) != len(prior_rows):
                    raise ValueError('Duplicate case in original candidate capture')
                for record in records:
                    receipts = {x['condition_key']: x['candidate_run'] for x in record['conditions']}
                    if receipts != prior_receipts.get(record['id']):
                        raise ValueError(f'Candidate capture differs from original for {record["id"]}: {host}')
            if (summary['mode'] != 'compatibility' or inputs['suite'] != suite
                    or observer_inputs['comparison_host']['os'] != os_name
                    or summary['engine_sha256'] != engine
                    or summary['native_sha256'] != report['native_sha256']
                    or inputs['expectations_sha256'] != capture['expectations_sha256']
                    or inputs['comparator_sha256'] != comparator
                    or hashlib.sha256(canonical).hexdigest() != inputs['conditions_sha256']
                    or inputs['conditions_sha256'] != capture['conditions_sha256']
                    or not keys or len(records) != len(keys)
                    or Counter(record['outcome'] for record in records) != summary['outcomes']
                    or summary['outcomes'] != (capture['outcomes_by_platform'][host]
                                              if 'outcomes_by_platform' in capture else capture['outcomes'])):
                raise ValueError(f'Incorrect {suite} Native replay context or results: {host}')
            if include_streams:
                for record in records:
                    multi_condition = len(record['conditions']) > 1
                    for condition in record['conditions']:
                        if storage == 'by_sha256':
                            _verify_shared_streams(captures, archive['members'], members, condition['candidate_run'])
                            continue
                        stem = record['id']
                        if multi_condition:
                            key = condition['condition_key']
                            if not isinstance(key, str) or len(key) != 64 or any(c not in '0123456789abcdef' for c in key):
                                raise ValueError(f'Invalid {suite} Native replay condition key: {stem}')
                            stem = f'{stem}/{key}'
                        streams = condition['candidate_run']['streams']
                        for channel in ('stdout', 'stderr', 'outputlog'):
                            relative = f'{stem}/{channel}.bin'
                            if channel == 'outputlog' and f'{host}/{relative}' not in declared:
                                continue
                            raw = read(relative)
                            info = streams[channel]
                            if (len(raw) != info['size'] or archive['members'][f'{host}/{relative}'] != info['sha256']):
                                raise ValueError(f'Incorrect {suite} Native replay stream receipt: {host}/{relative}')
                            members.add(f'{host}/{relative}')
            yield host, records
        if members != declared:
            raise ValueError(f'Unexpected {suite} Native replay stream members')


def repository_file(root, rel):
    """Resolve a canonical repository-relative file, rejecting escapes and broken links."""
    if not isinstance(rel, str) or not rel or '\x00' in rel:
        raise ValueError(f'invalid repository path {rel!r}')
    p = PurePosixPath(rel)
    if (p.as_posix() != rel or '..' in p.parts or '\\' in rel or ':' in rel
            or PureWindowsPath(rel).drive or p.is_absolute()):
        raise ValueError(f'invalid repository path {rel!r}')
    target = (root / p).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError(f'missing or external repository file {rel!r}')
    return target


def _attach_native_readbacks(root, suite, rows):
    directory = root / 'evidence/native-v24/syntax-supplemental/review05-batch' / suite
    index = directory / 'index.json'
    if not index.is_file():
        return
    data = json.loads(index.read_bytes(), object_pairs_hook=_unique_keys)
    engines = json.loads((root / 'compatibility/engines.json').read_bytes())['engines']
    native_pins = {build['sha256'] for engine in engines if engine['kind'] == 'native'
                   for build in engine['builds']}
    if data['native_sha256'] not in native_pins:
        raise ValueError(f'Unknown Native engine in {index.name}')
    receipts = {}
    for digest, name in data['capture_receipts'].items():
        if PurePosixPath(name).name != name:
            raise ValueError(f'Invalid Native receipt member: {name!r}')
        relative = (directory / name).relative_to(root).as_posix()
        raw = repository_file(root, relative).read_bytes()
        receipt = json.loads(raw, object_pairs_hook=_unique_keys)
        if (hashlib.sha256(raw).hexdigest() != digest or receipt['mode'] != 'native'
                or receipt['native_sha256'] != data['native_sha256']):
            raise ValueError(f'Invalid Native readback receipt: {relative}')
        receipts[digest] = relative, receipt
    by_id = {row['id']: row for row in rows}
    for case, record in data['cases'].items():
        row = by_id[case]
        condition = hashlib.sha256(json.dumps(row['fixture'], ensure_ascii=False,
                                   sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()
        relative, receipt = receipts[record['source_receipt_sha256']]
        expected = receipt['runs'][condition]
        log = repository_file(root, record['path']).read_bytes()
        if (record['run_key'] != condition or receipt['cases'][case] != [condition]
                or expected['input_sent'] is not False
                or expected['outputlog_sha256'] != record['sha256']
                or hashlib.sha256(log).hexdigest() != record['sha256']
                or len(log) != record['bytes']):
            raise ValueError(f'Native readback does not match its recorded condition: {case}')
        row['observations']['native_readback'] = {
            **record, 'native_sha256': data['native_sha256'], 'receipt': relative,
        }
        row['evidence'].extend((record['path'], relative))


def _attach_supplemental_transcripts(root, rows):
    directory = 'evidence/native-v24/supplemental-analysis-review05'
    relative = f'{directory}/replays.json'
    if not (root / relative).is_file():
        return
    report = json.loads(repository_file(root, relative).read_bytes(), object_pairs_hook=_unique_keys)
    engines = json.loads((root / 'compatibility/engines.json').read_bytes())['engines']
    native_pins = {build['sha256'] for engine in engines if engine['kind'] == 'native'
                   for build in engine['builds']}
    product_pins = {build['sha256'] for engine in engines if engine['kind'] == 'pyemuera'
                    for build in engine['builds']}
    if (report['native_sha256'] not in native_pins
            or not {report['engine_sha256'], report['previous_engine_sha256']} <= product_pins):
        raise ValueError('Unknown engine in the supplemental transcript receipts')
    index = {row['id']: row for row in rows}
    for cid, comparison in report['cases'].items():
        row = index[cid]
        raw = json.dumps(row['fixture'], ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')
        native = comparison['native']
        if (comparison['condition_key'] != hashlib.sha256(raw).hexdigest()
                or set(comparison['platforms']) != {'windows', 'linux'}
                or native['path'] != f'{directory}/observations.zip'):
            raise ValueError(f'Invalid supplemental transcript condition: {cid}')
        row['observations']['transcript_followup'] = {
            **comparison, 'native_sha256': report['native_sha256'],
            'engine_sha256': report['engine_sha256'], 'previous_engine_sha256': report['previous_engine_sha256'],
            'receipt': relative,
        }
        row['evidence'].extend((native['path'], relative))


def _attach_supplemental_replay(root, rows):
    relative = f'{SUPPLEMENTAL_REPLAY}/replays.json'
    if not (root / relative).is_file():
        return
    report = json.loads(repository_file(root, relative).read_bytes(), object_pairs_hook=_unique_keys)
    keys = ('engine_sha256', 'native_sha256', 'previous_engine_sha256')
    pins = set(report[key] for key in keys)
    engines = json.loads((root / 'compatibility/engines.json').read_bytes())['engines']
    if not pins <= {build['sha256'] for engine in engines for build in engine['builds']}:
        raise ValueError('Unknown engine in the supplemental replay')
    index = {row['id']: row for row in rows}
    for host, os_name in (('windows', 'win32'), ('linux', 'linux')):
        def receipt(suffix):
            name = f'{host}-{suffix}'
            raw = repository_file(root, f'{SUPPLEMENTAL_REPLAY}/{name}').read_bytes()
            if hashlib.sha256(raw).hexdigest() != report['receipt_sha256'][name]:
                raise ValueError(f'Incorrect supplemental replay digest: {name}')
            return raw

        summary = json.loads(receipt('summary.json'), object_pairs_hook=_unique_keys)
        inputs = summary['replay_inputs']
        if (summary['mode'] != 'compatibility' or inputs['suite'] != 'supplemental'
                or inputs['comparison_host']['os'] != os_name
                or inputs['expectations_sha256'] != report['expectations_sha256']
                or summary['engine_sha256'] != report['engine_sha256']
                or summary['version_engine_sha256'] != report['previous_engine_sha256']
                or summary['native_sha256'] != report['native_sha256']):
            raise ValueError(f'Incorrect supplemental replay context: {host}')
        measured = [json.loads(line, object_pairs_hook=_unique_keys)
                    for line in receipt('cases.jsonl').splitlines()]
        if (len(measured) != len(index) or {record['id'] for record in measured} != index.keys()
                or Counter(record['outcome'] for record in measured) != report['outcomes']
                or summary['outcomes'] != report['outcomes']):
            raise ValueError(f'Incorrect supplemental replay cases or outcomes: {host}')
        for record in measured:
            row = index[record['id']]
            (condition,) = record['conditions']
            raw = json.dumps(row['fixture'], ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode('utf-8')
            native = condition['native']
            if (condition['condition_key'] != hashlib.sha256(raw).hexdigest()
                    or native['outcome'] != record['outcome']):
                raise ValueError(f'Incorrect supplemental replay condition: {record["id"]}')
            result = row['observations'].setdefault('native_comparison', {
                'engine_sha256': report['engine_sha256'], 'native_sha256': report['native_sha256'],
                'receipt': relative, 'platforms': {},
            })
            result['platforms'][host] = {
                'outcome': native['outcome'], 'scope_ja': native['scope_ja'],
                'scope_en': native['scope_en'], 'missing': native['missing'],
                'change_from_native': condition['change_from_native'],
            }
        counts = Counter(record['conditions'][0]['change_from_native'] for record in measured)
        if counts != report['changes_from_previous_against_native']:
            raise ValueError(f'Incorrect supplemental replay change counts: {host}')
    for row in rows:
        row['evidence'].append(relative)


def _attach_syntax_replay(root, rows):
    if not (root / SYNTAX_REPLAY).is_file():
        return
    report = json.loads(repository_file(root, SYNTAX_REPLAY).read_bytes(), object_pairs_hook=_unique_keys)
    archive = report['archive']
    path = repository_file(root, archive['path'])
    engines = json.loads((root / 'compatibility/engines.json').read_bytes())['engines']
    pins = {(engine['kind'], build['sha256']) for engine in engines for build in engine['builds']}
    if (report['schema'] != 'syntax-native-replay-dual-os-1'
            or hashlib.sha256(path.read_bytes()).hexdigest() != archive['sha256']
            or not {('native', report['native_sha256']), ('pyemuera', report['engine_sha256']),
                    ('pyemuera', report['baseline_engine_sha256'])} <= pins):
        raise ValueError('Incorrect syntax replay archive or engine identity')
    index = {row['id']: row for row in rows}
    baseline = report['baseline_outcomes']
    if baseline.keys() != index.keys() or set(baseline.values()) - {'matched_scoped', 'different', 'unverified'}:
        raise ValueError('Incorrect syntax baseline comparison')
    with ZipFile(path) as captures:
        if (len(captures.namelist()) != 4 or set(captures.namelist()) != archive['members'].keys()):
            raise ValueError('Incorrect syntax replay members')
        for host, os_name in (('windows', 'win32'), ('linux', 'linux')):
            def read(name):
                member = f'{host}/{name}'
                data = captures.read(member)
                if hashlib.sha256(data).hexdigest() != archive['members'][member]:
                    raise ValueError(f'Incorrect syntax replay digest: {member}')
                return data
            summary = json.loads(read('summary.json'), object_pairs_hook=_unique_keys)
            inputs = summary['replay_inputs']
            measured = [json.loads(line, object_pairs_hook=_unique_keys)
                        for line in read('cases.jsonl').splitlines()]
            if (summary['mode'] != 'compatibility' or inputs['suite'] != 'syntax'
                    or inputs['comparison_host']['os'] != os_name
                    or inputs['expectations_sha256'] != report['expectations_sha256']
                    or summary['engine_sha256'] != report['engine_sha256']
                    or summary['native_sha256'] != report['native_sha256']
                    or len(measured) != len(index) or {record['id'] for record in measured} != index.keys()
                    or Counter(record['outcome'] for record in measured) != report['outcomes']
                    or summary['outcomes'] != report['outcomes']):
                raise ValueError(f'Incorrect syntax replay context or results: {host}')
            for record in measured:
                row = index[record['id']]
                (condition,) = record['conditions']
                fixture = json.dumps(row['fixture'], ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode('utf-8')
                native = condition['native']
                if (condition['condition_key'] != hashlib.sha256(fixture).hexdigest()
                        or native['outcome'] != record['outcome']):
                    raise ValueError(f'Incorrect syntax replay condition: {record["id"]}')
                result = row['observations'].setdefault('native_comparison', {
                    'engine_sha256': report['engine_sha256'], 'native_sha256': report['native_sha256'],
                    'receipt': SYNTAX_REPLAY, 'platforms': {},
                })
                comparison = baseline[row['id']], native['outcome']
                change = {
                    ('different', 'matched_scoped'): 'compatibility_improvement',
                    ('matched_scoped', 'different'): 'regression',
                    ('different', 'different'): 'both_differ_from_native',
                    ('matched_scoped', 'matched_scoped'): 'no_change_in_scope',
                }.get(comparison, 'undetermined')
                result['platforms'][host] = {
                    'outcome': native['outcome'], 'scope_ja': native['scope_ja'],
                    'scope_en': native['scope_en'], 'missing': native['missing'],
                    'change_from_native': change,
                    'differences': [point for point in native['checks']
                                    if point['outcome'] == 'different'],
                }
    for row in rows:
        row['evidence'].extend((SYNTAX_REPLAY, archive['path']))


def load_suites(root):
    """Return {suite: [original row, ...]} in file order; reject dangling references."""
    root = Path(root).resolve()
    suites = {}
    verified_paths = set()
    for suite in SUITES:
        path = root / 'cases' / (suite + '.jsonl')
        rows = []
        ids = set()
        with path.open(encoding='utf-8') as source:
            for line_number, line in enumerate(source, 1):
                try:
                    row = json.loads(line, object_pairs_hook=_unique_keys)
                    if not isinstance(row, dict):
                        raise ValueError('expected a JSON object')
                    for key in ('id', 'title_ja', 'title_en'):
                        if not isinstance(row.get(key), str) or not row[key].strip():
                            raise ValueError(f'{key} must be a nonempty string')
                    for key in ('fixture', 'observations'):
                        if not isinstance(row.get(key), dict):
                            raise ValueError(f'{key} must be an object')
                    if row['id'] in ids:
                        raise ValueError(f'duplicate id {row["id"]}')
                    ids.add(row['id'])
                    for rel in _strings(row.get('evidence'), 'evidence'):
                        if rel in verified_paths:
                            continue
                        repository_file(root, rel)
                        verified_paths.add(rel)
                    if suite == 'supplemental-modes':
                        refs = _strings(row.get('item_ids'), 'item_ids')
                        if not refs or set(refs) - item_ids:
                            raise ValueError(f'missing supplemental item for {row["id"]}: {refs}')
                    rows.append(row)
                except ValueError as exc:
                    raise ValueError(f'{path.name}:{line_number}: {exc}') from exc
        suites[suite] = rows
        if suite == 'supplemental-items':
            item_ids = ids
    _attach_native_readbacks(root, 'syntax', suites['syntax'])
    _attach_syntax_replay(root, suites['syntax'])
    _attach_native_readbacks(root, 'supplemental', suites['supplemental-modes'])
    _attach_supplemental_transcripts(root, suites['supplemental-modes'])
    _attach_supplemental_replay(root, suites['supplemental-modes'])
    return suites

FINAL_REPLAY = 'evidence/version-comparison-3.2.0/final-candidate'
GUI_PERFORMANCE_REPLAY = 'evidence/version-comparison-3.2.0/gui-performance'
REVIEW05_REPLAY = 'evidence/version-comparison-3.2.0/review-05'
REVIEW05_CURRENT_REPLAY = REVIEW05_REPLAY + '-current'
REVIEW05_LEGACY_REPLAYS = (REVIEW05_REPLAY, REVIEW05_CURRENT_REPLAY)


def registered_review05_directories(root):
    """Return saved review directories in their recorded generation order."""
    generations = {generation: directory for generation, directory in enumerate(REVIEW05_LEGACY_REPLAYS)
                   if (root / directory / 'summary.json').is_file()}
    review = PurePosixPath(REVIEW05_REPLAY)
    for summary in sorted((root / review.parent).glob(f'{review.name}-*/summary.json')):
        directory = summary.parent.relative_to(root).as_posix()
        if directory in REVIEW05_LEGACY_REPLAYS:
            continue
        raw = repository_file(root, summary.relative_to(root).as_posix()).read_bytes()
        report = json.loads(raw, object_pairs_hook=_unique_keys)
        if 'review_generation' not in report:
            continue
        generation = report['review_generation']
        if type(generation) is not int or generation < len(REVIEW05_LEGACY_REPLAYS) or generation in generations:
            raise ValueError(f'{directory}: invalid or duplicate review_generation {generation!r}')
        generations[generation] = directory
    return [generations[generation] for generation in sorted(generations)]


def _attach_review05_evidence(root, report, rows, directory, previous):
    """Link the supplementary receipts for the saved, both-host unverified cases."""
    ledger = report['playlists']['main']['ledger_sha256']

    def main_replay(row, line):
        return {
            'engine_sha256': report['engine_sha256'],
            'source_zip_sha256': report['source_zip_sha256'],
            'ledger': {'path': f'{directory}/main.jsonl', 'line': line, 'sha256': ledger},
            'outcomes': {host: result['outcome'] for host, result in row['native_compatibility'].items()},
        }

    if directory != REVIEW05_CURRENT_REPLAY:
        if previous is None:
            raise ValueError('Missing review-05-current evidence source')
        for line, row in enumerate(rows, 1):
            saved = previous['playlists']['main'][row['id']].get('supplementary_evidence')
            if saved:
                row['supplementary_evidence'] = {**saved, 'main_replay': main_replay(row, line)}
        return

    from survey_browser.compatibility_records import historical_cases, load as load_registered

    registered = load_registered(root)
    related = json.loads(repository_file(root, 'results/related-case-observations.json').read_bytes())
    main_ids = {row['id'] for row in rows}

    @cache
    def verify_reference(path, digest):
        raw = repository_file(root, path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f'Supplementary evidence digest mismatch: {path}')
        return raw

    @cache
    def document(path, digest):
        return json.loads(verify_reference(path, digest), object_pairs_hook=_unique_keys)

    for line, row in enumerate(rows, 1):
        extra = row.get('additional_observation')
        outcomes = {os: result['outcome'] for os, result in row['native_compatibility'].items()}
        if extra is None or outcomes != {'windows': 'unverified', 'linux': 'unverified'}:
            continue
        case = row['id']
        details = extra['details']
        readback = details['additional_readback']
        if not details['evidence_locators'] or not readback:
            raise ValueError(f'{case}: missing supplementary evidence')
        for ref in details['evidence_locators']:
            path, digest, pointer = ref['path'], ref['sha256'], ref['pointer']
            try:
                if pointer == '':
                    verify_reference(path, digest)
                else:
                    resolve_pointer(document(path, digest), pointer)
            except (IndexError, ValueError) as exc:
                raise ValueError(f'{case}: {path}#{pointer}: {exc}') from exc

        readback_files = []
        bases = {PurePosixPath(ref['path']).parent for ref in details['evidence_locators']}
        files = [*readback.get('evidence', []), *(readback[key] for key in
                 ('native_evidence', 'native_observation') if key in readback)]
        for ref in files:
            if 'path' not in ref:
                continue
            path = ref['path']
            if path.startswith('assets/'):
                # Some Native paths are relative to a collection index.
                candidates = sorted((base / path).as_posix() for base in bases if (root / base / path).is_file())
                if len(candidates) != 1:
                    raise ValueError(f'{case}: ambiguous or missing collection-relative evidence {path}')
                path = candidates[0]
            retained = path.startswith('evidence/')
            if retained:
                verify_reference(path, ref['sha256'])
            readback_files.append({**ref, 'path': path,
                                   'availability': 'retained' if retained else 'recorded_path_only'})

        registered_ids = readback.get('registered_case_ids', [])
        if 'registered_case_id' in readback:
            registered_ids = [readback['registered_case_id'], *registered_ids]
        case_links = []
        for target in dict.fromkeys(registered_ids):
            record = registered.cases.get(target)
            runs = registered.by_case[target]['runs']
            if not record or case not in historical_cases(record) or not runs:
                raise ValueError(f'{case}: unrelated or missing registered evidence {target}')
            case_links.append({'case_id': target, 'relation': 'registered_condition', 'runs': [
                {key: run[key] for key in ('id', 'engine_sha256', 'execution', 'condition_id')} for run in runs
            ]})

        linked = {
            'successor_case_id': 'successor_condition',
            'same_execution_as': 'shared_recorded_execution',
        }
        other_cases = {readback[key]: relation for key, relation in linked.items() if key in readback}
        relation = related.get(case, {})
        for target in relation.get('cases', []):
            other_cases.setdefault(target, 'related_observation')
        for target, kind in other_cases.items():
            if target not in main_ids or target == case:
                raise ValueError(f'{case}: invalid supplementary case reference {target}')
            case_links.append({'case_id': target, 'relation': kind})

        main = main_replay(row, line)
        row['supplementary_evidence'] = {
            'provenance': 'saved_observations',
            'main_replay': main,
            'observation_ledger': main['ledger'],
            'observation': _survey_observation(row)['additional_observation'],
            'case_links': case_links,
            'readback_files': readback_files,
        }


def _survey_observation(row):
    extra = row.get('additional_observation')
    if not extra:
        return row
    details = extra.get('details', {})
    readback = details.get('additional_readback', {})
    if 'recorded_cli_replay' not in readback:
        return row
    # The archived tape-player diagnostic belongs to PyEmuera. Retain the
    # real GUI readbacks from the same condition in the public case views.
    readback = {name: {key: value for key, value in readback[name].items() if key != 'scope'}
                for name in ('windows', 'linux') if name in readback}
    return {**row, 'additional_observation': {**extra, 'details': {
        **details, 'additional_readback': readback,
    }}}


def _attach_m3_review(root, directory, report, indexed):
    ref = report.get('m3_case_evidence')
    if not ref:
        return
    path = f"{directory}/{ref['path']}"
    raw = repository_file(root, path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ref['sha256']:
        raise ValueError('Incorrect M3 case evidence digest')
    records = [json.loads(line, object_pairs_hook=_unique_keys) for line in raw.splitlines()]
    expected = {cid for cid, row in indexed.items() if 'additional_observation' in row}
    if len(records) != len(expected) or {row['case_id'] for row in records} != expected:
        raise ValueError('M3 case evidence membership mismatch')
    if Counter(row['m3判定'] for row in records) != ref['outcomes']:
        raise ValueError('M3 case evidence outcome counts mismatch')
    for line, row in enumerate(records, 1):
        indexed[row['case_id']]['m3_case_review'] = {
            'record': row, 'source': {'path': path, 'line': line, 'sha256': ref['sha256']},
        }
    _attach_m3_evidence_supplement(root, directory, indexed)


def _m3_evidence_reference(root, reference):
    if not isinstance(reference, dict) or not isinstance(reference.get('path'), str):
        raise ValueError('Invalid M3 supplementary evidence reference')
    raw = repository_file(root, reference['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != reference.get('sha256'):
        raise ValueError(f"Incorrect M3 supplementary evidence digest: {reference['path']}")
    if 'pointer' not in reference:
        return None
    pointer = reference['pointer']
    if not isinstance(pointer, str) or not pointer.startswith('#'):
        raise ValueError(f"Invalid M3 supplementary evidence pointer: {reference['path']}")
    document = json.loads(raw, object_pairs_hook=_unique_keys)
    try:
        return resolve_pointer(document, pointer[1:])
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"Invalid M3 supplementary evidence pointer: {reference['path']} {pointer}") from exc


def _attach_m3_evidence_supplement(root, directory, indexed):
    relative = f'{directory}/m3-case-review-evidence.json'
    path = root / relative
    if not path.is_file():
        return
    raw = repository_file(root, relative).read_bytes()
    supplement = json.loads(raw, object_pairs_hook=_unique_keys)
    if supplement.get('schema') != 'm3-case-evidence-supplement/1':
        raise ValueError('Unsupported M3 case evidence supplement schema')
    cases = supplement.get('cases')
    if not isinstance(cases, list) or not cases:
        raise ValueError('M3 case evidence supplement cases must be a nonempty list')
    seen = set()
    for item in cases:
        case_id = item.get('case_id') if isinstance(item, dict) else None
        if not isinstance(case_id, str) or case_id in seen:
            raise ValueError('Invalid or duplicate M3 supplementary case ID')
        seen.add(case_id)
        if case_id not in indexed or 'm3_case_review' not in indexed[case_id]:
            raise ValueError(f'M3 supplementary case is not in the fixed review: {case_id}')
        if not isinstance(item.get('condition_delta'), str) or not item['condition_delta'].strip():
            raise ValueError(f'M3 supplementary condition delta is missing: {case_id}')
        for reference_group in ('inputs', 'original_attempt'):
            references = item.get(reference_group, [])
            if not isinstance(references, list):
                raise ValueError(f'M3 supplementary {reference_group} must be a list: {case_id}')
            for reference in references:
                _m3_evidence_reference(root, reference)
        runs = item.get('runs')
        if not isinstance(runs, list) or not runs:
            raise ValueError(f'M3 supplementary runs are missing: {case_id}')
        for run in runs:
            if (not isinstance(run, dict) or not isinstance(run.get('engine_sha256'), str)
                    or len(run['engine_sha256']) != 64):
                raise ValueError(f'M3 supplementary run identity is invalid: {case_id}')
            identity = run.get('engine_identity')
            if _m3_evidence_reference(root, identity) != run['engine_sha256']:
                raise ValueError(f'M3 supplementary engine identity mismatch: {case_id}')
            evidence = run.get('evidence')
            if not isinstance(evidence, list) or not evidence:
                raise ValueError(f'M3 supplementary run evidence is missing: {case_id}')
            observed = []
            for reference in evidence:
                value = _m3_evidence_reference(root, reference)
                if 'display_value' in reference and type(reference['display_value']) is not bool:
                    raise ValueError(f'M3 supplementary display_value must be boolean: {case_id}')
                if reference.get('display_value') is True:
                    if 'pointer' not in reference or value is None:
                        raise ValueError(f'M3 supplementary display_value requires a JSON Pointer: {case_id}')
                    observed.append({
                        'path': reference['path'],
                        'pointer': reference['pointer'],
                        'value': value,
                    })
            run['observed'] = observed
        if not isinstance(item.get('condition_delta_ja'), str) or not item['condition_delta_ja'].strip():
            raise ValueError(f'M3 supplementary Japanese condition delta is missing: {case_id}')
        indexed[case_id]['m3_case_review']['supplementary_evidence'] = item
    supplement_source = {
        'path': relative,
        'sha256': hashlib.sha256(raw).hexdigest(),
    }
    for case_id in seen:
        indexed[case_id]['m3_case_review']['supplementary_source'] = supplement_source


def load_final_replay(root, directory=FINAL_REPLAY, *, previous=None):
    """Read the candidate identified by the product inventory and verify every playlist ID."""
    summary = root / directory / 'summary.json'
    if not summary.exists():
        return None
    report = json.loads(summary.read_bytes(), object_pairs_hook=_unique_keys)
    registered_review = 'review_generation' in report
    review05 = directory in REVIEW05_LEGACY_REPLAYS or registered_review
    engines = json.loads((root/'cases/regression-inventories/index.json').read_bytes())['engines']
    build = engines[report['engine_sha256']]
    build = build.get('previous_sources', {}).get(report['source_zip_sha256'], build)
    inventory = repository_file(root, 'cases/regression-inventories/' + build['inventory']).read_bytes()
    if hashlib.sha256(inventory).hexdigest() != build['inventory_sha256']:
        raise ValueError('Incorrect candidate inventory digest')
    inv = json.loads(inventory)
    if (inv['engine_sha256'], inv['source_zip_sha256']) != (report['engine_sha256'], report['source_zip_sha256']):
        raise ValueError('Candidate source/runtime identity mismatch')
    ids = {'regression': set(inv['test_ids'])}
    for name, ledger, key in [('main', 'cases', 'case_id'), ('syntax', 'syntax', 'id'),
                              ('supplemental', 'supplemental-modes', 'id')]:
        ids[name] = {json.loads(line)[key] for line in (root/'cases'/f'{ledger}.jsonl').read_bytes().splitlines()}
    playlists = {}
    for name, expected in ids.items():
        metadata = report['playlists'][name]
        raw = (summary.parent / (name + '.jsonl')).read_bytes()
        if hashlib.sha256(raw).hexdigest() != metadata['ledger_sha256']:
            raise ValueError(f'{name}: candidate ledger digest mismatch')
        rows = [json.loads(line, object_pairs_hook=_unique_keys) for line in raw.splitlines()]
        indexed = {row['id']: row for row in rows}
        if len(indexed) != len(rows) or indexed.keys() != expected or len(rows) != metadata['count']:
            raise ValueError(f'{name}: candidate playlist membership mismatch')
        if review05:
            for row in rows:
                if (set(row['platforms']) != {'windows', 'linux'} or
                        any(not isinstance(result.get('outcome'), str) for result in row['platforms'].values())):
                    raise ValueError(f'{name}: invalid Windows/Linux outcome for {row["id"]}')
            if (name == 'main' and not registered_review and
                    sum('additional_observation' in row for row in rows) != 222):
                raise ValueError('review-05 must retain all 222 additional observation IDs')
            if name != 'regression':
                compatibility = metadata['native_compatibility']
                archived_expectations = summary.parent / 'native-expectations' / (name + '.jsonl')
                current_expectations = root / 'cases/native-expectations' / (name + '.jsonl')
                # Prior acceptance follows the observation definitions it actually used.
                selected = archived_expectations if archived_expectations.is_file() else current_expectations
                expectations = repository_file(root, selected.relative_to(root).as_posix()).read_bytes()
                if hashlib.sha256(expectations).hexdigest() != compatibility['expectations_sha256']:
                    raise ValueError(f'{name}: Native expectation digest mismatch')
                for platform in ('windows', 'linux'):
                    outcomes = Counter()
                    for row in rows:
                        comparison = row['native_compatibility'][platform]
                        if comparison['id'] != row['id'] or not comparison['conditions']:
                            raise ValueError(f'{name}: Native comparison case mismatch')
                        outcomes[comparison['outcome']] += 1
                    if outcomes != compatibility['outcome_counts'][platform]:
                        raise ValueError(f'{name}: Native comparison tally mismatch for {platform}')
        if (directory == REVIEW05_CURRENT_REPLAY or registered_review) and name == 'main':
            if registered_review and previous is None:
                previous = load_final_replay(root, REVIEW05_CURRENT_REPLAY)
            _attach_review05_evidence(root, report, rows, directory, previous)
            _attach_m3_review(root, directory, report, indexed)
        playlists[name] = ({key: _survey_observation(row) for key, row in indexed.items()}
                           if review05 and name == 'main' else indexed)
    gui = []
    if 'gui' in report:
        raw = (summary.parent/'gui.jsonl').read_bytes()
        if hashlib.sha256(raw).hexdigest() != report['gui']['ledger_sha256']:
            raise ValueError('GUI observation ledger digest mismatch')
        gui = [json.loads(line, object_pairs_hook=_unique_keys) for line in raw.splitlines()]
        if len({r['id'] for r in gui}) != len(gui) or len(gui) != report['gui']['count']:
            raise ValueError('Incomplete GUI observation index')
        if any(r['engine_sha256'] != report['engine_sha256'] for r in gui):
            raise ValueError('GUI observation from another build')
    followups = {}
    if 'initial_failures' in report:
        ref = report['initial_failures']
        raw = repository_file(root, directory + '/' + ref['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != ref['sha256']:
            raise ValueError('Incorrect formal follow-up digest')
        receipt = json.loads(raw, object_pairs_hook=_unique_keys)
        followups = receipt['initial_exceptions']
        expected = {k for k, row in playlists['regression'].items() if row['outcome'] in ('FAIL','ERROR')}
        if set(followups) != expected or any(row['initial']['outcome'] != playlists['regression'][k]['outcome']
                                             for k, row in followups.items()):
            raise ValueError('Initial exceptions differ from the full formal ledger')
        if (receipt['initial_source_zip_sha256'], receipt['corrected_source_zip_sha256']) != (
                report['source_zip_sha256'], report['distribution_source_zip_sha256']):
            raise ValueError('Different source revisions in the follow-up evidence')
    environment_followups = {}
    formal_counts = report['playlists']['regression'].get('outcome_counts', {})
    if directory == GUI_PERFORMANCE_REPLAY:
        expected_counts = {'PASS': 4091, 'SKIP': 8, 'ERROR': 2, 'FAIL': 0}
        if {key: formal_counts.get(key, 0) for key in expected_counts} != expected_counts:
            raise ValueError('Initial formal regression outcome counts changed')
        ref = report.get('formal_environment_followup')
        if ref:
            raw = repository_file(root, directory + '/' + ref['path']).read_bytes()
            if hashlib.sha256(raw).hexdigest() != ref['sha256']:
                raise ValueError('Incorrect environment follow-up digest')
            receipt = json.loads(raw, object_pairs_hook=_unique_keys)
            outcomes = receipt.get('outcomes', {})
            errors = {key for key, row in playlists['regression'].items()
                      if row['outcome'] == 'ERROR'}
            if (receipt.get('engine_sha256') != report['engine_sha256']
                    or set(outcomes) != errors or len(errors) != 2
                    or any(value != 'PASS' for value in outcomes.values())
                    or 'ComSpec' not in receipt.get('followup_condition', '')):
                raise ValueError('Environment follow-ups do not reconcile with initial ERROR rows')
            timestamp = receipt.get('recorded_at_utc')
            log = receipt.get('log')
            if timestamp is not None:
                if (not isinstance(timestamp, str) or not timestamp.endswith('Z')
                        or datetime.fromisoformat(timestamp.replace('Z', '+00:00')).utcoffset() is None
                        or not receipt.get('timestamp_basis')):
                    raise ValueError('Invalid rerun recording time or provenance')
            if log:
                path = directory + '/' + log['path']
                if hashlib.sha256(repository_file(root, path).read_bytes()).hexdigest() != log['sha256']:
                    raise ValueError('Incorrect environment follow-up log digest')
            ledger_ref = report['playlists']['regression']
            followups_path = directory + '/' + ref['path']
            ledger_path = directory + '/regression.jsonl'
            evidence = [
                {'path': followups_path, 'sha256': ref['sha256']},
                {'path': ledger_path, 'sha256': ledger_ref['ledger_sha256']},
            ]
            if log:
                evidence.append({'path': path, 'sha256': log['sha256']})
            line_by_id = {test_id: line for line, test_id in enumerate(playlists['regression'], 1)}
            for test_id, outcome in outcomes.items():
                environment_followups[test_id] = {
                    'test_id': test_id,
                    'initial_outcome': playlists['regression'][test_id]['outcome'],
                    'followup_outcome': outcome,
                    'engine_sha256': report['engine_sha256'],
                    'initial_source_zip_sha256': report['source_zip_sha256'],
                    'distribution_source_zip_sha256': report.get('distribution_source_zip_sha256'),
                    'initial_condition': receipt['initial_condition'],
                    'followup_condition': receipt['followup_condition'],
                    'followup_date': timestamp,
                    'timestamp_basis': receipt.get('timestamp_basis'),
                    'initial_ledger_line': line_by_id[test_id],
                    'evidence': evidence,
                }
    return {'gui': gui, 'formal_followups': followups,
            'environment_followups': environment_followups,
            'formal_outcome_counts': formal_counts,
            'distribution_source_zip_sha256': report.get('distribution_source_zip_sha256'),
            'engine_sha256': report['engine_sha256'], 'source_zip_sha256': report['source_zip_sha256'],
            'directory': directory, 'playlists': playlists, 'environments': report.get('environments'),
            'platform_results_basis': report.get('platform_results_basis', {})}


def load_preferred_review05(root):
    """Prefer the latest registered review, falling back to the prior review."""
    directories = registered_review05_directories(root)
    return load_final_replay(root, directories[-1]) if directories else None


def load_latest_formal(root):
    """Project the pinned full-suite receipts independently of Native replay history."""
    pointer = root / 'evidence/version-comparison-3.2.0/review06-latest-formal.json'
    if not pointer.is_file():
        pointer = root / 'evidence/version-comparison-3.2.0/review05-latest-formal.json'
    if not pointer.is_file():
        return None
    ref = json.loads(pointer.read_bytes(), object_pairs_hook=_unique_keys)
    summary = repository_file(root, ref['path']).read_bytes()
    if hashlib.sha256(summary).hexdigest() != ref['sha256']:
        raise ValueError('Incorrect formal summary digest')
    report = json.loads(summary, object_pairs_hook=_unique_keys)
    engine = report['engine_sha256']
    index = json.loads((root / 'cases/regression-inventories/index.json').read_bytes())
    entry = index['engines'][engine]
    entry = entry.get('previous_sources', {}).get(report['source_zip_sha256'], entry)
    inventory = repository_file(root, 'cases/regression-inventories/' + entry['inventory']).read_bytes()
    if hashlib.sha256(inventory).hexdigest() != entry['inventory_sha256'] or entry['inventory_sha256'] != report['inventory_sha256']:
        raise ValueError('Incorrect formal inventory digest')
    definition = json.loads(inventory, object_pairs_hook=_unique_keys)
    ids = definition['test_ids']
    if (ids != sorted(set(ids)) or len(ids) != entry['count'] or definition['engine_sha256'] != engine
            or definition['source_zip_sha256'] != report['source_zip_sha256']):
        raise ValueError('Incorrect formal build identity')
    rows = {cid: {'id': cid, 'platforms': {}} for cid in ids}
    artifact = report['official_archive']
    path = repository_file(root, artifact['path'])
    if hashlib.sha256(path.read_bytes()).hexdigest() != artifact['sha256']:
        raise ValueError('Incorrect formal archive digest')
    with ZipFile(path) as bundle:
        for host in ('windows', 'linux'):
            run = json.loads(bundle.read(host + '.json'), object_pairs_hook=_unique_keys)
            outcomes = Counter(item['outcome'] for item in run['results'].values())
            if (run['pyz_sha256'] != engine or run['suite'] != definition['suite']
                    or run['scope_manifest_sha256'] != definition['scope_manifest_sha256']
                    or run['release_additions_sha256'] != definition['release_additions_sha256']
                    or run['results'].keys() != rows.keys() or run['testsRun'] != len(rows)
                    or outcomes != Counter(report['formal_results'][host]) or outcomes != Counter(run['outcome_counts'])
                    or outcomes.keys() - {'PASS', 'FAIL', 'ERROR', 'SKIP'}):
                raise ValueError(f'Incorrect formal result on {host}')
            for cid, outcome in run['results'].items():
                rows[cid]['platforms'][host] = {
                    'outcome': outcome['outcome'],
                    'readback': {'reason': outcome['reason']} if 'reason' in outcome else {},
                }
        native = report.get('separate_native_check')
        if native:
            observed = json.loads(bundle.read('windows-native-opt-in.json'), object_pairs_hook=_unique_keys)
            if (native['platform'] != 'windows' or native['outcome'] != 'PASS'
                    or rows[native['id']]['platforms']['windows']['outcome'] != 'SKIP'
                    or observed['source_pyz_sha256'] != engine or observed['exit_code'] != 0
                    or not observed['desktop_closed'] or observed['input_sent']):
                raise ValueError('Incorrect separate Native run')
            rows[native['id']]['separate_native_check'] = native
    return {'engine_sha256': engine, 'source_zip_sha256': definition['source_zip_sha256'],
            'archive': artifact['path'], 'rows': rows}


SCOPED_ACCEPTANCE = 'evidence/version-comparison-3.2.0/scoped-acceptance'


def load_scoped_acceptance(root, historical):
    """Load focused measurements without projecting historical outcomes onto this build."""
    summary = root / SCOPED_ACCEPTANCE / 'summary.json'
    if not summary.is_file():
        return None
    if historical is None:
        raise ValueError('Missing historical full replay for scoped acceptance')
    report = json.loads(summary.read_bytes(), object_pairs_hook=_unique_keys)
    pin, source = report['engine_sha256'], report['source_zip_sha256']
    index = json.loads((root / 'cases/regression-inventories/index.json').read_bytes())
    entry = index['engines'][pin]
    entry = entry.get('previous_sources', {}).get(source, entry)
    inventory = repository_file(root, 'cases/regression-inventories/' + entry['inventory']).read_bytes()
    if hashlib.sha256(inventory).hexdigest() != entry['inventory_sha256']:
        raise ValueError('Incorrect scoped acceptance inventory digest')
    inv = json.loads(inventory)
    if (inv['engine_sha256'], inv['source_zip_sha256']) != (pin, source):
        raise ValueError('Scoped acceptance differs from its registered replay source')
    original = (root / FINAL_REPLAY / 'summary.json').read_bytes()
    if hashlib.sha256(original).hexdigest() != report['historical_summary_sha256']:
        raise ValueError('Different historical full-run summary')
    reasons = report['inheritance']
    if set(reasons) != set(historical['playlists']):
        raise ValueError('Inheritance must specify the scope for each playlist')
    for suite, rationale in reasons.items():
        if not all(isinstance(rationale.get(k), str) and rationale[k].strip() for k in ('ja','en')):
            raise ValueError(f'Missing inheritance rationale for {suite}')
    affected = report['affected_formal_ids']
    formal_ids = set(inv['test_ids'])
    if len(affected) != len(set(affected)) or not set(affected) <= formal_ids:
        raise ValueError('Unknown or duplicate affected formal ID')
    data = (summary.parent / 'results.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest() != report['results_sha256']:
        raise ValueError('Incorrect scoped results digest')
    rows = [json.loads(line, object_pairs_hook=_unique_keys) for line in data.splitlines()]
    if not rows or len(rows) != len({r['id'] for r in rows}):
        raise ValueError('Missing or duplicate focused result')
    observed_ids = set()
    verified = {}
    for row in rows:
        if (row['engine_sha256'], row['source_zip_sha256']) != (pin, source):
            raise ValueError('Focused result belongs to another build')
        if row['outcome'] not in ('PASS','FAIL','ERROR','SKIP') or not row.get('scope_ja') or not row.get('scope_en'):
            raise ValueError('Missing focused result outcome or scope')
        test_ids = row['formal_ids']
        if len(set(test_ids)) != len(test_ids) or not set(test_ids) <= set(affected):
            raise ValueError('Unlisted formal ID in focused result')
        observed_ids.update(test_ids)
        if not row['evidence']:
            raise ValueError('Focused result has no measured evidence')
        for ref in row['evidence']:
            path = ref['path']
            if path not in verified:
                verified[path] = hashlib.sha256(repository_file(root, path).read_bytes()).hexdigest()
            if verified[path] != ref['sha256']:
                raise ValueError('Incorrect focused evidence digest')
    formal = None
    if 'formal_comparison' in report:
        ref = report['formal_comparison']
        raw = repository_file(root, ref['ledger']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != ref['ledger_sha256']:
            raise ValueError('Incorrect full formal comparison ledger')
        if ref['engine_sha256'] == historical['engine_sha256']:
            raise ValueError('Duplicate historical full formal replay')
        outcomes = [json.loads(line, object_pairs_hook=_unique_keys) for line in raw.splitlines()]
        if len(outcomes) != len(formal_ids) or {r['id'] for r in outcomes} != formal_ids:
            raise ValueError('Measured formal comparison differs from the registered ID set')
        counts = {}
        for row in outcomes:
            if row['engine_sha256'] != ref['engine_sha256'] or row['outcome'] not in ('PASS','FAIL','SKIP','ERROR'):
                raise ValueError('Formal comparison has an incorrect engine or outcome')
            counts[row['outcome']] = counts.get(row['outcome'], 0) + 1
        if counts != {k:v for k,v in ref['outcome_counts'].items() if v}:
            raise ValueError('Formal comparison outcome counts differ')
        formal = {**ref, 'rows': outcomes}
    serial = None
    if 'serial_comparison' in report:
        ref = report['serial_comparison']
        raw = repository_file(root, ref['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != ref['sha256']:
            raise ValueError('Incorrect serial comparison digest')
        record = json.loads(raw, object_pairs_hook=_unique_keys)
        trials = record['serial_single_id_runs']
        case_id = record['official_id']
        if not formal or case_id not in observed_ids or [r['pyz_sha256'] for r in trials] != [formal['engine_sha256'], pin]:
            raise ValueError('Incorrect serial comparison case or builds')
        if any(r['id'] != case_id or r['attempts'] != 1 or r['outcome'] not in ('PASS','FAIL','ERROR','SKIP') for r in trials):
            raise ValueError('Incorrect serial comparison trial')
        serial = {'evidence':ref, 'id':case_id, 'trials':trials}
    host = None
    if 'status_host_receipt' in report:
        ref = report['status_host_receipt']
        data = repository_file(root, ref['path']).read_bytes()
        if hashlib.sha256(data).hexdigest() != ref['sha256']:
            raise ValueError('Incorrect status host measurement digest')
        host = json.loads(data, object_pairs_hook=_unique_keys)
        if host['matching_distribution_source_sha256'] != source:
            raise ValueError('Incorrect source for the measured GUI files')
        host = {'id':'gui-status-geometry', 'engine_sha256':host['engine_used_for_related_tests'],
                'matching_host_source_zip_sha256':source, 'evidence':ref, 'measurement':host}
    return {'directory': SCOPED_ACCEPTANCE, 'formal_comparison': formal, 'host_comparison': host, 'serial_comparison': serial, 'historical_directory': FINAL_REPLAY,
            'engine_sha256': pin, 'source_zip_sha256': source, 'results': rows,
            'historical_engine_sha256': historical['engine_sha256'],
            'historical_source_zip_sha256': historical['source_zip_sha256'],
            'inheritance': reasons, 'affected_formal_ids': affected,
            'unmeasured_affected_formal_ids': sorted(set(affected) - observed_ids)}
