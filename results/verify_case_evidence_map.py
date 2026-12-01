"""Verify the public case map, referenced bytes, partitions, and survey verdicts."""
from collections import Counter
from functools import cache
import gzip
import hashlib
import json
from pathlib import Path
from pathlib import PurePosixPath

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_bytes())


@cache
def check(path, digest):
    file = (ROOT / path).resolve()
    if not file.is_relative_to(ROOT) or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
        raise ValueError(f'Invalid file reference: {path}')


@cache
def check_record_pointer(path, pointer):
    if not isinstance(pointer, str) or (pointer and not pointer.startswith('/')):
        raise ValueError(f'Invalid evidence record pointer: {path}')
    value = load_record(path)
    if pointer:
        for token in pointer[1:].split('/'):
            token = token.replace('~1', '/').replace('~0', '~')
            value = value[int(token)] if isinstance(value, list) else value[token]


def scope_record_identifies_case(record, case_id):
    """Verify that a pinned scope record names this case directly."""
    path = record.get('path')
    digest = record.get('sha256')
    if not isinstance(path, str) or not isinstance(digest, str):
        return False
    check(path, digest)
    if PurePosixPath(path).suffix.lower() != '.json':
        return False
    document = load_record(path)
    return isinstance(document, dict) and document.get('case_id') == case_id


def case_ledger_scope_evidence(case_record, case_id):
    """Require a pinned, case-addressed record pointer in the case ledger."""
    if not isinstance(case_record, dict):
        return False
    links = case_record.get('evidence', {}).get('supplemental_links', [])
    pinned_paths = {link['path']: link['sha256'] for link in links
                    if isinstance(link, dict) and isinstance(link.get('path'), str)
                    and isinstance(link.get('sha256'), str)}
    for link in links:
        if not isinstance(link, dict):
            continue
        path = link.get('record_path')
        pointer = link.get('record_pointer')
        if not isinstance(path, str) or not isinstance(pointer, str) or not pointer.startswith('/'):
            continue
        parts = [part.replace('~1', '/').replace('~0', '~') for part in pointer[1:].split('/')]
        if case_id not in parts:
            continue
        digest = link.get('sha256') if link.get('path') == path else pinned_paths.get(path)
        if not isinstance(digest, str):
            continue
        check(path, digest)
        value = load_record(path)
        try:
            for part in parts:
                value = value[int(part)] if isinstance(value, list) else value[part]
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        if isinstance(value, dict) and value:
            return True
    return False


def validate_related_case_ids(case_id, related_case_ids, case_ids, *, has_case_scope_evidence=False):
    """Validate related IDs; an empty list needs separately pinned case scope."""
    if (case_id not in case_ids or not isinstance(related_case_ids, list)
            or any(not isinstance(related_id, str) for related_id in related_case_ids)
            or case_id in related_case_ids
            or len(related_case_ids) != len(set(related_case_ids))
            or not set(related_case_ids) <= case_ids
            or (not related_case_ids and not has_case_scope_evidence)):
        raise ValueError(f'Invalid related case IDs: {case_id}')


load_record = cache(load)


def load_case_audit(info, expected_digest, expected_records):
    path = info['path']
    if path != 'results/case-audit-public.jsonl.gz' or info['sha256'] != expected_digest:
        raise ValueError('Case audit bundle reference mismatch')
    check(path, info['sha256'])
    rows = []
    allowed_row_keys = {'case_id', 'verdict', 'inputs', 'outputs', 'evidence'}
    allowed_link_keys = {
        'availability', 'collection', 'path', 'pointer', 'record_path',
        'record_pointer', 'role', 'sha256', 'source', 'typed_target',
    }

    def check_evidence_path(value, digest=None):
        if (not isinstance(value, str) or '\\' in value
                or PurePosixPath(value).is_absolute() or '..' in PurePosixPath(value).parts):
            raise ValueError(f'Unsafe case audit evidence path: {value}')
        check(value, digest) if digest else check_exists(value)

    def check_exists(value):
        file = (ROOT / value).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            raise ValueError(f'Missing case audit evidence path: {value}')

    with gzip.open(ROOT / path, 'rt', encoding='utf-8') as source:
        for line in source:
            row = json.loads(line)
            if (set(row) != allowed_row_keys
                    or set(row['inputs']) != {'exact_byte_copies', 'config_files', 'data_files', 'fixtures'}
                    or set(row['outputs']) != {'Emuera', 'PyEmuera'}
                    or set(row['evidence']) != {'supplemental_links'}):
                raise ValueError('Unexpected case audit bundle fields')
            for refs in row['inputs'].values():
                for ref in refs:
                    if set(ref) != {'path', 'sha256', 'role', 'source'}:
                        raise ValueError('Unexpected case audit input fields')
            for engine in ('Emuera', 'PyEmuera'):
                if set(row['outputs'][engine]) != {'files'}:
                    raise ValueError('Unexpected case audit output fields')
                for ref in row['outputs'][engine]['files']:
                    if set(ref) != {'path', 'sha256', 'role', 'source'}:
                        raise ValueError('Unexpected case audit output reference fields')
            for link in row['evidence']['supplemental_links']:
                if not set(link) <= allowed_link_keys:
                    raise ValueError('Unexpected supplemental evidence fields')
                if 'path' in link:
                    check_evidence_path(link['path'], link.get('sha256'))
                record = link.get('record_path')
                pointer = link.get('record_pointer')
                if record is not None:
                    check_evidence_path(record)
                if pointer is not None:
                    if record is None:
                        raise ValueError('Evidence record pointer has no file')
                    check_record_pointer(record, pointer)
            rows.append(row)
    by_id = {row['case_id']: row for row in rows}
    if len(rows) != expected_records or len(by_id) != expected_records:
        raise ValueError('Case audit population differs')
    return by_id


def main():
    map_path = 'results/SURVEY_CASE_EVIDENCE_MAP.json'
    status = load('results/SURVEY_EVIDENCE_STATUS.json')
    check(map_path, status['map_sha256'])
    data = load(map_path)
    audit_info = data['case_audit']
    audit_by_id = load_case_audit(audit_info, status['case_audit_sha256'], status['cases'])
    raw_assets = data['raw_assets']
    priority_cases = {row['case_id']: row for row in json.loads(
        (ROOT / 'evidence/priority-182-readback-20261120/index.json').read_bytes())['cases']}
    recovery = load('evidence/priority-182-readback-20261120/original-output-recovery.json')
    archived_outputs = {
        (link['case_id'], link['engine'], row['path'], row['sha256'])
        for row in recovery['original_output_recovery']['files'] if 'path_redaction' not in row
        for link in row['case_side_links']
    }
    if len({tuple(x.items()) for x in raw_assets}) != len(raw_assets):
        raise ValueError('Duplicate raw asset registry entry')
    for asset in raw_assets:
        if not {'path', 'sha256', 'role', 'source'} <= set(asset):
            raise ValueError('Incomplete raw asset registry entry')
        check(asset['path'], asset['sha256'])
    survey = load(data['survey'])
    run_rows = load(data['run_output_index'])['cases']
    observations = load(data['public_observations'])['records']
    observation_indices = {row['id']: i for i, row in enumerate(observations)}
    if len(observation_indices) != len(observations):
        raise ValueError('Duplicate public observation ID')
    scenarios = survey['main_scenarios']
    if len(scenarios) != status['cases'] or len(survey['targets']) != status['targets']:
        raise ValueError('Survey totals differ')
    case_ids = {row['case_id'] for row in scenarios}
    case_ledger = {}
    with (ROOT / 'cases/cases.jsonl').open(encoding='utf-8') as source:
        for line in source:
            row = json.loads(line)
            if not isinstance(row, dict) or row.get('case_id') in case_ledger:
                raise ValueError('Duplicate or invalid case ledger record')
            case_ledger[row['case_id']] = row
    if set(case_ledger) != case_ids:
        raise ValueError('Case ledger population differs from survey')
    for case_id, related in load('results/related-case-observations.json').items():
        links = related['cases']
        check(related['source'], related['source_sha256'])
        has_case_scope_evidence = False
        for record in related.get('scope_records', []):
            check(record['path'], record['sha256'])
            if not links and record['path'] != related['source']:
                has_case_scope_evidence |= scope_record_identifies_case(record, case_id)
        if not links and not has_case_scope_evidence:
            has_case_scope_evidence = case_ledger_scope_evidence(case_ledger.get(case_id), case_id)
        validate_related_case_ids(case_id, links, case_ids,
                                  has_case_scope_evidence=has_case_scope_evidence)
    for digest, paths in data['input_paths_by_sha256'].items():
        for path in paths:
            check(path, digest)
    counts = Counter()
    run_indices = set()
    input_cases = 0
    output_counts = Counter()
    only_byte_match_cases = set()
    for i, (case, original) in enumerate(zip(data['cases'], scenarios, strict=True)):
        cid = case['case_id']
        if (cid != original['case_id'] or case['verdict'] != original['scenario_verdict']
                or case['targets'] != original['targets'] or case['survey_pointer'] != f'/main_scenarios/{i}'):
            raise ValueError(f'Scenario mismatch: {cid}')
        audit = audit_by_id[cid]
        recovered = case['recovered_evidence']
        if case['verdict'] != audit['verdict']:
            raise ValueError(f'Historical verdict changed: {cid}')
        expected_inputs = {'byte_match_only': audit['inputs'].get('exact_byte_copies', []),
                           'shared_inputs': [], 'case_linked_evidence': []}
        for field in ('config_files', 'data_files', 'fixtures'):
            for ref in audit['inputs'].get(field, []):
                group = ('shared_inputs' if 'shared' in ref['source'].lower()
                         or 'shared_batch' in ref['source'].lower()
                         else 'case_linked_evidence')
                expected_inputs[group].append(ref)
        recovered_inputs = {
            group: [{key: raw_assets[index][key] for key in ('path', 'sha256', 'role', 'source')}
                    for index in recovered['inputs'][group]]
            for group in expected_inputs
        }
        recovered_outputs = {engine: [
            {key: raw_assets[index][key] for key in ('path', 'sha256', 'role', 'source')}
            for index in recovered['outputs'][engine]]
                             for engine in ('Emuera', 'PyEmuera')}
        if recovered_inputs != expected_inputs:
            raise ValueError(f'Recovered inputs differ from audit: {cid}')
        if recovered_outputs != {engine: audit['outputs'][engine]['files']
                                 for engine in ('Emuera', 'PyEmuera')}:
            raise ValueError(f'Recovered outputs differ from audit: {cid}')
        for engine, ids in recovered['outputs'].items():
            for asset_id in ids:
                ref = raw_assets[asset_id]
                key = (cid, engine, ref['path'], ref['sha256'])
                if ref['source'] == 'priority_182_original_output' and key not in archived_outputs:
                    expected_assignment = 'byte_match_only_output'
                    output_counts['byte_match_only_links'] += 1
                    only_byte_match_cases.add(cid)
                else:
                    expected_assignment = 'case_linked_output'
                    output_counts['case_linked_links'] += 1
                if ref['assignment'] != expected_assignment:
                    raise ValueError(f'Output attribution differs from the recovery record: {cid}')
        if recovered['supplemental_links'] != audit['evidence'].get('supplemental_links', []):
            raise ValueError(f'Recovered provenance differs from audit: {cid}')
        receipt = recovered.get('frozen_array_readback')
        priority_case = priority_cases.get(cid)
        expected_readback = priority_case.get('recovered_array_readback') if priority_case else None
        if bool(receipt) != bool(expected_readback):
            raise ValueError(f'Frozen array receipt coverage differs: {cid}')
        if receipt:
            frozen_input = raw_assets[receipt['input']]
            frozen_outputs = {engine: [raw_assets[index] for index in ids]
                              for engine, ids in receipt['outputs'].items()}
            if not receipt['same_input_for_both_engines'] or not expected_readback['input']['same_input_for_both_engines']:
                raise ValueError(f'Frozen array input was not verified on both engines: {cid}')
            if (frozen_input['sha256'] != expected_readback['input']['sha256']
                    or frozen_outputs['Emuera'][0]['sha256'] != expected_readback['native']['log']['sha256']
                    or [item['sha256'] for item in frozen_outputs['PyEmuera']]
                    != [expected_readback['pyemuera']['stdout']['sha256'],
                        expected_readback['pyemuera']['stderr']['sha256']]
                    or receipt['receipt'] != expected_readback['receipt_reference']):
                raise ValueError(f'Frozen array receipt links differ: {cid}')
        inputs = case['input_hashes_with_public_copies']
        if any(not data['input_paths_by_sha256'][h] for h in inputs):
            raise ValueError(f'Missing public input: {cid}')
        input_cases += bool(inputs)
        index = observation_indices.pop(cid, None)
        if index is not None:
            obs = observations[index]
            if (case.get('public_observation_pointer') != f'/records/{index}'
                    or sorted({x['engine'] for x in obs['excerpts'] if x.get('text')}) != case.get('public_excerpt_sides')):
                raise ValueError(f'Observation mismatch: {cid}')
        elif 'public_observation_pointer' in case or 'public_excerpt_sides' in case:
            raise ValueError(f'Unexpected observation reference: {cid}')
        if 'run_output_index_pointer' in case:
            n = int(case['run_output_index_pointer'].removeprefix('/cases/'))
            run = run_rows[n]
            if n < 0 or case['run_output_index_pointer'] != f'/cases/{n}' or cid != run['case_id'] or n in run_indices:
                raise ValueError(f'Run index mismatch: {cid}')
            run_indices.add(n)
            for engine in ('Emuera', 'PyEmuera'):
                for f in run[engine]['files']:
                    check(f['path'], f['sha256'])
        else:
            sides = set(case['historical_reader_sides'])
            for engine, files in case['reviewed_public_files'].items():
                for f in files:
                    check(f['path'], f['sha256'])
                    sides.add(engine)
            if sorted(sides) != case['reviewed_sides']:
                raise ValueError(f'Engine coverage mismatch: {cid}')
            counts[str(len(sides))] += 1
    if (observation_indices or counts != status['reviewed_side_counts_in_saved_observations']
            or sum(counts.values()) != status['saved_observations']
            or run_indices != set(range(len(run_rows)))
            or len(run_indices) != status['other_scenarios_with_run_index']
            or input_cases != status['cases_with_public_input_byte_matches']):
        raise ValueError('Availability totals differ')
    scope = status['input_reference_scope']
    output_counts['byte_match_only_cases'] = len(only_byte_match_cases)
    if dict(output_counts) != status['output_provenance']:
        raise ValueError('Output attribution totals differ')
    if (audit_info['verified_unique_raw_paths'] != len({
            asset['path'] for asset in raw_assets
            if asset['assignment'] not in {
                'case_assigned_archived_engine_input', 'archived_native_array_output',
                'archived_pyemuera_array_stdout', 'archived_pyemuera_array_stderr'}
        })
            or status['verified_unique_raw_paths'] != len({asset['path'] for asset in raw_assets})
            or sum(len(case['recovered_evidence']['inputs']['byte_match_only']) for case in data['cases'])
            != scope['byte_match_only_links']
            or sum(len(case['recovered_evidence']['inputs']['shared_inputs']) for case in data['cases'])
            != scope['shared_input_links']
            or sum(len(case['recovered_evidence']['inputs']['case_linked_evidence']) for case in data['cases'])
            != scope['case_linked_evidence_links']
            or sum(len(files) for case in data['cases']
                   for files in case['recovered_evidence']['outputs'].values())
            != status['recovered_output_asset_links']
            or sum(len(case['recovered_evidence']['supplemental_links']) for case in data['cases'])
            != status['recovered_supplemental_links']
            or status['full_scenario_reproduction'] != 'not_established'
            or status['output_reference_union']['archived_array_output_files'] != 60):
        raise ValueError('Unique recovered path count differs')
    print(f'{len(scenarios)} scenarios verified; {input_cases} have indexed public input copies.')


if __name__ == '__main__':
    main()
