#!/usr/bin/env python3
"""Focused regression checks for recovered raw evidence and historical verdicts."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class CaseAuditIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mapping = json.loads((ROOT / 'results/SURVEY_CASE_EVIDENCE_MAP.json').read_bytes())
        audit_path = ROOT / cls.mapping['case_audit']['path']
        with gzip.open(audit_path, 'rt', encoding='utf-8') as source:
            cls.audit = {row['case_id']: row for row in map(json.loads, source)}
        cls.cases = {row['case_id']: row for row in cls.mapping['cases']}
        cls.raw_assets = cls.mapping['raw_assets']

    def test_case_evidence_cli_keeps_old_and_followup_outputs_separate(self):
        def query(term):
            return subprocess.run([sys.executable, '-B', str(ROOT / 'tools/query.py'),
                                   '--case-evidence', term], cwd=ROOT.parent,
                                  capture_output=True, encoding='utf-8', check=False)

        result = query('opcont262_strcmp-ge')
        self.assertEqual(result.returncode, 0, result.stderr)
        row = json.loads(result.stdout)
        self.assertEqual(row['case_id'], 'OPCONT262_strcmp-ge')
        self.assertEqual(row['historical_verdict'], 'unverified')
        self.assertEqual(row['output_references'], {'Emuera': [], 'PyEmuera': []})
        self.assertEqual(row['related_case_observations']['cases'], ['OPCONT268_strcmp-ge'])
        followup = [link for link in row['supplemental_evidence']
                    if link['availability'] == 'corrected_observer_followup']
        self.assertEqual(len(followup), 3)
        self.assertTrue(all('/cases/OPCONT268_strcmp-ge/' in link['record_pointer'] for link in followup))
        for link in followup:
            raw = (ROOT / link['record_path']).read_bytes()
            self.assertEqual(link['record_sha256'], hashlib.sha256(raw).hexdigest())
            self.assertIn(link['record_pointer'].rsplit('/', 1)[1],
                          json.loads(raw)['cases']['OPCONT268_strcmp-ge']['first_line_1_based'])

        for case, pointer in (('DECL28', ''), ('ARGBOUND245_empty', None)):
            result = query(case)
            self.assertEqual(result.returncode, 0, result.stderr)
            links = json.loads(result.stdout)['supplemental_evidence']
            link = next(link for link in links if link.get('record_path')
                        and link.get('record_pointer') == pointer)
            self.assertEqual(link['record_sha256'],
                             hashlib.sha256((ROOT / link['record_path']).read_bytes()).hexdigest())

        result = query('OPCONT268_strcmp-ge')
        self.assertEqual(result.returncode, 0, result.stderr)
        row = json.loads(result.stdout)
        self.assertEqual(row['historical_verdict'], 'different_scoped')
        self.assertTrue(all(row['output_references'].values()))

        result = query('PRINTW01')
        self.assertEqual(result.returncode, 0, result.stderr)
        records = json.loads(result.stdout)['indexed_records']
        self.assertEqual(records['public_observations']['pointer'], '/records/0')
        self.assertIn('sha256', records['run_output_index'])

        result = query('NOT_A_REGISTERED_CASE_ID')
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIsNone(json.loads(result.stdout))

    def test_related_only_case_exposes_followup_without_backfilling(self):
        result = subprocess.run(
            [sys.executable, '-I', '-B', str(ROOT / 'tools/query.py'),
             '--case-evidence', 'CASE289_ABORT_DEC_NONLVALUE_RAW_TEXT_SERIALIZATION'],
            cwd=ROOT.parent, capture_output=True, encoding='utf-8', check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        row = json.loads(result.stdout)
        self.assertEqual(row['historical_verdict'],
                         self.cases[row['case_id']]['verdict'])
        self.assertEqual(row['output_references'], {'Emuera': [], 'PyEmuera': []})
        expected_history = self.cases[row['case_id']]['recovered_evidence']['supplemental_links']
        self.assertEqual(len(expected_history), 3)
        paired, ja, en = row['supplemental_evidence'][:len(expected_history)]
        self.assertEqual(paired['source'], 'paired_launch_replay')
        self.assertEqual(paired['record_pointer'], '/cases/' + row['case_id'])
        paired_bytes = (ROOT / paired['record_path']).read_bytes()
        self.assertEqual(paired['record_sha256'], hashlib.sha256(paired_bytes).hexdigest())
        followup = json.loads(paired_bytes)['cases'][row['case_id']]
        self.assertEqual(followup['historical_verdict'], 'blocked')
        self.assertEqual(followup['comparison']['summary']['new_observation_id'],
                         'CASE289_DEC_NONLVALUE_NEW_EXACT')
        expected_guides = ('README.ja.md', 'README.md')
        for guide, name in zip((ja, en), expected_guides):
            self.assertEqual(guide['source'], 'portable_execution_route')
            self.assertEqual(guide['path'], 'evidence/dec-nonlvalue-exact-followup/' + name)
            self.assertEqual(guide['sha256'], hashlib.sha256((ROOT / guide['path']).read_bytes()).hexdigest())
        link = row['related_case_observations']
        self.assertEqual(link['cases'], ['OPISOLATED264_dec-nonlvalue'])
        self.assertEqual(link['source_sha256'],
                         hashlib.sha256((ROOT / link['source']).read_bytes()).hexdigest())

    def test_case_evidence_cli_reads_and_verifies_current_ledger_assets(self):
        spec = importlib.util.spec_from_file_location('survey_query', ROOT / 'tools/query.py')
        query = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(query)
        for axis in ('WIDTH', 'HEIGHT'):
            case_id = f'CLASSIC243_CLIENT{axis}_state'
            row = query._case_evidence(case_id.lower(), ROOT)
            self.assertEqual(row['historical_verdict'], 'unverified')
            link, = [link for link in row['supplemental_evidence']
                     if link.get('collection') == 'classic243-geometry']
            self.assertEqual(link['record_pointer'], '/cases/' + case_id)
            self.assertIsInstance(link['preview'], str)
            asset, = link['observation_files']
            receipt = ROOT / asset['path']
            self.assertEqual(receipt.name, 'geometry-receipt.zip')
            self.assertEqual(asset['sha256'], hashlib.sha256(receipt.read_bytes()).hexdigest())

        original_read = Path.read_bytes

        def read_with_tampered_receipt(path):
            data = original_read(path)
            return data[:-1] + bytes([data[-1] ^ 1]) if path == receipt else data

        with patch.object(Path, 'read_bytes', read_with_tampered_receipt):
            with self.assertRaisesRegex(ValueError, 'failed integrity verification'):
                query._case_evidence(case_id, ROOT)

    def test_native_gui_phase_crops_match_their_recorded_logs(self):
        index = json.loads((ROOT / 'evidence/graphics-gui-phases-20261125/index.json').read_bytes())
        runner = ROOT / index['case_runner']['path']
        self.assertEqual(hashlib.sha256(runner.read_bytes()).hexdigest(), index['case_runner']['sha256'])
        spec = importlib.util.spec_from_file_location('graphics_replay', runner)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def raw_asset(ref):
            raw = (ROOT / ref['path']).read_bytes()
            self.assertEqual(len(raw), ref['bytes'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), ref['sha256'])
            return raw

        phases = {}
        for case_id, case in index['cases'].items():
            self.assertTrue(case['repeat_crop_and_log_bytes_equal'])
            self.assertFalse(case['native_natural_exit_observed'])
            self.assertEqual(len(case['phases']), 3)
            previous_end = ''
            phases[case_id] = []
            for phase in case['phases']:
                with self.subTest(case=case_id, marker=phase['marker']):
                    self.assertLess(previous_end, phase['capture_started_utc'])
                    self.assertLess(phase['capture_started_utc'], phase['capture_finished_utc'])
                    previous_end = phase['capture_finished_utc']
                    crop = raw_asset(phase['crop'])
                    log = raw_asset(phase['log']).decode('utf-16').splitlines()
                    self.assertEqual(log.count(phase['marker']), 1)
                    measured = module.color_counts(crop)
                    self.assertEqual(measured, phase['counts'])
                    phases[case_id].append(measured)

        background = phases['gui-background-clear-01']
        self.assertEqual([(p['red_pixels'], p['green_pixels']) for p in background],
                         [(4800, 4792), (0, 4800), (0, 0)])
        position = phases['gui-sprite-position-01']
        self.assertEqual([p['red_bbox_xyxy_inclusive'][0] for p in position], [20, 50, 25])

    def test_shared_stderr_aliases_are_distinct_from_case_attributed_outputs(self):
        case = self.cases['PRINTPALAM_ZERO_COLUMN_WRAP_20261114']
        raw = [self.raw_assets[i] for i in case['recovered_evidence']['outputs']['PyEmuera']]
        aliases = [r for r in raw if r['assignment'] == 'byte_match_only_output']
        attributed = [r for r in raw if r['assignment'] == 'case_linked_output']
        stderr, = [r for r in attributed if r['role'] == 'public-01/verified.stderr.bin']
        stdout, = [r for r in attributed if r['role'] == 'public-01/verified.stdout.bin']
        self.assertGreater(len(aliases), 1)
        self.assertEqual({r['sha256'] for r in aliases}, {stderr['sha256']})
        self.assertNotEqual(stdout['sha256'], stderr['sha256'])

    def test_bundled_audit_is_minimal_relative_and_pinned(self):
        info = self.mapping['case_audit']
        self.assertEqual(info['path'], 'results/case-audit-public.jsonl.gz')
        bundle = (ROOT / info['path']).read_bytes()
        digest = hashlib.sha256(bundle).hexdigest()
        status = json.loads((ROOT / 'results/SURVEY_EVIDENCE_STATUS.json').read_bytes())
        self.assertEqual(info['sha256'], digest)
        self.assertEqual(status['case_audit_sha256'], digest)
        self.assertEqual(len(self.audit), status['cases'])
        self.assertEqual(set(next(iter(self.audit.values()))),
                         {'case_id', 'verdict', 'inputs', 'outputs', 'evidence'})
        self.assertEqual(set(next(iter(self.audit.values()))['inputs']),
                         {'exact_byte_copies', 'config_files', 'data_files', 'fixtures'})
        self.assertEqual(set(next(iter(self.audit.values()))['outputs']), {'Emuera', 'PyEmuera'})
        text = gzip.decompress(bundle).decode('utf-8')
        self.assertNotRegex(text, r'case-audit\.jsonl')
        self.assertNotRegex(text, r'(?i)(?:[a-z]:\\|\\\\\?\\)')
        for row in self.audit.values():
            for refs in row['inputs'].values():
                for ref in refs:
                    path = PurePosixPath(ref['path'])
                    self.assertFalse(path.is_absolute() or '..' in path.parts or '\\' in ref['path'])
            for engine in ('Emuera', 'PyEmuera'):
                for ref in row['outputs'][engine]['files']:
                    path = PurePosixPath(ref['path'])
                    self.assertFalse(path.is_absolute() or '..' in path.parts or '\\' in ref['path'])

    def test_inputs_are_partitioned_and_verdicts_remain_historical(self):
        for case_id in ('SRCORDER01', 'BADMATCH01', 'COVCONVERT02'):
            case = self.cases[case_id]
            audit = self.audit[case_id]
            evidence = case['recovered_evidence']
            self.assertEqual(case['verdict'], audit['verdict'])
            self.assertEqual(set(evidence['inputs']),
                             {'byte_match_only', 'shared_inputs', 'case_linked_evidence'})
            refs = [self.raw_assets[index] for ids in evidence['inputs'].values() for index in ids]
            refs += [self.raw_assets[index] for files in evidence['outputs'].values() for index in files]
            self.assertEqual(evidence['supplemental_links'],
                             audit['evidence']['supplemental_links'])
            self.assertTrue(all(ref['role'] and ref['source'] and ref['sha256'] for ref in refs))

    def test_times_original_no_yes_conditions_are_reachable_from_audit_without_rewriting_history(self):
        case_id = 'TIMES_DESTINATION_SIDE_EFFECT_20261114'
        audit = self.audit[case_id]
        self.assertEqual(audit['verdict'], 'different_scoped')
        self.assertEqual([ref['sha256'] for ref in audit['inputs']['config_files']],
                         ['f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc'])
        [link] = audit['evidence']['supplemental_links']
        self.assertEqual(link['record_pointer'], '/cases/' + case_id)
        direct_path = ROOT / link['path']
        self.assertEqual(hashlib.sha256(direct_path.read_bytes()).hexdigest(), link['sha256'])
        record = json.loads(direct_path.read_bytes())['cases'][case_id]
        self.assertEqual([row['condition'] for row in record['observations']],
                         ['TimesNotRigorousCalculation=NO', 'TimesNotRigorousCalculation=YES'])
        self.assertEqual([row['input_sha256']['emuera.config'] for row in record['observations']], [
            'f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc',
            '3abb2ce84cc233a6300402bfba4d726c8b5cc5cc046c3e3917bc3ee19a700fa8'])

    def test_frozen_array_inputs_and_outputs_have_separate_union_counts(self):
        status = json.loads((ROOT / 'results/SURVEY_EVIDENCE_STATUS.json').read_bytes())
        links = {key: 0 for key in ('byte_match_only', 'shared_inputs', 'case_linked_evidence')}
        historical, archived = set(), set()
        for row in self.mapping['cases']:
            evidence = row['recovered_evidence']
            for key, refs in evidence['inputs'].items():
                links[key] += len(refs)
            for indices in evidence['outputs'].values():
                for i in indices:
                    ref = self.raw_assets[i]
                    historical.add((ref['path'], ref['sha256']))
            if 'frozen_array_readback' in evidence:
                for indices in evidence['frozen_array_readback']['outputs'].values():
                    for i in indices:
                        ref = self.raw_assets[i]
                        archived.add((ref['path'], ref['sha256']))
        counts = status['input_reference_scope']
        self.assertEqual(counts['byte_match_only_links'], links['byte_match_only'])
        self.assertEqual(counts['shared_input_links'], links['shared_inputs'])
        self.assertEqual(counts['case_linked_evidence_links'], links['case_linked_evidence'])
        self.assertEqual(status['input_reference_scope']['verified_case_assigned_array_input_cases'], 20)
        self.assertEqual(status['full_scenario_reproduction'], 'not_established')
        self.assertEqual(status['output_reference_union']['archived_array_output_files'], 60)
        self.assertEqual(len(archived), 60)
        self.assertEqual(status['output_reference_union']['union_path_sha256_pairs'], len(archived | historical))
        cases = {row['case_id']: row for row in self.mapping['cases']}
        for case_id in ('SUMARRREVERSE', 'MAXARREMPTY'):
            receipt = cases[case_id]['recovered_evidence']['frozen_array_readback']
            self.assertTrue(receipt['same_input_for_both_engines'])
            self.assertEqual(len(receipt['outputs']['Emuera']), 1)
            self.assertEqual(len(receipt['outputs']['PyEmuera']), 2)

    def test_scalar_recovered_logs_match_each_recorded_run(self):
        base = ROOT / 'evidence/scalar-functions-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(set(cases), {'COLORNAMEBASE01', 'SAVENOSBASE01', 'SIGNBASE01',
                                     'LIMITBASE01', 'GETBITBASE01', 'INRANGEBASE01'})
        for case_id, record in cases.items():
            with self.subTest(case=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'matched_scoped')
                self.assertEqual(record['historical_verdict'], 'matched_scoped')
                self.assertFalse(record['historical_native']['native_natural_exit_observed'])
                self.assertEqual(record['public_pyz_replay']['exit_code'], 0)
                for engine, refs in record['outputs'].items():
                    ref, = refs
                    raw = (base / ref['file']).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), ref['sha256'])
                    self.assertEqual(ref['sha256'], record['public_pyz_replay']['log_sha256'])
                    self.assertIn(f"RESULT={record['observed_result']}", raw.decode('utf-16').splitlines())
                    self.assertIn(ref['sha256'], {ref['sha256'] for ref in self.audit[case_id]['outputs'][engine]['files']})

    def test_doloop_and_swap_preserve_engine_observations(self):
        base = ROOT / 'evidence/loop-and-stopped-state-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        loop, swap = (cases[cid] for cid in
                      ('DOLOOP259_BREAK_SUPPRESSION', 'SWAP_STOPPED_STATE_DIRECT_READBACK_20261116'))
        for case in (loop, swap):
            self.assertEqual(case['historical_verdict'], 'matched_scoped')
            for refs in case['outputs'].values():
                for ref in refs:
                    raw = (base / ref['file']).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), ref['sha256'])
        loop_hashes = {run['outputlog_sha256'] for run in loop['archived_runs']}
        self.assertEqual(len(loop['archived_runs']), 3)
        self.assertEqual(len(loop_hashes), 1)
        self.assertEqual(len(loop['new_cli_replays']), 2)
        for replay in loop['new_cli_replays'].values():
            self.assertEqual(replay['exit_code'], 0)
            self.assertIn(replay['log_sha256'], loop_hashes)
        self.assertEqual(swap['archived_runs']['swap-error']['selected_cells'], {'D:0': 11, 'D:1': 22})
        self.assertEqual(swap['archived_runs']['swap-control']['selected_cells'], {'D:0': 22, 'D:1': 11})
        self.assertFalse(swap['archived_runs']['swap-error']['native_exit_observed'])

    def test_oneinput_empty_and_convert_have_exact_historical_outputs(self):
        oneinput_base = ROOT / 'evidence/oneinput-empty-historical'
        oneinput_index = json.loads((oneinput_base / 'index.json').read_bytes())
        retry = oneinput_index['cases']['ONEINPUT_EMPTY_RETRY_20261114']
        self.assertEqual(retry['input_tape_hex'], '0a380a')
        self.assertEqual(len(retry['new_cli_replays']), 2)
        for ref in retry['outputs']['Emuera']:
            log = (oneinput_base / ref['file']).read_bytes()
            self.assertEqual(hashlib.sha256(log).hexdigest(), ref['sha256'])
            self.assertIn('AFTER_ONEINPUT', log.decode('utf-16').splitlines())
        convert_base = ROOT / 'evidence/convert-order-historical'
        cases = json.loads((convert_base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 5)
        for case_id, record in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'different_scoped')
                self.assertEqual(record['pyemuera_3_1_0_accepted_pyz_replay']['outcome'], 'passed')
                for engine, refs in record['outputs'].items():
                    audit_hashes = {f['sha256'] for f in self.audit[case_id]['outputs'][engine]['files']}
                    for ref in refs:
                        raw = (convert_base / ref['file']).read_bytes()
                        self.assertEqual(hashlib.sha256(raw).hexdigest(), ref['sha256'])
                        self.assertIn(ref['sha256'], audit_hashes)

    def test_skipdisp_nesting_references_original_runs(self):
        base = ROOT / 'evidence/skipdisp-nesting-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 2)
        for case_id, record in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'different_scoped')
                self.assertEqual(record['accepted_product_replay']['outcome'], 'passed')
                self.assertEqual(set(record['runs']), {'native-01', 'native-02', 'public-01'})
                self.assertIsNone(record['runs']['native-01']['exit_code'])
                native = record['outputs']['Emuera']
                self.assertEqual(native[0]['sha256'], native[1]['sha256'])
                for refs in record['outputs'].values():
                    for ref in refs:
                        self.assertEqual(hashlib.sha256((base / ref['file']).read_bytes()).hexdigest(), ref['sha256'])

    def test_scalar_followups_and_csv_gates_index_engine_logs(self):
        for folder, count in (('scalar-functions-followup-historical', 8),
                              ('csv-numeric-gates-historical', 14)):
            base = ROOT / 'evidence' / folder
            cases = json.loads((base / 'index.json').read_bytes())['cases']
            self.assertEqual(len(cases), count)
            for case_id, record in cases.items():
                with self.subTest(case_id=case_id):
                    self.assertEqual(self.audit[case_id]['verdict'], 'matched_scoped')
                    for engine, refs in record['outputs'].items():
                        for ref in refs:
                            raw = (base / ref['file']).read_bytes()
                            self.assertEqual(hashlib.sha256(raw).hexdigest(), ref['sha256'])
                            self.assertIn(ref['sha256'], {
                                item['sha256'] for item in self.audit[case_id]['outputs'][engine]['files']
                            })
                    if 'public_pyz_replay' in record:
                        self.assertEqual(record['public_pyz_replay']['exit_code'], 0)
                        self.assertEqual(record['public_pyz_replay']['log_sha256'],
                                         record['outputs']['Emuera'][0]['sha256'])
                    else:
                        self.assertEqual(len(record['runs']), 3)
                        self.assertEqual(len(record['auxiliary_native_launcher_stderr']), 2)

    def test_level_boundaries_keep_historical_returns_and_fatal_stops(self):
        base = ROOT / 'evidence/level-threshold-boundaries-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 4)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'different_scoped')
                native = case['runs']['native-01']
                baseline = case['runs']['public-01']
                self.assertTrue(baseline['done_reached'])
                self.assertEqual(native['table_size'], 1000)
                if case['maxlevel_expression'] == '-1':
                    self.assertEqual(native['return_observed'], -1)
                    self.assertEqual(baseline['return_observed'], 0)
                    self.assertEqual(case['accepted_3_1_replay']['current_exit'], 0)
                else:
                    self.assertFalse(native['done_reached'])
                    self.assertTrue(native['native_fatal_target_reached'])
                    self.assertEqual(case['accepted_3_1_replay']['native_stop_line'], 10)
                    self.assertEqual(case['accepted_3_1_replay']['current_exit'], 1)
                for rows in case['outputs'].values():
                    for row in rows:
                        raw = (base / row['file']).read_bytes()
                        self.assertEqual(hashlib.sha256(raw).hexdigest(), row['sha256'])

    def test_historical_basic_functions_keep_both_results_and_old_verdicts(self):
        base = ROOT / 'evidence/basic-functions-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 8)
        differences = {
            'GETNUMCASE01': ('RESULT=1', 'RESULT=0'),
            'INRANGEARRAYBASE01': ('RESULT=3', 'RESULT=4'),
        }
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                old_logs = {}
                for engine, refs in case['outputs'].items():
                    ref, = refs
                    raw = (base / ref['file']).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), ref['sha256'])
                    old_logs[engine] = raw
                self.assertEqual(self.audit[case_id]['verdict'], case['historical_verdict'])
                if case_id in differences:
                    self.assertEqual(case['historical_verdict'], 'different_scoped')
                    for engine, expected in zip(('Emuera', 'PyEmuera'), differences[case_id]):
                        self.assertIn(expected, old_logs[engine].decode('utf-16').splitlines())
                else:
                    self.assertEqual(old_logs['Emuera'], old_logs['PyEmuera'])
                self.assertEqual(case['public_pyz_replay']['log_sha256'],
                                 hashlib.sha256(old_logs['PyEmuera']).hexdigest())

    def test_csv_field_diagnostics_keep_original_marker_and_stop_evidence(self):
        base = ROOT / 'evidence/csv-numeric-fields-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 18)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'matched_scoped')
                self.assertTrue(case['fatal'])
                self.assertTrue(all(run['targets'][0]['postfatal_state'] == 'UNOBSERVED'
                                    for run in case['runs']))
                self.assertEqual({run['stop']['line'] for run in case['runs']}, {52})
                self.assertTrue(all(run['markers'] == case['runs'][0]['markers']
                                    for run in case['runs']))
                self.assertEqual(len(case['outputs']['Emuera']), 2)
                self.assertEqual(len(case['outputs']['PyEmuera']), 2)
                for engine, refs in case['outputs'].items():
                    for ref in refs:
                        rel = (base / ref['file']).relative_to(ROOT).as_posix()
                        self.assertIn(rel, {r['path'] for r in self.audit[case_id]['outputs'][engine]['files']})

    def test_readback_of_selected_runtime_observations(self):
        base = ROOT / 'evidence/misc-runtime-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 4)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], case['historical_verdict'])
                self.assertTrue(all(case['outputs'].values()))
                for refs in case['outputs'].values():
                    for ref in refs:
                        self.assertEqual(hashlib.sha256((base / ref['file']).read_bytes()).hexdigest(),
                                         ref['sha256'])
        self.assertEqual(cases['KANALITERAL213_STANDALONE']['comparison'],
                         {'standalone_native': 'U+FF71', 'standalone_public': 'U+3042'})
        self.assertEqual(cases['POWERNEGEXP']['comparison']['public_pyz']['output_marker'], 'VALUE=0')
        inputs = cases['ONEINPUT_FOLLOWUP_NEXT_INPUT_20261114']['comparison']
        self.assertEqual((inputs['input_sequence'], inputs['oneinput_result'],
                          inputs['following_input_result']), (['57', '8'], 5, 8))
        numeric = cases['NUM_ASSIGN_STOPPED_STATE_CONTROL_20261116']['comparison']
        self.assertEqual((numeric['native_before'], numeric['native_after'], numeric['py_after']),
                         ([31, 47], [7, 9], [7, 9]))

    def test_operand_order_and_guard_records_keep_original_scope(self):
        base = ROOT / 'evidence/operand-and-guard-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 4)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], case['historical_verdict'])
                for engine, refs in case['outputs'].items():
                    self.assertTrue(refs, engine)
                    for ref in refs:
                        self.assertEqual(hashlib.sha256((base / ref['file']).read_bytes()).hexdigest(),
                                         ref['sha256'])
        op = cases['OPCOUNT1_REPEAT_INT_STR_ONE']['comparison']
        self.assertEqual(op['native_result']['events'], ['RIGHT A=1 B=2', 'STRLEFT A=2 B=21'])
        self.assertEqual(op['native_result']['events'], op['pyemuera_result']['events'])
        self.assertTrue(op['native_result']['done'])
        self.assertFalse(op['pyemuera_result']['done'])
        stain = cases['RESET_STAIN_NEGATIVE_AND_CHARANUM_GUARDS_20261115']['comparison']
        self.assertEqual({row['argument'] for row in stain['conditions']}, {'-1', 'CHARANUM'})
        self.assertEqual(len(cases['FIND_BOUNDARY_NORMAL_REMAINING_20261115']['comparison']['observations']), 27)
        self.assertEqual({len(rows) for rows in
                          cases['ARRAY_BOUNDARY_NORMAL_CORRECTED_20261115']['comparison']['observations'].values()}, {6})

    def test_ref_and_scalar_cases_expose_both_historical_results(self):
        base = ROOT / 'evidence/refs-and-scalar-guards-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 6)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'matched_scoped')
                for engine, refs in case['outputs'].items():
                    self.assertTrue(refs, engine)
                    for ref in refs:
                        self.assertEqual(hashlib.sha256((base / ref['file']).read_bytes()).hexdigest(),
                                         ref['sha256'])
                if case_id.startswith('REF_'):
                    self.assertEqual(len(case['runs']), 3)
                    self.assertGreater(case['scoped_diagnostic_line'], 0)
        self.assertEqual(cases['GETCONFIGNUM01']['comparison']['native_result'], '3')
        self.assertTrue(cases['STRLENS01']['comparison']['byte_identical'])

    def test_earlier_search_order_cases_keep_case_specific_native_readback(self):
        base = ROOT / 'evidence/match-find-order-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(set(cases), {'MATCHORDER01', 'MATCHORDER02', 'FINDORDER01'})
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'different_scoped')
                for ref in case['inputs'] + sum(case['outputs'].values(), []):
                    self.assertEqual(hashlib.sha256((base / ref['file']).read_bytes()).hexdigest(),
                                     ref['sha256'])
                self.assertEqual(case['public_fixture_inventory'], {
                    f'ERB/{case_id}.ERB': case['inputs'][0]['sha256']})
        self.assertEqual(cases['MATCHORDER02']['comparison'], {
            'stop_line_both': 5, 'native_value_helper_marker': False, 'pyemuera_value_helper_marker': True,
        })
        self.assertEqual(cases['MATCHORDER01']['comparison']['pyemuera_3_0'], 'RESULT=0,AFTER=2')
        self.assertEqual(cases['FINDORDER01']['comparison']['pyemuera_3_0'], 'RESULT=-1,AFTER=2')

    def test_print_wait_resumption_keeps_replay_separate_from_original(self):
        base = ROOT / 'evidence/printwait-resumption-followup'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(set(cases), {'PRINTVKWC15', 'PRINTVDWC15'})
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                audit = self.audit[case_id]
                self.assertEqual(audit['verdict'], 'unverified')
                self.assertEqual(audit['outputs']['Emuera']['files'], [])
                self.assertTrue(audit['outputs']['PyEmuera']['files'])
                self.assertEqual(case['followup']['observed_result'], 'matched_scoped')
                paths = {ref['path'] for ref in audit['evidence']['supplemental_links']
                         if ref['availability'] == 'corrected_observer_followup'}
                marker = case_id[:-3]
                for ref in case['followup_outputs']['Emuera']:
                    file = base / ref['file']
                    self.assertIn(file.relative_to(ROOT).as_posix(), paths)
                    text = file.read_text(encoding='utf-16')
                    self.assertIn(f'BEFORE_EMPTY_{marker}', text)
                    self.assertEqual(f'AFTER_EMPTY_{marker}' in text, '-after.log' in file.name)
                for run in case['followup']['native']:
                    self.assertEqual(run['input'], 'Enter')
                    self.assertFalse(run['global_keyboard_events'])
                    self.assertTrue(run['desktop_closed'])
                    self.assertTrue(run['cleanup_wait_ok'])

    def test_return_and_arraymsort_saved_case_results(self):
        base = ROOT / 'evidence/return-msort-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 12)
        self.assertEqual(sum(cid.startswith('MSORT_CURRENT_') for cid in cases), 6)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                audit = self.audit[case_id]
                self.assertEqual(audit['verdict'], 'matched_scoped')
                self.assertEqual(len(case['runs']), 3)
                self.assertTrue(all(run['inputs'] == case['runs'][0]['inputs'] for run in case['runs']))
                for engine, refs in case['outputs'].items():
                    bound = {ref['path'] for ref in audit['outputs'][engine]['files']}
                    for item in refs:
                        path = base / item['file']
                        self.assertIn(path.relative_to(ROOT).as_posix(), bound)
                        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item['sha256'])
        invalid = cases['RETURN_CURRENT_RETURNFORM_RUNTIME_INVALID_20261116']
        self.assertEqual(invalid['stop_line'], 15)
        self.assertEqual(invalid['compared_markers'], [
            'BEFORE_RETURNFORM_RUNTIME_INVALID',
            'BODY_RETURNFORM_RUNTIME_INVALID A=0 B=71 R0=701 R1=702',
        ])
        good = cases['MSORT_CURRENT_expr-numeric-prefix_20261116']
        self.assertIn('NEMPTY_RET C=1 R=701 RS=[KEEP] A=0 B=71', good['compared_markers'])

    def test_find_boundary_logs_distinguish_stops_and_value_evaluation(self):
        base = ROOT / 'evidence/find-boundaries-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 5)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'different_scoped')
                self.assertEqual(len(case['runs']), 3)
                self.assertTrue(all(r['inputs'] == case['runs'][0]['inputs'] for r in case['runs']))
                for engine, refs in case['outputs'].items():
                    self.assertTrue(refs)
                    paths = {ref['path'] for ref in self.audit[case_id]['outputs'][engine]['files']}
                    for ref in refs:
                        path = base / ref['file']
                        self.assertIn(path.relative_to(ROOT).as_posix(), paths)
                        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), ref['sha256'])
                if 'END_OUT_OF_RANGE' in case_id:
                    native, _, old = (r['observations'][0] for r in case['runs'])
                    self.assertEqual({native['line'], old['line']}, {14})
                    self.assertFalse(native['value_helper_evaluated'])
                    self.assertTrue(old['value_helper_evaluated'])
                elif 'REVERSE_ISOLATED' in case_id:
                    native, _, old = (r['observations'][0] for r in case['runs'])
                    self.assertEqual(native['return'], -1)
                    self.assertTrue(native['after'])
                    self.assertFalse(old['after'])

    def test_money_shared_batches_prove_reachability_per_condition(self):
        base = ROOT / 'evidence/money-formats-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 24)
        self.assertEqual(len({case['condition']['fixture'] for case in cases.values()}), 6)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'matched_scoped')
                by_hash = {item['sha256']: item['file'] for refs in case['outputs'].values()
                           for item in refs}
                modes = {'native-01', 'native-02', 'public-01'}
                self.assertEqual({r['mode'] for r in case['runs']}, modes)
                for run in case['runs']:
                    codec = 'utf-16' if run['mode'].startswith('native-') else 'cp932'
                    raw = (base / by_hash[run['output_sha256']]).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), run['output_sha256'])
                    lines = raw.decode(codec).splitlines()
                    part = lines[run['first_line_1_based'] - 1:run['last_line_1_based']]
                    self.assertEqual(part[0], 'BEFORE ' + case['condition']['id'])
                    self.assertEqual([line for line in part if line in case['compared_markers']],
                                     case['compared_markers'])

    def test_pilot_raw_streams_are_case_bound(self):
        base = ROOT / 'evidence/pilot-matched-historical'
        cases = json.loads((base / 'index.json').read_bytes())['cases']
        self.assertEqual(len(cases), 27)
        for case_id, case in cases.items():
            with self.subTest(case_id=case_id):
                self.assertEqual(self.audit[case_id]['verdict'], 'matched_scoped')
                self.assertEqual(set(case['outputs']), {'Emuera', 'PyEmuera'})
                for engine, refs in case['outputs'].items():
                    indexed = {ref['path'] for ref in self.audit[case_id]['outputs'][engine]['files']}
                    for ref in refs:
                        path = base / ref['file']
                        self.assertIn(path.relative_to(ROOT).as_posix(), indexed)
                        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), ref['sha256'])
                native = (base / case['outputs']['Emuera'][0]['file']).read_bytes()
                if case['cli_returncode'] == 0:
                    self.assertEqual(case['comparison']['kind'], 'saved_log_bytes_equal')
                    self.assertEqual(native, (base / case_id / 'py-emuera.log').read_bytes())
                else:
                    line = case['comparison']['physical_line']
                    self.assertIn(f'{case_id}.ERB\u306e{line}\u884c', native.decode('utf-16'))

    def test_recovered_match_errors_and_unicode_rendered_state(self):
        groups = {'pilot-match-errors-historical': 5, 'unicode-controls-historical': 4,
                  'printformk-counted-historical': 1, 'numeric-operation-logs-historical': 4}
        error_lines = {'BADMATCH01': 4, 'BADCMATCH01': 8, 'BADGROUP01': 3,
                       'BADNOSAME01': 3, 'BADALLSAME01': 3}
        for group, count in groups.items():
            base = ROOT / 'evidence' / group
            cases = json.loads((base / 'index.json').read_bytes())['cases']
            self.assertEqual(len(cases), count)
            for cid, case in cases.items():
                with self.subTest(case_id=cid):
                    self.assertEqual(self.audit[cid]['verdict'], case['historical_verdict'])
                    for engine, refs in case['outputs'].items():
                        paths = {r['path'] for r in self.audit[cid]['outputs'][engine]['files']}
                        self.assertTrue(refs)
                        for ref in refs:
                            path = base / ref['file']
                            self.assertIn(path.relative_to(ROOT).as_posix(), paths)
                            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), ref['sha256'])
                    if group == 'pilot-match-errors-historical':
                        self.assertEqual(case['comparison']['physical_line'], error_lines[cid])
                        self.assertIn('exact Native run directory', case['native_output_binding'])
                    if group == 'unicode-controls-historical':
                        markers = case['markers']
                        expected = 'RESULTS=[SENTINEL]' if case['form'] == 'expression' else 'RESULTS=[]'
                        self.assertIn(expected, markers[1])
                        self.assertEqual(len({r['output_sha256'] for r in case['runs']}), 1)
                    if group == 'printformk-counted-historical':
                        self.assertTrue(any('AFTER_SKIP_PRINTFORMK A=12' in marker
                                            for marker in case['compared_markers']))
                        self.assertEqual(sum(marker.startswith('PREFIX')
                                             for marker in case['compared_markers']), 2)
                    if 'times_config' in case:
                        self.assertIn('MAX_X2_AFTER=-9223372036854775808', case['compared_markers'])
                        config = (base / cid / 'emuera.config').read_bytes().decode('cp932')
                        self.assertIn('TIMES\u306e\u8a08\u7b97\u3092eramaker\u306b\u3042\u308f\u305b\u308b:' +
                                      case['times_config'], config)

    def test_browser_payload_and_renderer_expose_recovered_links(self):
        html = (ROOT / 'docs/survey-browser.html').read_text(encoding='utf-8')
        match = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(match)
        payload = json.loads(match.group(1))
        scalar_index = json.loads((ROOT / 'evidence/scalar-functions-historical/index.json').read_bytes())
        scenarios = {row['i']: row for row in payload['scenarios']}
        saved = set(payload['saved']['coverage']['mainCaseIds'])
        saved.update(row['id'] for row in payload['frozenResults']['records'])
        followup_only = {row['i'] for row in payload['scenarios']
                         if row['i'] not in saved and any(
                             link['availability'] == 'corrected_observer_followup'
                             and link.get('preview', '').strip()
                             for link in row.get('rawEvidence', {}).get('supplemental_links', []))}
        self.assertEqual(len(saved), 2855)
        self.assertEqual(len(followup_only), 43)
        self.assertEqual(saved | followup_only, scenarios.keys())
        for case_id, record in scalar_index['cases'].items():
            for engine, indices in scenarios[case_id]['rawEvidence']['outputs'].items():
                with self.subTest(case_id=case_id, engine=engine):
                    ref, = record['outputs'][engine]
                    asset, = (payload['rawAssets'][i] for i in indices
                              if payload['rawAssets'][i]['path'].endswith('/' + ref['file']))
                    self.assertEqual(asset['assignment'], 'case_linked_output')
                    self.assertIn(f"RESULT={record['observed_result']}", asset['preview'])
        scenario = next(row for row in payload['scenarios'] if row['i'] == 'SRCORDER01')
        self.assertTrue(scenario['rawEvidence']['inputs']['byte_match_only'])
        self.assertTrue(payload['rawAssets'])
        sort_case = next(row for row in payload['scenarios']
                         if row['i'] == 'SORTCHARA_KEY_FOLLOWUP_20261116_NONCHAR')
        outputs = sort_case['rawEvidence']['outputs']
        native, = [payload['rawAssets'][i] for i in outputs['Emuera']]
        public = [payload['rawAssets'][i] for i in outputs['PyEmuera']]
        self.assertEqual(native['assignment'], 'case_linked_output')
        self.assertIn('MAIN.ERBの22行目でエラーが発生しました', native['preview'])
        self.assertNotIn('HELPER NONCHAR SLOT=3', native['preview'])
        self.assertIn('HELPER NONCHAR SLOT=3', public[0]['preview'])
        self.assertIn('ERB/MAIN.ERB:22: E_TYPE', public[1]['preview'])
        for case_id, native_marker, public_marker in (
            ('PRINTDB15', '表示データがありません', 'EMPTY_ITEM_IDX=0 RNG=5'),
            ('PRINTVKLC15', 'FIRST_TERM_SIDE_EFFECT', 'FIRST_TERM_SIDE_EFFECT'),
            ('PRINTVDLC15', 'FIRST_TERM_SIDE_EFFECT', 'FIRST_TERM_SIDE_EFFECT'),
            ('CALL_FAMILY_CURRENT_JUMP_CALLEE_FAULT_20261116', '関数@RWRAP内', 'BODY_ENTER A=1 B=1'),
            ('CALL_FAMILY_CURRENT_JUMPFORM_CALLEE_FAULT_20261116', '関数@RWRAP内', 'BODY_ENTER A=2 B=21'),
            ('FORM_CURRENT_PRINTFORMSL_COUNTED_SKIP_STATE_20261116', 'EMPTY_RECORD_END_PRINTFORMSL', 'EMPTY_RECORD_END_PRINTFORMSL'),
            ('STRUCTURAL_FINITE_REUSE_20261116_OWN_TRYCCALL_RETAINED_CALLEE_FAULT', 'ZERO_HELPER=1', 'ZERO_HELPER=1'),
        ):
            with self.subTest(case_id=case_id):
                case = next(row for row in payload['scenarios'] if row['i'] == case_id)
                linked = case['rawEvidence']
                self.assertEqual(len(linked['inputs']['case_linked_evidence']), 2)
                outputs = linked['outputs']
                native, = [payload['rawAssets'][i] for i in outputs['Emuera']]
                stdout, stderr = [payload['rawAssets'][i] for i in outputs['PyEmuera']]
                self.assertTrue(all(a['assignment'] == 'case_linked_output'
                                    for a in (native, stdout, stderr)))
                self.assertIn(native_marker, native['preview'])
                self.assertIn(public_marker, stdout['preview'])
        for case_id, native_markers, public_markers in (
            ('OPRETRY267_concat-public-limit', ('SLEN=10000002',), ('E_LIMIT: String size limit',)),
            ('SELECT270_P3', ('ZZ270_ORPHAN_BEFORE', 'ZZ270_MISSING_BEFORE'),
             ('Unmatched CASE', 'Unclosed SELECTCASE')),
            ('SELECT277_IS', ('ZZ277_IS C1=0 C2=0 O=1245',), ('ZZ277_IS C1=0 C2=0 O=124',)),
        ):
            with self.subTest(case_id=case_id):
                case = next(row for row in payload['scenarios'] if row['i'] == case_id)
                linked = case['rawEvidence']
                existing_assets = lambda ids: [
                    payload['rawAssets'][i] for i in ids
                    if payload['rawAssets'][i]['source'] != 'archived_267_execution'
                ]
                self.assertEqual(len(existing_assets(linked['inputs']['case_linked_evidence'])),
                                 len(native_markers) * 3)
                outputs = linked['outputs']
                native = existing_assets(outputs['Emuera'])
                public = existing_assets(outputs['PyEmuera'])
                self.assertEqual(len(native), len(native_markers))
                self.assertEqual(len(public), len(public_markers) * 2)
                self.assertTrue(all(a['assignment'] == 'case_linked_output' for a in native + public))
                for marker in native_markers:
                    self.assertTrue(any(marker in a['preview'] for a in native), marker)
                for marker in public_markers:
                    self.assertTrue(any(marker in a['preview'] for a in public), marker)
                if case_id == 'SELECT277_IS':
                    self.assertTrue(any(public_markers[0] in a['preview'].splitlines() for a in public))
        wait_case = next(row for row in payload['scenarios'] if row['i'] == 'FORCEWAITSKIP02')
        linked = wait_case['rawEvidence']
        self.assertEqual(len(linked['inputs']['case_linked_evidence']), 3)
        native_log, before, after = [payload['rawAssets'][i] for i in linked['outputs']['Emuera']]
        self.assertIn('AFTER_FORCEWAIT_SKIP\n42\nAFTER_TRAILING_INPUT',
                      native_log['preview'].replace('\r\n', '\n'))
        self.assertTrue(before['path'].endswith('native-before-input-crop.png'))
        self.assertTrue(after['path'].endswith('native-after-input-crop.png'))
        stdout, stderr = [payload['rawAssets'][i] for i in linked['outputs']['PyEmuera']]
        self.assertNotIn('AFTER_TRAILING_INPUT', stdout['preview'])
        self.assertIn('E_INPUT_EOF', stderr['preview'])
        macro_case = next(row for row in payload['scenarios'] if row['i'] == 'MACROFUNC01')
        linked = macro_case['rawEvidence']
        self.assertEqual(len(linked['inputs']['case_linked_evidence']), 3)
        config, erh, erb = [payload['rawAssets'][i] for i in linked['inputs']['case_linked_evidence']]
        self.assertEqual(config['path'], 'harness/fixtures/emuera.config')
        self.assertEqual(config['sha256'], 'f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc')
        self.assertEqual(erh['path'], 'evidence/macrofunc01-originals-20261125/fixture/ERB/Header.ERH')
        self.assertEqual(erb['path'], 'evidence/macrofunc01-originals-20261125/fixture/ERB/MACROFUNC01.ERB')
        native_log, = [payload['rawAssets'][i] for i in linked['outputs']['Emuera']]
        self.assertEqual(native_log['sha256'],
                         '1fda50e9e8417d247e4d1e017266e7eacfdea649d25d8fea27bea780be90c345')
        streams = {payload['rawAssets'][i]['role']: payload['rawAssets'][i] for i in linked['outputs']['PyEmuera']}
        self.assertEqual(set(streams), {'historical_pyemuera_stdout', 'historical_pyemuera_stderr'})
        stdout = streams['historical_pyemuera_stdout']
        stderr = streams['historical_pyemuera_stderr']
        self.assertEqual(stdout['sha256'], '349ce4891601bef407c5852e88135a16b75a3d1fd5afbd41173c8bf7ed956265')
        self.assertEqual(stdout['preview'].splitlines(), ['Now Loading...'])
        self.assertEqual(stderr['sha256'], '5ca8e25eb5bc5a7cd05e299e6b4754be6a2ec74bfd45334f37790bf3cc9b30d0')
        self.assertEqual(stderr['preview'].splitlines(), [
            'ERB/Header.ERH:1: E_UNSUPPORTED: Parameterized #DEFINE is not implemented',
        ])
        preview = native_log['preview'].replace('\r\n', '\n')
        self.assertIn('警告Lv2:Header.ERH:1行目:関数型マクロは宣言できません', preview)
        self.assertIn('ERHの読み込み中にエラーが発生したため処理を終了しました', preview)
        memo_path = ROOT / 'evidence/macrofunc01-originals-20261125/case-index.json'
        memo = json.loads(memo_path.read_bytes())
        self.assertEqual(memo['probe_record']['sha256'],
                         '181d8937e3f224006523b178d91bab6a8dd9fad3da8a9fd916fe61bbc6f8c180')
        self.assertFalse(memo['probe_record']['published'])
        self.assertFalse(memo['natural_exit_observed'])
        historical, panel = linked['supplemental_links']
        self.assertEqual([historical], self.audit['MACROFUNC01']['evidence']['supplemental_links'])
        self.assertEqual(panel['collection'], 'case-condition-comparisons')
        self.assertEqual(panel['record_pointer'], '/cases/MACROFUNC01')
        comparison_index = (ROOT / panel['record_path']).read_bytes()
        comparison_digest = hashlib.sha256(comparison_index).hexdigest()
        shown = {}
        for scenario in payload['scenarios']:
            for item in scenario.get('rawEvidence', {}).get('supplemental_links', ()):
                if item.get('collection') == 'case-condition-comparisons':
                    self.assertNotIn(scenario['i'], shown)
                    self.assertEqual(item['record_path'], panel['record_path'])
                    self.assertEqual(item['sha256'], comparison_digest)
                    shown[scenario['i']] = item['record_pointer']
        self.assertEqual(shown, {case: '/cases/' + case for case in json.loads(comparison_index)['cases']})
        detail, = [ref for ref in panel['observation_files']
                   if ref['path'] == 'evidence/case-condition-comparisons/cases/MACROFUNC01.json']
        detail_bytes = (ROOT / detail['path']).read_bytes()
        self.assertEqual(detail['sha256'], hashlib.sha256(detail_bytes).hexdigest())
        self.assertEqual(json.loads(detail_bytes)['case_id'], 'MACROFUNC01')
        self.assertEqual(linked['supplemental_links'][0]['sha256'],
                         hashlib.sha256(memo_path.read_bytes()).hexdigest())
        save = next(row for row in payload['scenarios']
                    if row['i'] == 'SAVECHARA_FINITE_BOUNDARIES_EVALUATION_ORDER_20261115')
        evidence = save['rawEvidence']
        self.assertEqual(len(evidence['inputs']['case_linked_evidence']), 12)
        self.assertEqual(len(evidence['outputs']['Emuera']), 7)
        self.assertEqual(len(evidence['outputs']['PyEmuera']), 14)
        collision, = [payload['rawAssets'][i] for i in evidence['outputs']['Emuera']
                      if payload['rawAssets'][i]['source'] == 'path_redacted_archived_case']
        self.assertIn('UnauthorizedAccessException', collision['preview'])
        self.assertIn('dat/chara_save-boundary-collision.dat', collision['preview'])
        for form in ('EXPRESSION', 'METHOD'):
            case_id = f'UNICODE_{form}_BOUNDARY_000D_20261114_PRINTFORML_CR_DIFFERENCE'
            row = next(row for row in payload['scenarios'] if row['i'] == case_id)
            sides = row['rawEvidence']['outputs']
            self.assertEqual(len(sides['Emuera']), 2)
            self.assertEqual(len(sides['PyEmuera']), 6)
            native = payload['rawAssets'][sides['Emuera'][0]]
            public = payload['rawAssets'][sides['PyEmuera'][0]]
            self.assertEqual(public['role'], 'historical_pyemuera_history')
            native_raw = (ROOT / native['path']).read_bytes().decode('utf-16')
            public_raw = (ROOT / public['path']).read_bytes().decode('utf-16')
            self.assertNotEqual(native_raw, public_raw)
            self.assertEqual(native_raw.replace('\r\n', '\n').replace('\r', ''),
                             public_raw.replace('\r\n', '\n'))
        for name, expected_native, expected_public in (
            ('font-command', 'known=1', 'known=0'),
            ('font-expression', 'known=1', 'known=0'),
            ('client-command', 'width=760', 'E_LOAD'),
            ('height-command', 'height=461', 'E_LOAD'),
        ):
            with self.subTest(host_case=name):
                row = next(row for row in payload['scenarios'] if row['i'] == f'FONTCLIENT223_{name}')
                evidence = row['rawEvidence']
                self.assertEqual(len(evidence['inputs']['case_linked_evidence']), 2)
                native, = [payload['rawAssets'][i] for i in evidence['outputs']['Emuera']]
                public = [payload['rawAssets'][i] for i in evidence['outputs']['PyEmuera']]
                self.assertIn(expected_native, native['preview'].splitlines())
                self.assertTrue(any(expected_public in a['preview'] for a in public))
        for case_id, native_marker, historical_marker in (
            ('LINEBUF20261114_space_zero', 'LEBUF I=1 V=0', 'LEBUF I=1 V=1'),
            ('CLIENTDIM247_SENTINELS_20261114', 'WIDTH=760', 'WIDTH=640'),
            ('DEBUGOUTPUT218_DEBUGCLEAR', 'POST_RAW={BUMP()}', 'PRE_RAW={BUMP()}'),
            ('UIQUERY239_timeout100', 'R0=4', 'E_LOAD:'),
            ('UIQUERY239_timeout100-skip', 'R0=0', 'E_LOAD:'),
            ('UIQUERY239_timeout100-skip-presnapshot', 'BEFORE_SKIP_R0=4', 'E_LOAD:'),
            ('UIQUERY239_evaluation-error', '0による除算', 'E_LOAD:'),
            ('SETFONT250_expression', 'DONE250_expression', 'E_ARGUMENT:'),
            ('SETFONT250_method', 'DONE250_method', 'E_ARGUMENT:'),
            ('SETFONT_NONINSTALLED_FONT_FALLBACK_20261115', 'zz_missing_font', 'zz_missing_font'),
            ('SHAPEIMG229_space_valid', 'H229=[', 'H229=['),
            ('SHAPEIMG229_rect_valid', 'H229=[', 'H229=['),
            ('SHAPEIMG229_rect_shape_fallback', 'H229=[', 'H229=['),
            ('SHAPEIMG229_image_existing', 'H229=[', 'H229=['),
            ('SHAPEIMG229_image_missing', 'H229=[', 'H229=['),
            ('SHAPEIMG229_image_presence_control', 'PRESENCE229 EXISTS=1 W=4 H=3', 'E_FUNCTION:'),
            ('SPRITECREATED_EXISTING_RESOURCE_DIRECT_20261113', 'EXISTS229=1', 'E_UNSUPPORTED:'),
            ('SPRITECREATEDCMD_ACTIVE_RESOURCE_20261115', 'AFTER_RESULT=1', 'E_UNSUPPORTED:'),
            ('REDRAW_BITFLAGS_20261113', 'METHOD_NEGATIVE_ONE INT=1', 'METHOD_NEGATIVE_ONE INT=-1'),
        ):
            with self.subTest(buffer_case=case_id):
                row = next(row for row in payload['scenarios'] if row['i'] == case_id)
                evidence = row['rawEvidence']['outputs']
                native = [payload['rawAssets'][i] for i in evidence['Emuera']]
                public = [payload['rawAssets'][i] for i in evidence['PyEmuera']]
                self.assertTrue(any(native_marker in a['preview'] for a in native))
                self.assertTrue(any(historical_marker in a.get('preview', '') for a in public))
        cases = {row['i']: row for row in payload['scenarios']}
        for case_id in ('WAIT_FORCE_SKIPDISP_20261114', 'TWAITZERO01'):
            with self.subTest(wait_capture=case_id):
                outputs = cases[case_id]['rawEvidence']['outputs']
                native = [payload['rawAssets'][i] for i in outputs['Emuera']]
                public = [payload['rawAssets'][i] for i in outputs['PyEmuera']]
                self.assertTrue(any(asset['path'].endswith('.png') for asset in native))
                self.assertTrue(any(asset.get('preview') for asset in public))
        for case_id in cases:
            if case_id.startswith('MES_R05_ENTER_PUBLIC_R02_RIGHTCLICK2'):
                with self.subTest(message_skip=case_id):
                    outputs = cases[case_id]['rawEvidence']['outputs']
                    native = [payload['rawAssets'][i] for i in outputs['Emuera']]
                    public = [payload['rawAssets'][i] for i in outputs['PyEmuera']]
                    self.assertTrue(any(a['path'].endswith('/native-right-click.log') for a in native))
                    self.assertTrue(any(a['path'].endswith('/native-enter.log') for a in native))
                    self.assertTrue(any(a['path'].endswith('/public-enter.log') for a in public))
        priority_dir = ROOT / 'evidence/priority-182-readback-20261120'
        priority_index = json.loads((priority_dir / 'index.json').read_bytes())
        preview_codecs = json.loads((priority_dir / 'path-redacted-previews.json').read_bytes())
        linked_redactions = set()
        for row in priority_index['cases']:
            for diagnostic in row.get('path_redacted_outputs', []):
                case = next(item for item in payload['scenarios'] if item['i'] == row['case_id'])
                side = diagnostic['engine']
                files = [payload['rawAssets'][i] for i in case['rawEvidence']['outputs'][side]]
                asset = next(item for item in files if item['path'] == diagnostic['path'])
                self.assertEqual(asset['role'], 'diagnostic log (path redacted)')
                self.assertEqual(asset['source'], 'path_redacted_historical_output')
                self.assertEqual(asset['sha256'], diagnostic['sha256'])
                raw = (ROOT / asset['path']).read_bytes()
                self.assertEqual(asset['preview'], raw.decode(preview_codecs[asset['path']]))
                linked_redactions.add(asset['path'])
        self.assertEqual(linked_redactions, set(preview_codecs))
        self.assertEqual(len(linked_redactions), 11)

        variadic = ROOT / 'evidence/variadic261-originals-20261113'
        case_index = json.loads((variadic / 'case-index.json').read_bytes())
        codecs = json.loads((variadic / 'text-previews.json').read_bytes())
        self.assertEqual(len(case_index), 33)
        self.assertEqual(len(codecs), 68)
        scenarios = {row['i']: row for row in payload['scenarios']}
        replays = ROOT / 'evidence/strcmp268-new-replay'
        replay_codecs = json.loads((replays / 'text-previews.json').read_bytes())
        for case_id, entry in json.loads((replays / 'index.json').read_bytes())['cases'].items():
            self.assertTrue(all(ref['source'] == 'archived_opcont268_case_section'
                                for engine in self.audit[case_id]['outputs'].values()
                                for ref in engine['files']))
            self.assertEqual(entry['native_markers'], entry['candidate_pyemuera_markers'])
            self.assertNotEqual(entry['native_markers'], entry['published_pyemuera_markers'])
            links = scenarios[case_id]['rawEvidence']['supplemental_links']
            fresh = [link for link in links if link['availability'] == 'new_engine_replay_output']
            self.assertEqual(len(fresh), 3)
            for link in fresh:
                raw = (ROOT / link['path']).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), link['sha256'])
                self.assertEqual(raw.decode(replay_codecs[link['path']]), link['preview'])

        batch = json.loads((ROOT / 'evidence/opcont268-historical/index.json').read_bytes())
        self.assertEqual(len(batch['cases']), 33)
        self.assertEqual({case_id for case_id, case in batch['cases'].items()
                          if case['historical_verdict'] == 'different_scoped'},
                         {'OPCONT268_strcmp-ge', 'OPCONT268_strcmp-le'})
        for case_id, case in batch['cases'].items():
            evidence = scenarios[case_id]['rawEvidence']
            self.assertEqual(case['historical_verdict'], self.cases[case_id]['verdict'])
            self.assertTrue(any(link.get('record_pointer') == '/cases/' + case_id
                                and link['collection'] == 'opcont268-historical'
                                for link in evidence['supplemental_links']))
            for run_id, run in batch['runs'].items():
                engine = 'Emuera' if run_id.startswith('native-') else 'PyEmuera'
                outputs = [payload['rawAssets'][index] for index in evidence['outputs'][engine]]
                asset, = [item for item in outputs if item['role'] == run_id + '/historical_output']
                self.assertEqual(asset['sha256'], run['output']['sha256'])
                start = case['first_line_1_based'][run_id] - 1
                segment = asset['preview'].splitlines()[start:start + case['line_count'][run_id]]
                self.assertEqual(segment[0], case['selected_lines'][run_id][0])
                self.assertEqual(segment[-1], case['selected_lines'][run_id][-1])
                self.assertEqual([line for line in segment if line in case['selected_lines'][run_id]],
                                 case['selected_lines'][run_id])
                self.assertEqual([line for line in segment if line in case['helper_order'][run_id]],
                                 case['helper_order'][run_id])

        observer = json.loads((ROOT / 'evidence/opcont262-followup/index.json').read_bytes())
        self.assertEqual(len(observer['observer_changes']), 7)
        self.assertEqual(len(observer['cases']), 33)
        for old_id, relation in observer['cases'].items():
            evidence = scenarios[old_id]['rawEvidence']
            self.assertEqual(self.cases[old_id]['verdict'], relation['original_verdict'])
            self.assertIn(relation['original_verdict'], {'blocked', 'unverified'})
            self.assertFalse(any(evidence['outputs'].values()))
            related = batch['cases'][relation['case_id']]
            self.assertEqual(related['historical_verdict'], relation['followup_verdict'])
            links = [item for item in evidence['supplemental_links']
                     if item['availability'] == 'corrected_observer_followup']
            self.assertEqual(len(links), 3)
            for link in links:
                route = link['record_pointer'].rsplit('/', 1)[-1]
                self.assertEqual(link['preview'].splitlines()[0], related['selected_lines'][route][0])
                self.assertEqual(link['preview'].splitlines()[-1], related['selected_lines'][route][-1])
        self.assertIn('Follow-up results', html)
        printvw = scenarios['PRINTVW_POSTWAIT01']
        self.assertEqual(printvw['v'], 'unverified')
        printvw_followups = [item for item in printvw['rawEvidence']['supplemental_links']
                             if item['collection'] == 'printvw-empty-enter-followup'
                             and item['availability'] == 'corrected_observer_followup']
        self.assertEqual(len(printvw_followups), 4)
        self.assertEqual([Path(link['path']).name for link in printvw_followups
                          if link.get('is_image')], ['before-first.png', 'after-enter.png'])
        stdout, = [link for link in printvw_followups if link['path'].endswith('/stdout.txt')]
        self.assertIn('AFTER_PRINTVW', stdout['preview'])

        oneinputs_dir = ROOT / 'evidence/oneinputs-historical'
        oneinputs = json.loads((oneinputs_dir / 'index.json').read_bytes())['cases']
        self.assertEqual(set(oneinputs), {'ONEINPUTS_DYNAMIC_DEFAULT01', 'ONEINPUTS_UTF16_SURROGATE01',
                                         'ONEINPUTS_ARGUMENT_BUILDER01'})
        for case_id, case in oneinputs.items():
            self.assertEqual(self.cases[case_id]['verdict'], 'matched_scoped')
            self.assertEqual(len(case['runs']), 4)
            evidence = scenarios[case_id]['rawEvidence']
            expected = case['recorded_observations']['shared_output_log_sha256']
            for engine in ('Emuera', 'PyEmuera'):
                logs = [payload['rawAssets'][index] for index in evidence['outputs'][engine]]
                captured, = [log for log in logs if log['path'].startswith('evidence/oneinputs-historical/')]
                self.assertEqual(captured['sha256'], expected)
                self.assertTrue(captured['preview'])
            tape = [asset for asset in self.audit[case_id]['inputs']['data_files']
                    if asset['source'] == 'archived_oneinputs_historical']
            self.assertEqual(len(tape), 2)

        for name, count in (('csv-string-historical', 26), ('carray-historical', 13)):
            bundle = ROOT / 'evidence' / name
            cases = json.loads((bundle / 'index.json').read_bytes())['cases']
            self.assertEqual(len(cases), count)
            for case_id, case in cases.items():
                self.assertEqual(case['historical_verdict'], self.cases[case_id]['verdict'])
                self.assertFalse(case.get('missing_inputs'))
                evidence = scenarios[case_id]['rawEvidence']
                for engine, records in case['outputs'].items():
                    paths = {payload['rawAssets'][i]['path']: payload['rawAssets'][i]
                             for i in evidence['outputs'][engine]}
                    self.assertTrue(records)
                    for record in records:
                        key = f'evidence/{name}/{record["file"]}'
                        self.assertEqual(paths[key]['sha256'], record['sha256'])
                        self.assertIn('preview', paths[key])
                        self.assertNotIn('launcher', paths[key]['role'])
                if name == 'carray-historical':
                    self.assertTrue(case['auxiliary_launcher_records'])
                    for route in ('native-01', 'native-02'):
                        self.assertFalse(case['runs'][route]['target_engine_exit_code_observed'])

        isolated_retry = ROOT / 'evidence/opretry267-historical'
        isolated_cases = json.loads((isolated_retry / 'index.json').read_bytes())['cases']
        self.assertEqual(len(isolated_cases), 10)
        for case_id, retry_case in isolated_cases.items():
            old_id = retry_case['original_case_id']
            evidence = scenarios[old_id]['rawEvidence']
            self.assertEqual(self.cases[old_id]['verdict'], 'blocked')
            self.assertEqual(self.cases[case_id]['verdict'], retry_case['historical_verdict'])
            self.assertFalse(any(evidence['outputs'].values()))
            links = [item for item in evidence['supplemental_links']
                     if item['availability'] == 'corrected_observer_followup']
            self.assertEqual(len(links), 4)
            for link in links:
                _, _, linked_id, _, route, _, name = link['record_pointer'].split('/')
                self.assertEqual(linked_id, case_id)
                self.assertEqual(link['sha256'], retry_case['runs'][route]['outputs'][name]['sha256'])
                self.assertIn('preview', link)

        phase2 = ROOT / 'evidence/phase2-historical-readback'
        cases = json.loads((phase2 / 'index.json').read_bytes())['cases']
        phase2_codecs = json.loads((phase2 / 'text-previews.json').read_bytes())
        self.assertEqual(len(cases), 17)
        for case_id, case in cases.items():
            evidence = scenarios[case_id]['rawEvidence']
            self.assertEqual(case['historical_verdict'], self.cases[case_id]['verdict'])
            self.assertTrue(any(link.get('record_pointer') == '/cases/' + case_id
                                and link['collection'] == 'phase2-historical-readback'
                                for link in evidence['supplemental_links']))
            for engine, refs in case['outputs'].items():
                self.assertTrue(refs)
                by_path = {payload['rawAssets'][index]['path']: payload['rawAssets'][index]
                           for index in evidence['outputs'][engine]}
                for ref in refs:
                    raw = (ROOT / ref['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), ref['sha256'])
                    self.assertEqual(by_path[ref['path']]['preview'], raw.decode(phase2_codecs[ref['path']]))

        math_bundle = ROOT / 'evidence/math-method-historical'
        math_index = json.loads((math_bundle / 'index.json').read_bytes())['cases']
        self.assertEqual(len(math_index), 3)
        for case_id, case in math_index.items():
            evidence = scenarios[case_id]['rawEvidence']
            self.assertEqual(self.cases[case_id]['verdict'], 'different_scoped')
            self.assertEqual(case['comparison']['postfatal_state'], 'UNOBSERVED')
            self.assertTrue(any(link.get('record_pointer') == '/cases/' + case_id
                                and link['collection'] == 'math-method-historical'
                                for link in evidence['supplemental_links']))
            for engine, refs in case['outputs'].items():
                self.assertEqual(len(refs), 2)
                outputs = {payload['rawAssets'][i]['sha256']: payload['rawAssets'][i]
                           for i in evidence['outputs'][engine]}
                for ref in refs:
                    self.assertIn(ref['sha256'], outputs)
                    self.assertIn('preview', outputs[ref['sha256']])

        operators = json.loads((ROOT / 'evidence/operator264-265-historical/index.json').read_bytes())['cases']
        self.assertEqual(len(operators), 43)
        self.assertEqual({cid for cid, case in operators.items() if not case['entry_reached']},
                         {'OPISOLATED265_assignment-common-nonvar'})
        for case_id, case in operators.items():
            evidence = scenarios[case_id]['rawEvidence']
            self.assertEqual(case['historical_verdict'], self.cases[case_id]['verdict'])
            self.assertTrue(any(link.get('record_pointer') == '/cases/' + case_id
                                and link['collection'] == 'operator264-265-historical'
                                for link in evidence['supplemental_links']))
            for run_id, run in case['runs'].items():
                engine = 'Emuera' if run_id.startswith('native-') else 'PyEmuera'
                outputs = {payload['rawAssets'][i]['path']: payload['rawAssets'][i]
                           for i in evidence['outputs'][engine]}
                for ref in run['output'].values():
                    asset = outputs[ref['path']]
                    self.assertEqual(asset['sha256'], ref['sha256'])
                    self.assertEqual(asset['preview'], (ROOT / ref['path']).read_bytes().decode(ref['codec']))

        for command, case_id in (('PRINTVKW', 'PRINTVKWC15'), ('PRINTVDW', 'PRINTVDWC15')):
            self.assertEqual(self.cases[case_id]['verdict'], 'unverified')
            evidence = scenarios[case_id]['rawEvidence']
            self.assertEqual(evidence['outputs']['Emuera'], [])
            historical_py = [payload['rawAssets'][index] for index in evidence['outputs']['PyEmuera']]
            self.assertEqual(len(historical_py), 2)
            self.assertTrue(all('/original/' in asset['path'] for asset in historical_py))
            self.assertTrue(any('AFTER_EMPTY_' + command in asset['preview'] for asset in historical_py))
            later = [link for link in evidence['supplemental_links']
                     if link['collection'] == 'wait-c15-20261117']
            self.assertEqual(len(later), 3)
            for link in later:
                self.assertEqual(link['availability'], 'new_engine_replay_output')
                self.assertTrue(link['record_pointer'].startswith('/records/'))
                if link['path'].endswith('py-stderr.bin'):
                    self.assertIn('E_ARITH', link['preview'])
                else:
                    self.assertIn('AFTER_EMPTY_' + command, link['preview'])
                    self.assertIn('FIRST_TERM_SIDE_EFFECT', link['preview'])
            text_replays = [link for link in evidence['supplemental_links']
                            if link['collection'] == 'printwait-resumption-followup'
                            and link['availability'] == 'corrected_observer_followup']
            self.assertEqual(len(text_replays), 8)
            for link in text_replays:
                if link['path'].endswith('-before.log'):
                    self.assertNotIn('AFTER_EMPTY_' + command, link['preview'])
                elif link['path'].endswith('-after.log'):
                    self.assertIn('AFTER_EMPTY_' + command, link['preview'])
                    self.assertIn('FIRST_TERM_SIDE_EFFECT', link['preview'])

        uncalled = ROOT / 'evidence/uncalled-native-followup'
        cases = json.loads((uncalled / 'index.json').read_bytes())['cases']
        self.assertEqual(set(cases), {'P38UNUSED01', 'NOSKIPU01'})
        for case_id, case in cases.items():
            self.assertEqual(self.cases[case_id]['verdict'], 'different_scoped')
            self.assertEqual(case['exit_after_input'], {'Native GUI': 0, 'PyEmuera CLI': 0})
            links = [ref for ref in scenarios[case_id]['rawEvidence']['supplemental_links']
                     if ref.get('collection') == 'uncalled-native-followup']
            self.assertEqual(len(links), 2)
            self.assertEqual([link['preview'].splitlines() for link in links], [
                ['Now Loading...', 'BEFORE', '@OUTPUT'],
                ['Now Loading...', 'BEFORE', '> 0'],
            ])

        case_id = 'NEXT_MISMATCHED_REPEAT_RUNTIME_20261114'
        historical = self.audit[case_id]['outputs']
        [native] = historical['Emuera']['files']
        self.assertEqual(native['role'], 'historical_native_visual_transcription')
        [asset_id] = scenarios[case_id]['rawEvidence']['outputs']['Emuera']
        asset = payload['rawAssets'][asset_id]
        self.assertEqual((asset['path'], asset['sha256']), (native['path'], native['sha256']))
        observed = json.loads(asset['preview'])
        self.assertEqual(observed['visible_lines'], [
            'warning unmatched NEXT/FOR at line 5', 'BEFORE_NEST', 'INSIDE_REPEAT', 'runtime error at line 5',
        ])
        self.assertFalse(observed['archived_image_available'])
        self.assertEqual(len(historical['PyEmuera']['files']), 2)
        fresh = [link for link in scenarios[case_id]['rawEvidence']['supplemental_links']
                 if link['availability'] == 'new_engine_replay_output']
        self.assertEqual(len(fresh), 3)
        self.assertIn('INSIDE_REPEAT', fresh[0]['preview'])
        self.assertIn('INSIDE_REPEAT', fresh[1]['preview'])
        self.assertIn(':5: E_SYNTAX:', fresh[2]['preview'])

        case_id = 'OUTPUTLOG_COLLISION_20261114'
        historical = self.audit[case_id]['outputs']
        self.assertEqual([entry['role'] for entry in historical['Emuera']['files']], [
            'historical_native_modal_observation', 'historical_comparison_receipt',
        ])
        self.assertEqual(len(historical['PyEmuera']['files']), 2)
        [modal_asset, receipt_asset] = [payload['rawAssets'][i] for i in
                                      scenarios[case_id]['rawEvidence']['outputs']['Emuera']]
        modals = json.loads(modal_asset['preview'])
        self.assertEqual([entry['text'] for entry in modals['dialogs']], ['ログの出力に失敗しました'] * 2)
        self.assertTrue(modals['all_observed_dialogs_closed'])
        self.assertFalse(modals['process_exited_before_cleanup'])
        self.assertEqual(modals['source_receipt_sha256'], receipt_asset['sha256'])
        stored = ROOT / 'evidence/outputlog-collision-new-replay/index.json'
        record = json.loads(stored.read_bytes())['cases'][case_id]
        crop = record['native_display_crop']
        self.assertEqual(hashlib.sha256((ROOT / crop['path']).read_bytes()).hexdigest(), crop['sha256'])
        links = scenarios[case_id]['rawEvidence']['supplemental_links']
        fresh = [link for link in links if link['availability'] == 'new_engine_replay_output']
        self.assertEqual(len(fresh), 3)
        self.assertEqual(fresh[0]['preview'].count('ログの出力に失敗しました'), 2)
        self.assertIn('OUTPUTLOG_COLLISION_END', fresh[0]['preview'])
        self.assertIn('OUTPUTLOG_COLLISION_END', fresh[1]['preview'])
        self.assertEqual(fresh[2]['preview'].count('ログの出力に失敗しました'), 1)

        snapshots = ROOT / 'evidence/color-reset-print-originals'
        snapshot_cases = json.loads((snapshots / 'case-index.json').read_bytes())['cases']
        snapshot_codecs = json.loads((snapshots / 'text-previews.json').read_bytes())
        self.assertEqual(len(snapshot_cases), 4)
        assets = payload['rawAssets']
        for case_id, entry in snapshot_cases.items():
            evidence = scenarios[case_id]['rawEvidence']
            input_scope = 'shared_inputs' if case_id.startswith('COLORRESET253_') else 'case_linked_evidence'
            self.assertEqual({assets[i]['path'] for i in evidence['inputs'][input_scope]},
                             {item['path'] for item in entry['fixture_and_settings']})
            for side, refs in entry['outputs'].items():
                found = [assets[i] for i in evidence['outputs'][side]]
                self.assertEqual({item['path'] for item in found}, {ref['path'] for ref in refs})
                for item in found:
                    raw = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), item['sha256'])
                    self.assertEqual(raw.decode(snapshot_codecs[item['path']]), item['preview'])

        for probe in range(1, 34):
            marker = f'ZZ261P{probe:02d}'
            case_id = f'VARIADIC261_{marker}'
            self.assertEqual(self.audit[case_id]['verdict'], 'matched_scoped')
            self.assertEqual(case_index[case_id]['shared_marker_scope'], probe <= 12)
            links = scenarios[case_id]['rawEvidence']['outputs']
            for spec in case_index[case_id]['outputs']:
                asset_id, = links[spec['engine']]
                asset = payload['rawAssets'][asset_id]
                self.assertEqual(asset['path'], spec['path'])
                raw = (ROOT / asset['path']).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), spec['sha256'])
                self.assertEqual(raw.decode(codecs[asset['path']]), asset['preview'])
                self.assertIn(marker, asset['preview'])

        for folder_name, count in (
            ('assignment-goto-savenos-originals-20261113', 4),
            ('rend-draw-originals-20261115', 3),
            ('ref-modifier-originals-20261115', 3),
            ('htmlprint-inactive-originals-20261113', 6),
        ):
            recovered = ROOT / 'evidence' / folder_name
            case_index = json.loads((recovered / 'case-index.json').read_bytes())['cases']
            codecs = json.loads((recovered / 'text-previews.json').read_bytes())
            self.assertEqual(len(case_index), count)
            for case_id, entry in case_index.items():
                self.assertEqual(self.audit[case_id]['verdict'], 'different_scoped')
                links = scenarios[case_id]['rawEvidence']
                assets = payload['rawAssets']
                self.assertEqual(
                    {assets[i]['path'] for i in links['inputs']['case_linked_evidence']},
                    {spec['path'] for spec in entry['fixture_and_settings']},
                )
                for side, specs in entry['outputs'].items():
                    self.assertEqual(
                        {assets[i]['path'] for i in links['outputs'][side]},
                        {spec['path'] for spec in specs},
                    )
                    for asset_id in links['outputs'][side]:
                        asset = assets[asset_id]
                        original = (ROOT / asset['path']).read_bytes()
                        self.assertEqual(hashlib.sha256(original).hexdigest(), asset['sha256'])
                        self.assertEqual(original.decode(codecs[asset['path']]), asset['preview'])

        argument_root = 'evidence/grouped-original-output-20261125/'
        codecs = json.loads((ROOT / argument_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(codecs), 8)
        argument_ids = ('CSVTEMPLATEINVOKE_CSVABLCMD','BUTTONGET216_B216_0','GETTER251_expression_0')
        for cid in argument_ids:
            evidence = next(row['rawEvidence'] for row in payload['scenarios'] if row['i'] == cid)
            for side, count in [('Emuera', 1), ('PyEmuera', 1)]:
                assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                own = [a for a in assets if a['path'].startswith(argument_root)]
                self.assertEqual(len(own), count)
                for item in own:
                    original = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                    self.assertEqual(original.decode(codecs[item['path']]), item['preview'])

        argument_root = 'evidence/priority-output-sides-20261125/'
        codecs = json.loads((ROOT / argument_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(codecs), 20)
        argument_ids = sorted({PurePosixPath(path).parent.name for path in codecs})
        for cid in argument_ids:
            evidence = next(row['rawEvidence'] for row in payload['scenarios'] if row['i'] == cid)
            for side, count in [('Emuera', 2 if cid == 'TRYJUMPLIST01' else 0), ('PyEmuera', 0 if cid == 'TRYJUMPLIST01' else 2)]:
                assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                own = [a for a in assets if a['path'].startswith(argument_root + cid + '/')]
                self.assertEqual(len(own), count)
                for item in own:
                    original = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                    self.assertEqual(original.decode(codecs[item['path']]), item['preview'])

        argument_root = 'evidence/graphics-scope-originals-20261125/'
        codecs = json.loads((ROOT / argument_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(codecs), 16)
        argument_ids = sorted({PurePosixPath(path).parent.name for path in codecs})
        for cid in argument_ids:
            evidence = next(row['rawEvidence'] for row in payload['scenarios'] if row['i'] == cid)
            for side, count in [('Emuera', 1), ('PyEmuera', 2)]:
                assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                own = [a for a in assets if a['path'].startswith(argument_root + cid + '/')]
                self.assertEqual(len(own), count)
                for item in own:
                    original = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                    self.assertEqual(original.decode(codecs[item['path']]), item['preview'])

        argument_root = 'evidence/catch-originals-20261125/'
        codecs = json.loads((ROOT / argument_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(codecs), 8)
        argument_ids = ('CATCH_ORPHAN_20261115','TRYFORM_SHARED_MISSING_ENDCATCH_20261116','TRYJUMP_SHARED_ENDCATCH_GUARD_20261116')
        for cid in argument_ids:
            evidence = next(row['rawEvidence'] for row in payload['scenarios'] if row['i'] == cid)
            for side, count in [('Emuera', 1), ('PyEmuera', 2)]:
                assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                own = [a for a in assets if a['path'].startswith(argument_root)]
                self.assertEqual(len(own), count)
                for item in own:
                    original = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                    self.assertEqual(original.decode(codecs[item['path']]), item['preview'])

        argument_root = 'evidence/trylist-owner-originals-20261125/'
        codecs = json.loads((ROOT / argument_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(codecs), 40)
        argument_ids = sorted({PurePosixPath(path).parent.name for path in codecs})
        for cid in argument_ids:
            evidence = next(row['rawEvidence'] for row in payload['scenarios'] if row['i'] == cid)
            for side, count in [('Emuera', 1), ('PyEmuera', 2)]:
                assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                own = [a for a in assets if a['path'].startswith(argument_root + cid + '/')]
                self.assertEqual(len(own), count)
                for item in own:
                    original = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                    self.assertEqual(original.decode(codecs[item['path']]), item['preview'])

        argument_root = 'evidence/trylist-boundaries-originals-20261125/'
        codecs = json.loads((ROOT / argument_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(codecs), 36)
        argument_ids = sorted({PurePosixPath(path).parent.name for path in codecs})
        for cid in argument_ids:
            evidence = next(row['rawEvidence'] for row in payload['scenarios'] if row['i'] == cid)
            for side, count in [('Emuera', 1), ('PyEmuera', 2)]:
                assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                own = [a for a in assets if a['path'].startswith(argument_root + cid + '/')]
                self.assertEqual(len(own), count)
                for item in own:
                    original = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                    self.assertEqual(original.decode(codecs[item['path']]), item['preview'])

        argument_root = 'evidence/function-list-originals-20261125/'
        codecs = json.loads((ROOT / argument_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(codecs), 20)
        argument_ids = ['FUNC_LIST_20261116_' + key for key in ('FL_GATE','FL_ALL_MISSING','FL_MISSING_FOUND_SUPPRESSED','FL_STATIC_REACH_CONTROL')]
        for cid in argument_ids:
            evidence = next(row['rawEvidence'] for row in payload['scenarios'] if row['i'] == cid)
            for side, count in [('Emuera', 1), ('PyEmuera', 4 if cid.endswith(('FL_ALL_MISSING','FL_MISSING_FOUND_SUPPRESSED')) else 2)]:
                assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                own = [a for a in assets if a['path'].startswith(argument_root + cid + '/')]
                self.assertEqual(len(own), count)
                for item in own:
                    original = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                    self.assertEqual(original.decode(codecs[item['path']]), item['preview'])

        argument_root = 'evidence/argument-syntax-originals-20261125/'
        codecs = json.loads((ROOT / argument_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(codecs), 46)
        argument_ids = (['ARGBOUND246_' + name + '-' + mode
                         for name in ('copychara', 'abs', 'max', 'strlen')
                         for mode in ('control', 'trailing')] +
                        ['OPISOLATED264_' + name for name in ('inc-stmt-tail', 'dec-stmt-tail', 'plain-num-trailing')])
        for cid in argument_ids:
            evidence = next(row['rawEvidence'] for row in payload['scenarios'] if row['i'] == cid)
            for side, count in [('Emuera', 1), ('PyEmuera', 2)]:
                assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                own = [a for a in assets if a['path'].startswith(argument_root + cid + '/')]
                self.assertEqual(len(own), count)
                for item in own:
                    original = (ROOT / item['path']).read_bytes()
                    self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                    self.assertEqual(original.decode(codecs[item['path']]), item['preview'])

        jump_root = 'evidence/try-jump-followup-20261116/'
        encodings = json.loads((ROOT / jump_root / 'text-previews.json').read_bytes())
        self.assertEqual(len(encodings), 51)
        for key in ('TCJ', 'TCJF'):
            for suffix in ('FOUND', 'MISSING_ARGUMENTS', 'ARGUMENT_FAULT', 'CALLEE_FAULT', 'NESTED'):
                case = key + '_' + suffix
                cid = 'TRYJUMP_' + case + '_20261116'
                evidence = next(r['rawEvidence'] for r in payload['scenarios'] if r['i'] == cid)
                for side, count in [('Emuera', 1), ('PyEmuera', 3)]:
                    assets = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                    own = [a for a in assets if a['path'].startswith(jump_root + case + '/')]
                    self.assertEqual(len(own), count)
                    for item in own:
                        original = (ROOT / item['path']).read_bytes()
                        self.assertEqual(hashlib.sha256(original).hexdigest(), item['sha256'])
                        self.assertEqual(original.decode(encodings[item['path']]), item['preview'])

        for cid, verdict, public_count in (
            ('FONTSTYLE_OMITTED_CURRENT_20261115', 'different_scoped', 3),
            ('FONTSTYLE_DYNAMIC_HELPER_CURRENT_20261115', 'matched_scoped', 3),
            ('WHILE_CONDITION_ERROR_PREP_20261116', 'different_scoped', 2),
            ('WEND_ORPHAN_PREP_20261116', 'different_scoped', 2),
            ('WHILE_MISSING_WEND_PREP_20261116', 'different_scoped', 2),
            ('REPEAT_NEGATIVE_PREP_20261116', 'matched_scoped', 2),
            ('REND_ORPHAN_PREP_20261116', 'different_scoped', 2),
        ):
            card = next(row for row in payload['scenarios'] if row['i'] == cid)
            self.assertEqual(self.cases[cid]['verdict'], verdict)
            evidence = card['rawEvidence']
            for side, count in [('Emuera', 1), ('PyEmuera', public_count)]:
                outputs = [payload['rawAssets'][i] for i in evidence['outputs'][side]]
                self.assertEqual(len(outputs), count)
                for item in outputs:
                    self.assertIn('preview', item)
                    self.assertEqual(hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest(),
                                     item['sha256'])

        renderer = (ROOT / 'tools/survey_browser/integrated-viewer.js').read_text(encoding='utf-8')
        self.assertIn('data.rawAssets[id]', renderer)
        self.assertIn('file.sha256', renderer)
        self.assertIn('file.source', renderer)
        self.assertIn('do not establish reproduction of the full scenario', renderer)
        self.assertIn("if (!panel.open || panel.dataset.populated) return", renderer)

    def test_arraymutation180_links_shared_inputs_receipts_and_both_logs(self):
        expected_verdicts = {
            'ARRAYMUTATION180_ARRAYSHIFT': 'different_scoped',
            'ARRAYMUTATION180_ARRAYREMOVE': 'matched_scoped',
            'ARRAYMUTATION180_ARRAYCOPY': 'matched_scoped',
        }
        expected_inputs = {
            'evidence/legacy226-restored/assets/U0164.ERB': '9dcb43b683089e05424e48762406fb76a15d50b5e718a129f720105924a007b7',
            'evidence/legacy226-restored/assets/S0001.ERH': '4dd362dcaf4ff8c57cff979af0fb77108d447a663207b5ef5d3eedb85145add4',
            'evidence/compound-assignment-10-20261117/assets/native-01/emuera.config': 'f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc',
        }
        expected_supplemental = {
            'evidence/legacy226-restored/fixture-layouts.json',
            'evidence/legacy226-restored/assets/U0159.json',
            'evidence/legacy226-restored/assets/U0162.json',
        }
        for case_id, verdict in expected_verdicts.items():
            case = self.cases[case_id]
            self.assertEqual(case['verdict'], verdict)
            recovered = case['recovered_evidence']
            shared = [self.raw_assets[i] for i in recovered['inputs']['shared_inputs']]
            self.assertEqual({x['path']: x['sha256'] for x in shared}, expected_inputs)
            self.assertTrue(all('shared_batch' in x['source'] for x in shared))
            native = self.raw_assets[recovered['outputs']['Emuera'][0]]
            historical_py = self.raw_assets[recovered['outputs']['PyEmuera'][0]]
            self.assertEqual(native['path'], 'evidence/legacy226-restored/assets/U0158.log')
            self.assertEqual(native['sha256'], '85a9bc57a2af51ce2bf08100cb399ec3b8ae8563a437a46e32a443fe9fe443d0')
            self.assertIn('shared_batch', native['role'])
            self.assertEqual(historical_py['path'], 'evidence/legacy226-restored/assets/U0163.log')
            self.assertEqual(historical_py['sha256'], '4f9364085ebec8c4d3aafa0ae10d0b9f44dbc731b5cad65f5f347e587e0f7c3e')
            self.assertIn('historical_shared_batch', historical_py['role'])
            links = recovered['supplemental_links']
            self.assertEqual({x['path'] for x in links if x.get('path')}, expected_supplemental)
            self.assertTrue(any(x.get('availability') == 'py_original_input_receipt_not_included'
                                for x in links))
        html = (ROOT / 'docs/survey-browser.html').read_text(encoding='utf-8')
        self.assertIn('Native receipts U0159/U0162', html)
        self.assertIn('PyEmuera 3.0.0 invocation', html)
        self.assertIn('PyEmuera 3.0.0\u306e\u8d77\u52d5\u60c5\u5831', html)
        self.assertIn('本家レシート', html)
        self.assertIn('fixture-layouts.json', html)
        self.assertIn('U0163.log', html)
        payload_match = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(payload_match)
        payload = json.loads(payload_match.group(1))
        rendered = {row['i']: row for row in payload['scenarios']}
        for case_id in expected_verdicts:
            evidence = rendered[case_id]['rawEvidence']
            files = [payload['rawAssets'][i] for i in evidence['inputs']['shared_inputs']]
            files += [payload['rawAssets'][i] for i in evidence['outputs']['Emuera']]
            files += [payload['rawAssets'][i] for i in evidence['outputs']['PyEmuera']]
            paths = {file['path'] for file in files}
            self.assertTrue(expected_inputs.keys() <= paths)
            self.assertIn('evidence/legacy226-restored/assets/U0158.log', paths)
            self.assertIn('evidence/legacy226-restored/assets/U0163.log', paths)
            link, = (item for item in evidence['supplemental_links']
                     if item.get('source') == 'recovered_historical_batch_invocation')
            self.assertEqual(link['record_pointer'], '/cases/' + case_id)
            self.assertFalse(any(item.get('availability') == 'py_original_input_receipt_not_included'
                                 for item in evidence['supplemental_links']))
            raw = (ROOT / link['path']).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), link['sha256'])
            invocation = json.loads(raw)
            self.assertEqual(invocation['environment']['argv_after_pyz'], ['--debug', '.'])
            self.assertEqual(invocation['cases'][case_id]['historical_verdict'],
                             expected_verdicts[case_id])
            for ref in invocation['case_inputs_and_outputs'].values():
                asset = (ROOT / ref['path']).read_bytes()
                self.assertEqual((len(asset), hashlib.sha256(asset).hexdigest()),
                                 (ref['bytes'], ref['sha256']))

    def test_chara_array_invocation_161_links_shared_fixture_and_historical_logs(self):
        expected = {
            'CHARARRAYINVOKE_INRANGECARRAYEXPR': ['CHARARRAY10 ', 'CHARARRAY12 ', 'CHARARRAY14 ',
                                                  'CHARARRAY16 ', 'CHARARRAY18 ', 'CHARARRAY20 ', 'CHARARRAY22 '],
            'CHARARRAYINVOKE_INRANGECARRAYCMD': ['CHARARRAY11 ', 'CHARARRAY13 ', 'CHARARRAY15 ',
                                                 'CHARARRAY17 ', 'CHARARRAY19 ', 'CHARARRAY21 ', 'CHARARRAY23 '],
            'CHARARRAYINVOKE_CMATCHEXPR': ['CHARARRAY0 ', 'CHARARRAY2 ', 'CHARARRAY4 ',
                                           'CHARARRAY6 ', 'CHARARRAY8 '],
            'CHARARRAYINVOKE_CMATCHCMD': ['CHARARRAY1 ', 'CHARARRAY3 ', 'CHARARRAY5 ',
                                          'CHARARRAY7 ', 'CHARARRAY9 '],
        }
        scope = json.loads((ROOT / 'evidence/chara-array-invocation-161/manifest.json').read_bytes())
        self.assertEqual(scope['product_commit'], '5eff58ea76ff329def28b299975d1ea1d35f6581')
        self.assertEqual(scope['product_manifest_sha256'],
                         '4f1082fd9e493ff489945198938f8b2d3b26f797eee4335472cf413df46c4305')
        self.assertEqual(scope['historical_pyemuera_3_0_pyz_sha256'],
                         '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35')
        self.assertEqual({x['case_id']: x['marker_prefixes'] for x in scope['cases']}, expected)
        native_text = (ROOT / scope['outputs']['Emuera']['path']).read_bytes().decode('utf-16')
        py_text = (ROOT / scope['outputs']['PyEmuera_3.0.0']['path']).read_bytes().decode('utf-16')
        self.assertEqual(scope['outputs']['Emuera']['repeated_log_sha256'],
                         [scope['outputs']['Emuera']['sha256']] * 2)
        for case_id, markers in expected.items():
            case = self.cases[case_id]
            self.assertEqual(case['verdict'], 'different_scoped')
            evidence = case['recovered_evidence']
            inputs = [self.raw_assets[i] for i in evidence['inputs']['shared_inputs']]
            self.assertEqual({x['sha256'] for x in inputs}, {
                '45d5f394dbd3c6573df4698376afc4d3d4d605befda6501a29861c869e8118c7',
                'f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc',
            })
            self.assertTrue(all('shared_batch' in x['source'] for x in inputs))
            native = self.raw_assets[evidence['outputs']['Emuera'][0]]
            py = self.raw_assets[evidence['outputs']['PyEmuera'][0]]
            self.assertEqual(native['sha256'], scope['outputs']['Emuera']['sha256'])
            self.assertEqual(py['sha256'], scope['outputs']['PyEmuera_3.0.0']['sha256'])
            self.assertIn('shared_batch', native['role'])
            self.assertIn('historical_shared_batch', py['role'])
            for marker in markers:
                self.assertIn(marker, native_text)
                self.assertIn(marker, py_text)
            source_links = evidence['supplemental_links']
            self.assertTrue(any(x.get('path') == 'evidence/chara-array-invocation-161/manifest.json'
                                and x.get('sha256') == hashlib.sha256(
                                    (ROOT / 'evidence/chara-array-invocation-161/manifest.json').read_bytes()
                                ).hexdigest() for x in source_links))
        html = (ROOT / 'docs/survey-browser.html').read_text(encoding='utf-8')
        self.assertIn('chara-array-invocation-161', html)
        self.assertIn('Native log CHARARRAY0–23', html)
        self.assertIn('CSV is an empty directory', html)
        payload_match = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(payload_match)
        payload = json.loads(payload_match.group(1))
        rendered = {row['i']: row for row in payload['scenarios']}
        for case_id in expected:
            evidence = rendered[case_id]['rawEvidence']
            linked = [payload['rawAssets'][i] for i in evidence['inputs']['shared_inputs']]
            linked += [payload['rawAssets'][i] for i in evidence['outputs']['Emuera']]
            linked += [payload['rawAssets'][i] for i in evidence['outputs']['PyEmuera']]
            self.assertTrue(any(x['path'].endswith('SEARCHBOUND01.ERB') for x in linked))
            self.assertTrue(any(x['path'].endswith('native-01-and-02.log') for x in linked))
            self.assertTrue(any(x['path'].endswith('pyemuera-3.0.0.log') for x in linked))


if __name__ == '__main__':
    unittest.main()

    def test_throw01_assert02_link_frozen_stop_observations(self):
        expected_pyz = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
        throw_scope = json.loads((ROOT / 'evidence/throw-stop-20261113-62/manifest.json').read_bytes())
        assert_scope = json.loads((ROOT / 'evidence/assert-command-20261113-111/manifest.json').read_bytes())
        self.assertEqual(throw_scope['historical_pyemuera_3_0_pyz_sha256'], expected_pyz)
        self.assertEqual(assert_scope['historical_pyemuera_3_0_pyz_sha256'], expected_pyz)
        self.assertEqual(throw_scope['original_comparison']['sha256'],
                         'f2253b7553e4c3b9d69476b299dc8baf28d776265289cbe3f9f75c468852a95d')
        self.assertEqual(assert_scope['original_comparison']['sha256'],
                         'ead836ef7078996ffc276439366115e6f2cdcbc3630da3b5de5200ffd1e15ff2')
        self.assertIn('native-cases/THROW01-da9aec77/probe.json',
                      throw_scope['retained_private_with_sha256'])
        for case_id, collection in (('THROW01', 'throw-stop-20261113-62'),
                                    ('ASSERT02', 'assert-command-20261113-111')):
            case = self.cases[case_id]
            self.assertEqual(case['verdict'], 'different_scoped')
            self.assertEqual(case['verdict'], self.audit[case_id]['verdict'])
            evidence = case['recovered_evidence']
            self.assertTrue(evidence['inputs']['case_linked_evidence'])
            self.assertTrue(evidence['inputs']['shared_inputs'])
            self.assertTrue(evidence['outputs']['Emuera'])
            self.assertTrue(evidence['outputs']['PyEmuera'])
            links = evidence['supplemental_links']
            self.assertTrue(any(x.get('collection') == collection
                                and x.get('path', '').endswith('/manifest.json') for x in links))
            self.assertEqual(links, self.audit[case_id]['evidence']['supplemental_links'])
        native_throw = (ROOT / 'evidence/throw-stop-20261113-62/outputs/native-emuera.log').read_bytes()
        self.assertIn('THROW_MARKER', native_throw.decode('utf-16'))
        py_stderr = (ROOT / 'evidence/throw-stop-20261113-62/outputs/pyemuera-3.0.0.stderr.txt').read_bytes()
        self.assertIn(b'E_SCRIPT', py_stderr)
        assert_stderr = (ROOT / 'evidence/assert-command-20261113-111/outputs/pyemuera-3.0.0-debug.stderr.bin').read_bytes()
        self.assertIn(b'E_ASSERT', assert_stderr)
        html = (ROOT / 'docs/survey-browser.html').read_text(encoding='utf-8')
        self.assertIn('throw-stop-20261113-62', html)
        self.assertIn('assert-command-20261113-111', html)

    def test_saveio204_delete_readonly_links_masked_native_logs(self):
        scope = json.loads((ROOT /
            'evidence/save-io-boundaries-20261113-204/delete_readonly/manifest.json').read_bytes())
        self.assertEqual(scope['product_commit'], '635ec6bee0d22d8b945c44d6d5b7c1336d099656')
        self.assertEqual(scope['original_input_and_settings']['ERB/SEARCHBOUND01.ERB']['sha256'],
                         'e1e9e1e5c0eb2a14a6516b7b33a7f4b5fd423314d657a372545c4767bdaeb9fd')
        self.assertEqual(scope['original_input_and_settings']['emuera.config']['sha256'],
                         'f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc')
        self.assertEqual(scope['original_input_and_settings']['save03.sav']['sha256'],
                         '16ae0519e262fbf4d903cae3a01e10295e2fc249a5ad2fb66f171ab4ebe4e8d3')
        runs = {item['run']: item for item in scope['outputs']['Emuera']['runs']}
        self.assertEqual(runs['native-01']['original_sha256'],
                         '3aed5195d5d6b267875ad9ce348bd6d5501974c41d47e0ab7816eccf611dcaa9')
        self.assertEqual(runs['native-02']['original_sha256'],
                         'b63cfea4805932484e4944ca5ab067e120eb3b7b5fe4d50b9ddd6794cf20ec04')
        for item in runs.values():
            masked = (ROOT / item['masked_derived_path']).read_bytes().decode('utf-16')
            self.assertNotIn('Private_Dev', masked)
            self.assertIn('save03.sav', masked)
        excerpt = json.loads((ROOT /
            'evidence/save-io-boundaries-20261113-204/delete_readonly/COMPARISON.delete_readonly.masked.json'
            ).read_bytes())
        self.assertEqual(excerpt['source']['original_sha256'],
                         '10326456489921840a7653033a6a39d7f80b37958e9de8ec60e0679a3ad05d5b')
        case = self.cases['SAVEIO204_delete_readonly']
        self.assertEqual(case['verdict'], 'different_scoped')
        self.assertEqual(case['verdict'], self.audit['SAVEIO204_delete_readonly']['verdict'])
        evidence = case['recovered_evidence']
        self.assertEqual(len(evidence['outputs']['Emuera']), 2)
        self.assertEqual(len(evidence['outputs']['PyEmuera']), 1)
        self.assertEqual(evidence['supplemental_links'],
                         self.audit['SAVEIO204_delete_readonly']['evidence']['supplemental_links'])
        html = (ROOT / 'docs/survey-browser.html').read_text(encoding='utf-8')
        self.assertIn('save-io-boundaries-20261113-204', html)
        self.assertIn('635ec6bee0d22d8b945c44d6d5b7c1336d099656', html)

    def test_initrand260_cards_share_input_and_link_both_observations(self):
        scope = json.loads((ROOT / 'evidence/initrand-index-narrowing-20261113-260/manifest.json').read_bytes())
        self.assertEqual(scope['product_commit'], 'd983a6dc7921a224a1a1cd3efdcd36e5df749abe')
        self.assertEqual(scope['outputs']['Emuera']['sha256'],
                         '8f6bfe64d12daaa77a864bd27f23beddb745bfa90ea32ea6dae7905ebc637575')
        self.assertEqual(scope['outputs']['PyEmuera_3_0_0']['log']['sha256'],
                         'bac962de5bbe703670ebe41964f7a08929658f063495c1995fef07ef50034811')
        verdicts = {'INITRAND260_word_narrowing': 'matched_scoped',
                    'INITRAND260_negative_index': 'different_scoped'}
        for case_id, verdict in verdicts.items():
            case = self.cases[case_id]
            self.assertEqual(case['verdict'], verdict)
            self.assertEqual(case['verdict'], self.audit[case_id]['verdict'])
            evidence = case['recovered_evidence']
            shared = [self.raw_assets[i] for i in evidence['inputs']['shared_inputs']]
            self.assertEqual({x['sha256'] for x in shared}, {
                '0a936d405ff529c68ce9ea11c555be96e4b34b35d747d8ce4a9e0e39c63b9908',
                'f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc',
            })
            self.assertEqual(evidence['supplemental_links'],
                             self.audit[case_id]['evidence']['supplemental_links'])
        masked = (ROOT / 'evidence/initrand-index-narrowing-20261113-260/COMPARISON.masked.json').read_bytes()
        self.assertNotIn(b'Private_Dev', masked)
        self.assertIn(b'negative_index_stop_reach_difference_supported', masked)
        html = (ROOT / 'docs/survey-browser.html').read_text(encoding='utf-8')
        self.assertIn('initrand-index-narrowing-20261113-260', html)
        self.assertIn('d983a6dc7921a224a1a1cd3efdcd36e5df749abe', html)

if __name__ == '__main__':
    unittest.main()
