#!/usr/bin/env python3
"""Rebuild the evidence map from its bundled, privacy-filtered audit references."""
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT_BUNDLE = ROOT / 'results/case-audit-public.jsonl.gz'
PRIORITY_INDEX = ROOT / 'evidence/priority-182-readback-20261120/index.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    status_path = ROOT / 'results/SURVEY_EVIDENCE_STATUS.json'
    status = json.loads(status_path.read_bytes())
    audit_sha256 = digest(AUDIT_BUNDLE)
    with gzip.open(AUDIT_BUNDLE, 'rt', encoding='utf-8') as source:
        audit_rows = [json.loads(line) for line in source]
    map_path = ROOT / 'results/SURVEY_CASE_EVIDENCE_MAP.json'
    mapping = json.loads(map_path.read_bytes())
    # The audit is the input to this rebuild. Its previous digest pins are
    # derived outputs and may be stale precisely when this repair is needed.
    by_id = {row['case_id']: row for row in audit_rows}
    cases = {row['case_id']: row for row in mapping['cases']}
    if len(by_id) != len(audit_rows) or set(by_id) != set(cases):
        raise ValueError('Audit and map case populations differ or contain duplicates')

    verified_paths = {}
    audit_paths = set()
    raw_assets = []
    asset_ids = {}

    def intern(ref, assignment, provenance=None):
        asset = {key: ref[key] for key in ('path', 'sha256', 'role', 'source')}
        asset['assignment'] = assignment
        if provenance:
            asset['archive_member'] = provenance['archive_member']
            asset['archive_sha256'] = provenance['archive_sha256']
        key = tuple(asset.items())
        if key not in asset_ids:
            asset_ids[key] = len(raw_assets)
            raw_assets.append(asset)
        return asset_ids[key]

    priority = json.loads(PRIORITY_INDEX.read_bytes())
    priority_files = {item['file_id']: item for item in priority['exact_byte_public_files']}
    archived_outputs = {
        (row['case_id'], group['engine'],
         priority_files[file_id]['path'], priority_files[file_id]['sha256'])
        for row in priority['cases'] for group in row['original_output_matches']
        for file_id in group['archive_attributed_file_ids']
    }
    array_cases = {row['case_id']: row for row in priority['cases']
                   if row.get('recovered_array_readback')}
    audit_case_ids = set(by_id)
    if not set(array_cases) <= audit_case_ids:
        raise ValueError('Frozen array receipts contain cases absent from the survey map')
    linked_counts = {
        'byte_match_only_links': 0, 'shared_input_links': 0,
        'case_linked_evidence_links': 0, 'historical_output_links': 0,
        'archived_array_input_files': 0, 'archived_array_output_files': 0,
        'supplemental_links': 0,
    }
    shared_cases, indexed_cases = set(), set()
    byte_match_cases = set()
    byte_match_output_links = 0
    output_pairs, array_output_pairs = set(), set()
    for case_id, audit in by_id.items():
        input_groups = {'byte_match_only': [], 'shared_inputs': [], 'case_linked_evidence': []}
        for ref in audit['inputs'].get('exact_byte_copies', []):
            input_groups['byte_match_only'].append(intern(ref, 'byte_match_only'))
        for field in ('config_files', 'data_files', 'fixtures'):
            for ref in audit['inputs'].get(field, []):
                shared = 'shared' in ref['source'].lower() or 'shared_batch' in ref['source'].lower()
                category = 'shared_inputs' if shared else 'case_linked_evidence'
                input_groups[category].append(intern(ref, category))
                (shared_cases if shared else indexed_cases).add(case_id)
        outputs = {engine: list(audit['outputs'][engine].get('files', []))
                   for engine in ('Emuera', 'PyEmuera')}
        output_ids = {engine: [] for engine in ('Emuera', 'PyEmuera')}
        for engine, files in outputs.items():
            for ref in files:
                assignment = 'case_linked_output'
                key = (case_id, engine, ref['path'], ref['sha256'])
                if ref['source'] == 'priority_182_original_output' and key not in archived_outputs:
                    assignment = 'byte_match_only_output'
                    byte_match_cases.add(case_id)
                    byte_match_output_links += 1
                output_ids[engine].append(intern(ref, assignment))
                output_pairs.add((ref['path'], ref['sha256']))
        for ref in [ref for files in audit['inputs'].values() for ref in files] + [
                ref for files in outputs.values() for ref in files]:
            audit_paths.add(ref['path'])
            relative = Path(ref['path'])
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError(f'Unsafe evidence path for {case_id}: {ref["path"]}')
            if ref['path'] not in verified_paths:
                path = (ROOT / relative).resolve(strict=True)
                if not path.is_relative_to(ROOT) or not path.is_file():
                    raise ValueError(f'Evidence path escapes or is not a file: {ref["path"]}')
                verified_paths[ref['path']] = digest(path)
            actual = verified_paths[ref['path']]
            if actual != ref['sha256']:
                raise ValueError(f'Evidence hash mismatch for {case_id}: {ref["path"]}')
        original = cases[case_id]
        if original['verdict'] != audit['verdict']:
            raise ValueError(f'Historical verdict mismatch for {case_id}')
        original['recovered_evidence'] = {
            'inputs': input_groups,
            'outputs': output_ids,
            'supplemental_links': audit['evidence'].get('supplemental_links', []),
        }
        linked_counts['byte_match_only_links'] += len(input_groups['byte_match_only'])
        linked_counts['shared_input_links'] += len(input_groups['shared_inputs'])
        linked_counts['case_linked_evidence_links'] += len(input_groups['case_linked_evidence'])
        linked_counts['historical_output_links'] += sum(map(len, output_ids.values()))
        linked_counts['supplemental_links'] += len(original['recovered_evidence']['supplemental_links'])

        if case_id in array_cases:
            readback = array_cases[case_id]['recovered_array_readback']
            refs = [
                (readback['input'], 'case_assigned_archived_engine_input'),
                (readback['native']['log'], 'archived_native_array_output'),
                (readback['pyemuera']['stdout'], 'archived_pyemuera_array_stdout'),
                (readback['pyemuera']['stderr'], 'archived_pyemuera_array_stderr'),
            ]
            ids = []
            for ref, role in refs:
                normalized = {
                    'path': ref['path'], 'sha256': ref['sha256'], 'role': role,
                    'source': 'priority_182_frozen_array_receipt',
                }
                if ref['path'] not in verified_paths:
                    path = (ROOT / ref['path']).resolve(strict=True)
                    if not path.is_relative_to(ROOT) or not path.is_file():
                        raise ValueError(f'Frozen array file is missing or unsafe: {ref["path"]}')
                    verified_paths[ref['path']] = digest(path)
                if verified_paths[ref['path']] != ref['sha256']:
                    raise ValueError(f'Frozen array hash mismatch: {ref["path"]}')
                ids.append(intern(normalized, role, {
                    'archive_member': ref.get('archive_member', ref.get('native_run_input_member',
                        ref.get('pyemuera_run_input_member'))),
                    'archive_sha256': readback['archive_sha256'],
                }))
            original['recovered_evidence']['frozen_array_readback'] = {
                'input': ids[0], 'outputs': {'Emuera': [ids[1]], 'PyEmuera': ids[2:]},
                'same_input_for_both_engines': readback['input']['same_input_for_both_engines'],
                'receipt': readback['receipt_reference'],
                'native_input_member': readback['input']['native_run_input_member'],
                'pyemuera_input_member': readback['input']['pyemuera_run_input_member'],
            }
            linked_counts['archived_array_input_files'] += 1
            linked_counts['archived_array_output_files'] += 3
            for ref, _ in refs[1:]:
                array_output_pairs.add((ref['path'], ref['sha256']))

    mapping['raw_assets'] = raw_assets
    mapping['case_audit'] = {
        'path': AUDIT_BUNDLE.relative_to(ROOT).as_posix(),
        'sha256': audit_sha256,
        'records': len(audit_rows),
        'verified_unique_raw_paths': len(audit_paths),
    }
    map_path.write_bytes((json.dumps(mapping, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8'))
    status['case_audit_sha256'] = mapping['case_audit']['sha256']
    status['recovered_output_asset_links'] = linked_counts['historical_output_links']
    status['recovered_supplemental_links'] = linked_counts['supplemental_links']
    status['verified_unique_raw_paths'] = len(verified_paths)
    status['input_reference_scope'] = {
        'byte_match_only_cases': sum(bool(row['recovered_evidence']['inputs']['byte_match_only'])
                                     for row in cases.values()),
        'byte_match_only_links': linked_counts['byte_match_only_links'],
        'shared_input_cases': len(shared_cases),
        'shared_input_links': linked_counts['shared_input_links'],
        'case_linked_evidence_cases': len(indexed_cases),
        'case_linked_evidence_links': linked_counts['case_linked_evidence_links'],
        'verified_case_assigned_array_input_cases': linked_counts['archived_array_input_files'],
        'full_scenarios_reproduced': 0,
    }
    status['output_reference_union'] = {
        'case_audit_output_path_sha256_pairs': len(output_pairs),
        'archived_array_output_path_sha256_pairs': len(array_output_pairs),
        'union_path_sha256_pairs': len(output_pairs | array_output_pairs),
        'archived_array_output_files': linked_counts['archived_array_output_files'],
        'case_audit_output_links': linked_counts['historical_output_links'],
        'historical_priority_182_output_counts_remain_separate': True,
    }
    status['output_provenance'] = {
        'byte_match_only_cases': len(byte_match_cases),
        'byte_match_only_links': byte_match_output_links,
        'case_linked_links': linked_counts['historical_output_links'] - byte_match_output_links,
    }
    status['full_scenario_reproduction'] = 'not_established'
    # Refresh dependent pointers only after the map has reached its final bytes.
    status['map_sha256'] = digest(map_path)
    status_path.write_bytes((json.dumps(status, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8'))
    print(json.dumps({'cases': len(cases), **linked_counts,
                      'shared_input_cases': len(shared_cases),
                      'case_linked_evidence_cases': len(indexed_cases),
                      'unique_case_audit_output_blobs': len(output_pairs),
                      'unique_output_blobs_union_array_readback': len(output_pairs | array_output_pairs),
                      'deduplicated_raw_assets': len(raw_assets),
                      'verified_unique_raw_paths': len(verified_paths),
                      'case_audit_sha256': mapping['case_audit']['sha256']}, indent=2))


if __name__ == '__main__':
    main()
