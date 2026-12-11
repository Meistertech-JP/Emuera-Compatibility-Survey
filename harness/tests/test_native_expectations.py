"""Keep Native compatibility and implementation-version comparisons independent."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'playlists'))
from native_replay import (adapter_diagnostics, execute, merge_recovered_main, native_command,
                           normalize_analysis_path, plan, read_adapter, read_compatibility_capture)
from native_expectations import (NATIVE_ERB_ABORT, NATIVE_ERH_INVALID_HEADER, NATIVE_INDEX_READ_FAULT, NATIVE_MACRO_READ_FAULT, NATIVE_SCRIPT_END, NATIVE_SHA256,
                                 change_from_native, compare, identity, load, pyemuera_diagnostics)


class NativeComparisonTest(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        evidence = self.root / 'evidence'
        evidence.mkdir()
        self.ledger = self.root / 'cases/native-expectations'
        self.ledger.mkdir(parents=True)
        raw = 'RESULT=7 \r\n'.encode('utf-16')
        (evidence / 'native.log').write_bytes(raw)
        self.row = {
            'id': 'test-case', 'condition_key': '0' * 64,
            'native_sha256': NATIVE_SHA256, 'scope_ja': '式の戻り値', 'scope_en': 'Expression result',
            'missing': [], 'checks': [{'kind': 'line', 'channel': 'stdout', 'prefix': 'RESULT=',
                                        'expected': {'path': 'evidence/native.log',
                                                     'sha256': sha256(raw).hexdigest(),
                                                     'encoding': 'utf-16', 'line': 1}}],
        }
        self.key = self.row['id'], self.row['condition_key']

    def contract(self):
        (self.ledger / 'main.jsonl').write_bytes(json.dumps(self.row).encode() + b'\n')
        return load(self.root, 'main', {self.key})[self.key]

    def test_stdout_transcript_preserves_trailing_spaces_and_additional_lines(self):
        check = self.row['checks'][0]
        check['kind'] = 'transcript'
        del check['prefix'], check['expected']['line']
        contract = self.contract()
        self.assertEqual(compare(contract, {'stdout': 'RESULT=7 \n'})['outcome'], 'matched_scoped')
        for text in ('RESULT=7\n', 'RESULT=7 \nEXTRA\n'):
            self.assertEqual(compare(contract, {'stdout': text})['outcome'], 'different')

    def test_only_matching_structured_index_fault_has_native_index_projection(self):
        diagnostic = f'ERB/CASE.ERB:10: E_INDEX: {NATIVE_INDEX_READ_FAULT}\n'
        self.assertEqual(pyemuera_diagnostics(diagnostic, 1)['unexpected_index_stop'], ['case.erb', 10])
        self.assertNotIn('unexpected_index_stop', pyemuera_diagnostics(diagnostic, 0))
        self.assertNotIn('unexpected_index_stop', pyemuera_diagnostics(diagnostic.replace('E_INDEX', 'E_TYPE'), 1))
        self.assertNotIn('unexpected_index_stop', pyemuera_diagnostics(diagnostic.replace('.ERB', '.ERH'), 1))

    def test_matching_old_value_does_not_establish_native_compatibility(self):
        contract = self.contract()
        current = previous = {'stdout': 'RESULT=4 \n'}
        self.assertEqual(current, previous)
        self.assertEqual(compare(contract, current)['outcome'], 'different')

    def test_different_old_value_can_be_an_improvement(self):
        contract = self.contract()
        previous = compare(contract, {'stdout': 'RESULT=4 \n'})['outcome']
        current = compare(contract, {'stdout': 'RESULT=7 \n'})['outcome']
        self.assertEqual(current, 'matched_scoped')
        self.assertEqual(change_from_native(current, previous), 'compatibility_improvement')
        self.assertEqual(change_from_native(previous, current), 'regression')

    def test_saved_compatibility_capture_checks_engine_conditions_and_raw_streams(self):
        case, key = self.key
        engine_pin = '1' * 64
        cases = {case: (key,)}
        summary = {'mode': 'compatibility', 'engine_sha256': engine_pin, 'native_sha256': NATIVE_SHA256,
                   'replay_inputs': {'suite': 'main', 'candidate_adapter': 'builtin-pyemuera',
                                     'candidate_capture': 'executed', 'comparison_host': {'os': 'linux'},
                                     'conditions_sha256': identity(cases)}}
        raw = {'stdout': b'RESULT=7 \n', 'stderr': b''}
        streams = {name: {'sha256': sha256(value).hexdigest(), 'size': len(value)}
                   for name, value in raw.items()}
        receipt = {'termination': 'exit', 'exit_code': 0, 'streams': streams}
        row = {'id': case, 'conditions': [{'condition_key': key, 'candidate_run': receipt}]}
        archive_path = self.root / 'saved.zip'

        def write_archive(std_out):
            with ZipFile(archive_path, 'w') as archive:
                archive.writestr('linux/summary.json', json.dumps(summary))
                archive.writestr('linux/cases.jsonl', json.dumps(row) + '\n')
                archive.writestr('objects/' + streams['stdout']['sha256'], std_out)
                archive.writestr('objects/' + streams['stderr']['sha256'], raw['stderr'])

        write_archive(raw['stdout'])
        captures, source = read_compatibility_capture(archive_path, 'main', 'linux', engine_pin, cases)
        self.assertEqual(source['platform'], 'linux')
        self.assertEqual(compare(self.contract(), captures[key][1])['outcome'], 'matched_scoped')
        with self.assertRaisesRegex(ValueError, 'requested engine'):
            read_compatibility_capture(archive_path, 'main', 'linux', '2' * 64, cases)
        with self.assertRaisesRegex(ValueError, 'do not match'):
            read_compatibility_capture(archive_path, 'main', 'linux', engine_pin, {case: ('9' * 64,)})
        write_archive(raw['stdout'].replace(b'7', b'8'))
        with self.assertRaisesRegex(ValueError, 'stream digest mismatch'):
            read_compatibility_capture(archive_path, 'main', 'linux', engine_pin, cases)

    def test_missing_ambiguous_and_partial_observations_do_not_pass(self):
        observation = {'stdout': 'RESULT=7 \n'}
        self.assertEqual(compare(None, observation)['outcome'], 'unverified')
        self.assertEqual(compare(self.contract(), None)['outcome'], 'execution_unavailable')
        self.assertEqual(compare(self.contract(), {'stdout': observation['stdout'] * 2})['outcome'], 'unverified')
        self.row['missing'] = ['A required variable was not observed']
        self.assertEqual(compare(self.contract(), observation)['outcome'], 'unverified')

    def test_checks_preserve_spaces_and_reject_a_wrong_engine_pin(self):
        self.assertEqual(compare(self.contract(), {'stdout': 'RESULT=7\n'})['outcome'], 'different')
        self.row['native_sha256'] = 'e' * 64
        with self.assertRaisesRegex(ValueError, 'Invalid Native expectation'):
            self.contract()

    def test_ordered_lines_cannot_reuse_one_occurrence(self):
        first = self.row['checks'][0]
        del first['prefix']
        self.row['checks'] = [first, first]
        contract = self.contract()
        self.assertEqual(compare(contract, {'stdout': 'RESULT=7 \n'})['outcome'], 'different')
        self.assertEqual(compare(contract, {'stdout': 'RESULT=7 \nRESULT=7 \n'})['outcome'], 'matched_scoped')

    def test_header_declaration_stop_preserves_location_and_reason(self):
        reason = 'GLOBALとCONSTキーワードは同時に指定できません'
        body = f'Now Loading...\r\n警告Lv2:VALUE.ERH:1行目:{reason}\r\nERHの読み込み中にエラーが発生したため処理を終了しました\r\n'
        raw = body.encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(raw)
        self.row['checks'] = [dict(kind='erh_load_stop', channel='erh_load_stop',
                                   expected=dict(path='evidence/native.log', encoding='utf-16', line=2,
                                                 sha256=sha256(raw).hexdigest()))]
        contract = self.contract()
        stderr = f'ERB/VALUE.ERH:1: E_DECLARATION: {reason}\n'
        parsed = pyemuera_diagnostics(stderr, 1, 'Now Loading...\n')
        self.assertEqual(compare(contract, parsed)['outcome'], 'matched_scoped')
        wrong_line = pyemuera_diagnostics(stderr.replace(':1:', ':2:'), 1, 'Now Loading...\n')
        self.assertEqual(compare(contract, wrong_line)['outcome'], 'different')
        after_entry = pyemuera_diagnostics(stderr, 1, 'Now Loading...\nENTERED\n')
        self.assertEqual(compare(contract, after_entry)['outcome'], 'different')

    def test_script_end_uses_both_native_lines_without_inventing_a_location(self):
        raw = ('\r\n'.join(NATIVE_SCRIPT_END) + '\r\n').encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(raw)
        source = self.row['checks'][0]['expected']
        source['sha256'] = sha256(raw).hexdigest()
        self.row['checks'] = [dict(kind='script_end', channel='script_end', expected=source)]
        contract = self.contract()
        diagnostic = raw.decode('utf-16')
        structured = {'stop': {'kind': 'script_end', 'message': NATIVE_SCRIPT_END[1]}}
        self.assertEqual(compare(contract, adapter_diagnostics(json.dumps(structured).encode()))['outcome'], 'matched_scoped')
        self.assertEqual(compare(contract, pyemuera_diagnostics(diagnostic, 1))['outcome'], 'matched_scoped')
        self.assertEqual(compare(contract, pyemuera_diagnostics('', 0))['outcome'], 'different')
        self.assertEqual(compare(contract, pyemuera_diagnostics(diagnostic.replace('です', 'です '), 1))['outcome'], 'unverified')
        source['line'] = 2
        with self.assertRaisesRegex(ValueError, 'Unrecognized Native script-end diagnostic'):
            self.contract()

    def test_native_null_reference_reason_without_erb_location(self):
        raw = ("予期しないエラーが発生しました:Emuera1824+v24\r\n" +
               NATIVE_MACRO_READ_FAULT + "\r\n").encode("utf-16")
        (self.root / "evidence/native.log").write_bytes(raw)
        source = dict(self.row['checks'][0]['expected'], sha256=sha256(raw).hexdigest(), line=2)
        self.row['checks'] = [dict(kind='stop_reason', channel='diagnostic_message', expected=source)]
        contract = self.contract()
        for reason, outcome in ((NATIVE_MACRO_READ_FAULT, 'matched_scoped'), ('null', 'different')):
            with self.subTest(reason=reason):
                observation = pyemuera_diagnostics(f'ERB/CASE.ERB:120: E_FLOW: {reason}\n', 1)
                self.assertEqual(compare(contract, observation)['outcome'], outcome)
        self.assertEqual(compare(contract, pyemuera_diagnostics('', 0))['outcome'], 'different')
        source['line'] = 1
        with self.assertRaisesRegex(ValueError, 'Unrecognized Native stop reason'):
            self.contract()

    def test_rendered_difference_has_no_semantic_verdict(self):
        self.row['checks'][0]['kind'] = 'rendered_line'
        result = compare(self.contract(), {'stdout': 'RESULT=\n7 \n'})
        self.assertEqual(result['checks'][0]['outcome'], 'text_difference_unclassified')
        self.assertEqual(result['outcome'], 'unverified')

    def test_erb_load_stop_binds_reason_location_and_abort(self):
        reason = '参照型変数には初期値を設定できません'
        warning = f'警告Lv2:MAIN.ERB:4行目:{reason}'
        raw = f'Now Loading...\r\n{warning}\r\n#DIM REF R = 7\r\n{NATIVE_ERB_ABORT}\r\n'.encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(raw)
        check = self.row['checks'][0]
        check.update(kind='erb_load_stop', channel='erb_load_stop')
        check.pop('prefix')
        check['expected'].update(sha256=sha256(raw).hexdigest(), line=2)
        contract = self.contract()
        declaration_error = f'ERB/MAIN.ERB:4: E_DECLARATION: {reason}\n'
        load_error = f'ERB/MAIN.ERB:4: E_LOAD: {NATIVE_ERB_ABORT}\n'
        stdout = raw.decode('utf-16')
        structured = {'stop': {'kind': 'erb_load', 'file': 'MAIN.ERB', 'line': 4, 'message': reason}}
        self.assertEqual(compare(contract, adapter_diagnostics(json.dumps(structured).encode()))['outcome'],
                         'matched_scoped')
        for stderr, output in ((declaration_error, 'Now Loading...\n'), (load_error, stdout)):
            with self.subTest(stderr=stderr):
                self.assertEqual(compare(contract, pyemuera_diagnostics(stderr, 1, output))['outcome'],
                                 'matched_scoped')
                self.assertEqual(compare(contract, pyemuera_diagnostics(stderr, 0, output))['outcome'],
                                 'unverified')
        for mutated in (stdout.replace('Lv2', 'Lv1'), stdout.replace('4行目', '5行目'),
                        stdout.replace(NATIVE_ERB_ABORT, 'CONTINUED')):
            self.assertEqual(compare(contract, pyemuera_diagnostics(load_error, 1, mutated))['outcome'],
                             'unverified')
        changed = pyemuera_diagnostics(load_error, 1, stdout.replace(reason, reason + ' '))
        self.assertEqual(compare(contract, changed)['outcome'], 'different')
        bad_raw = raw.decode('utf-16').replace(NATIVE_ERB_ABORT, 'CONTINUED').encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(bad_raw)
        check['expected']['sha256'] = sha256(bad_raw).hexdigest()
        with self.assertRaisesRegex(ValueError, 'Unrecognized Native ERB declaration load stop'):
            self.contract()

    def test_wrapped_output_requires_an_explicit_adjacent_row_and_preserves_spacing(self):
        raw = 'BEFORE  \r\n 7 \r\nUNRELATED\r\n'.encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(raw)
        check = self.row['checks'][0]
        check['kind'] = 'wrapped_output_line'
        check.pop('prefix')
        check['expected'].update(sha256=sha256(raw).hexdigest(), continuation_line=2)
        contract = self.contract()
        self.assertEqual(compare(contract, {'stdout': 'BEFORE   7 \n'})['outcome'], 'matched_scoped')
        self.assertEqual(compare(contract, {'stdout': 'BEFORE 7 \n'})['outcome'], 'different')
        self.assertEqual(compare(contract, {'stdout': 'BEFORE  \n 7 \n'})['outcome'], 'different')
        check['expected']['continuation_line'] = 3
        with self.assertRaisesRegex(ValueError, 'bind two adjacent display rows'):
            self.contract()

    def test_wrapped_range_preserves_every_character_and_requires_an_unambiguous_end(self):
        raw = 'OBS=[a  \r\nb\r\n c]\r\nEND\r\n'.encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(raw)
        check = self.row['checks'][0]
        check['kind'] = 'wrapped_output_line'
        check.pop('prefix')
        check['expected'].update(sha256=sha256(raw).hexdigest(), last_line=3)
        contract = self.contract()
        self.assertEqual(compare(contract, {'stdout': 'OBS=[a  b c]\n'})['outcome'], 'matched_scoped')
        self.assertEqual(compare(contract, {'stdout': 'OBS=[a b c]\n'})['outcome'], 'different')
        check['expected']['continuation_line'] = 2
        with self.assertRaisesRegex(ValueError, 'two to eight adjacent display rows'):
            self.contract()

    def test_logical_output_accepts_the_native_rows_and_the_same_print_on_one_line(self):
        raw = 'STATE=ABC \r\n DEF\r\nDONE\r\n'.encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(raw)
        check = self.row['checks'][0]
        check.update(kind='logical_output_line', prefix='STATE=')
        check['expected'].update(sha256=sha256(raw).hexdigest(), last_line=2)
        contract = self.contract()
        for text in ('STATE=ABC \r\n DEF', 'STATE=ABC  DEF'):
            result = compare(contract, {'stdout': text})
            self.assertEqual(result['outcome'], 'matched_scoped')
            self.assertEqual(result['checks'][0]['actual'], text.splitlines())
        for text in ('STATE=ABC DEF', 'STATE=ABC \nOTHER\n DEF', 'STATE=AB\nC  DEF'):
            self.assertEqual(compare(contract, {'stdout': text})['outcome'], 'different')
        self.assertEqual(compare(contract, {'stdout': 'STATE=?\nSTATE=ABC  DEF'})['outcome'], 'unverified')
        self.assertEqual(compare(contract, {})['outcome'], 'unverified')
        self.row['checks'].append(dict(kind='line', channel='stdout',
                                      expected=dict(check['expected'], line=2)))
        self.assertEqual(compare(self.contract(), {'stdout': 'STATE=ABC \n DEF'})['outcome'], 'different')

    def test_analysis_transcript_rejects_extra_warning_and_preserves_source_text(self):
        check = self.row['checks'][0]
        check.update(kind='transcript', channel='analysis_log')
        check.pop('prefix')
        check['expected'].pop('line')
        contract = self.contract()
        self.assertEqual(compare(contract, {'analysis_log': 'RESULT=7 \n'})['outcome'], 'matched_scoped')
        self.assertEqual(compare(contract, {'analysis_log': 'RESULT=7 \nWarning\n'})['outcome'], 'different')
        self.assertEqual(compare(contract, {'stdout': 'RESULT=7 \n'})['outcome'], 'unverified')
        source = str(self.root) + '/ERB/MAIN.ERB'
        text = source + '読み込み中・・・\n' + f'警告Lv1:{source}:4行目:警告\n表示={source}\n'
        self.assertEqual(normalize_analysis_path(text, self.root),
                         'ERB/MAIN.ERB読み込み中・・・\n警告Lv1:ERB/MAIN.ERB:4行目:警告\n' + f'表示={source}\n')

    def test_stop_transcript_detects_an_unexpected_helper(self):
        text = ('Now Loading...\r\nBEFORE\r\nKEY_EVAL\r\n'
                'MAIN.ERBの3行目でエラーが発生しました:Emuera1824+v24\r\n')
        raw = text.encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(raw)
        self.row['checks'] = [
            dict(kind='before_native_stop', channel='stdout',
                 expected=dict(path='evidence/native.log', sha256=sha256(raw).hexdigest(),
                               encoding='utf-16', line=4)),
        ]
        contract = self.contract()
        self.assertEqual(compare(contract, {'stdout': 'Now Loading...\nBEFORE\nKEY_EVAL\n'})['outcome'],
                         'matched_scoped')
        observed = {'stdout': 'Now Loading...\nBEFORE\nVALUE_EVAL\nKEY_EVAL\n'}
        self.assertEqual(compare(contract, observed)['outcome'], 'different')
        self.row['checks'][0]['expected']['line'] = 3
        with self.assertRaisesRegex(ValueError, 'Missing boundary'):
            self.contract()

    def test_selected_state_requires_observed_values_and_preserves_types(self):
        raw = b'{"RESULT:0":7,"RESULTS:0":""}'
        source = self.root / 'evidence' / 'state.json'
        source.write_bytes(raw)
        self.row['checks'] = [
            dict(kind='selected_state', channel='selected_state',
                 expected=dict(path='evidence/state.json', sha256=sha256(raw).hexdigest())),
        ]
        contract = self.contract()
        self.assertEqual(compare(contract, {})['outcome'], 'unverified')
        self.assertEqual(compare(contract, {'selected_state': {'RESULT:0': 7, 'RESULTS:0': ''}})['outcome'],
                         'matched_scoped')
        self.assertEqual(compare(contract, {'selected_state': {'RESULT:0': '7', 'RESULTS:0': ''}})['outcome'],
                         'different')
        for changed in (b'{"RESULT:0":8}', b'{"RESULT:0":7,"RESULT:0":8}', b'{"RESULT:0":true}'):
            source.write_bytes(changed)
            with self.assertRaises(ValueError):
                self.contract()
        for invalid in (b'{"RESULT:0":7,"RESULT:0":8}', b'{"RESULT:0":true}'):
            source.write_bytes(invalid)
            self.row['checks'][0]['expected']['sha256'] = sha256(invalid).hexdigest()
            with self.assertRaises(ValueError):
                self.contract()

    def test_savetext_restores_original_collision_without_changing_erb(self):
        root = Path(__file__).resolve().parents[2]
        cases, recipes = plan('main')
        index = json.loads((root / 'evidence/mixed-text-array-original-historical/index.json').read_bytes())
        ids = ['TEXTFILECOLLISION_SAVETEXTCMD', 'TEXTFILECOLLISION_SAVETEXTEXPR']
        for case in ids:
            with self.subTest(case=case):
                condition, = cases[case]
                recipe = recipes[condition]
                source = index['cases'][case]
                self.assertEqual(recipe['arguments'], ['.'])
                self.assertEqual(recipe['stdin_hex'], '')
                self.assertEqual(set(recipe['empty_dirs']), {'CSV', *source['precreated_directories']})
                self.assertEqual({name: sha256(raw).hexdigest() for name, raw in recipe['files'].items()},
                                 {name: ref['sha256'] for name, ref in source['inputs'].items()})

    def test_printdw_replays_the_original_enter_and_binds_the_entire_outputlog(self):
        root = Path(__file__).resolve().parents[2]
        cases, recipes = plan('main')
        ids = ('PRINTDWEMPTY01', 'PRINTDWSPACE01')
        selected = {(case, cases[case][0]) for case in ids}
        contracts = load(root, 'main', {(case, key) for case, keys in cases.items() for key in keys})
        for case, key in sorted(selected):
            with self.subTest(case=case):
                recipe = recipes[key]
                self.assertEqual(recipe['stdin_hex'], '0a')
                self.assertEqual(recipe['empty_dirs'], ['CSV'])
                self.assertEqual(set(recipe['files']), {f'ERB/{case}.ERB', 'emuera.config'})
                check, = contracts[case, key]['checks']
                self.assertEqual((check['channel'], check['kind']), ('outputlog', 'transcript'))
                line = ' ' if case == 'PRINTDWEMPTY01' else 'X  Y'
                self.assertIn(line, check['value'])

    def test_printdata_wait_replays_the_recorded_crlf_and_reads_the_game_log(self):
        root = Path(__file__).resolve().parents[2]
        cases, recipes = plan('main')
        original = json.loads((root/'evidence/printdata-original-results/index.json').read_bytes())['cases']
        controls = {case: row for case,row in original.items() if row['candidate']['stdin_hex']}
        self.assertEqual(len(controls), 7)
        contracts = load(root, 'main', {(case, key) for case, keys in cases.items() for key in keys})
        for case, row in controls.items():
            with self.subTest(case=case):
                key, = cases[case]
                recipe = recipes[key]
                self.assertEqual(bytes.fromhex(recipe['stdin_hex']), b'\r\n')
                self.assertEqual(recipe['stdin_hex'], row['candidate']['stdin_hex'])
                self.assertEqual({name:sha256(data).hexdigest() for name,data in recipe['files'].items()},
                                 row['inputs_sha256'])
                checks = contracts[case,key]['checks']
                self.assertEqual({check['channel'] for check in checks}, {'outputlog'})
                self.assertTrue(any(check.get('line','').startswith('DERIVED_DONE ') for check in checks))

    def test_displaylines_restores_the_native_filename_and_keeps_the_empty_csv(self):
        cases, recipes = plan('main')
        key, = cases['DISPLAYLINES202_C202_20']
        recipe = recipes[key]
        self.assertEqual(recipe['empty_dirs'], ['CSV'])
        self.assertEqual(set(recipe['files']), {'ERB/SEARCHBOUND01.ERB', 'emuera.config'})
        self.assertEqual({cases[f'DISPLAYLINES202_C202_{number:02d}'] for number in range(1, 21)}, {(key,)})

    def test_printlist_uses_the_same_fixed_capture_and_original_csv_on_both_hosts(self):
        root = Path(__file__).resolve().parents[2]
        evidence = root / 'evidence/native-v24/playlist-replays-review05'
        identity = json.loads((evidence / 'main-printlist-original-csv-bindings-5422d81f.json').read_bytes())
        shared = identity['capture']
        files = {name: ref['sha256'] for name, ref in identity['files'].items()}
        self.assertEqual(sum(name.startswith('CSV/') for name in files), 8)
        self.assertEqual(len(identity['cases']), 15)
        cases, recipes = plan('main')
        self.assertEqual(sha256((root / shared['outputlog']).read_bytes()).hexdigest(), shared['sha256'])
        with ZipFile(root / shared['archive']) as original, ZipFile(
                evidence / 'main-printlist-original-csv-replays-5422d81f.zip') as followup:
            for host in ('windows', 'linux'):
                member = f'{host}/cases.jsonl'
                prior = next(r for r in map(json.loads, original.read(member).splitlines())
                             if r['id'] == shared['source_case'])['conditions'][0]
                for row in map(json.loads, followup.read(member).splitlines()):
                    self.assertEqual(row['outcome'], 'matched_scoped')
                    key, = cases[row['id']]
                    receipt, = row['conditions']
                    self.assertEqual(receipt['condition_key'], key)
                    self.assertEqual(prior['condition_key'], key)
                    self.assertTrue(receipt['candidate_run']['capture_reused'])
                    self.assertEqual(receipt['candidate_run']['streams'], prior['candidate_run']['streams'])
                    self.assertEqual({n: sha256(v).hexdigest() for n, v in recipes[key]['files'].items()}, files)

    def test_native_marker_sequences_reject_unexpected_side_effects_and_extra_occurrences(self):
        raw = 'loading\r\nCASE_BEFORE\r\nCASE_HELPER=1 \r\nstop\r\n'.encode('utf-16')
        (self.root / 'evidence/native.log').write_bytes(raw)
        check = self.row['checks'][0]
        check.update(kind='marker_sequence', prefix='CASE_')
        check['expected'].pop('line')
        check['expected']['sha256'] = sha256(raw).hexdigest()
        contract = self.contract()
        lines = 'CASE_BEFORE\nCASE_HELPER=1 \n'
        self.assertEqual(compare(contract, {'stdout': lines})['outcome'], 'matched_scoped')
        for extra in ('CASE_HELPER=1 \n', 'CASE_AFTER\n'):
            self.assertEqual(compare(contract, {'stdout': lines + extra})['outcome'], 'different')
        self.assertEqual(compare(contract, {'stdout': lines.replace('1 ', '1')})['outcome'], 'different')
        check['prefix'] = 'NO_MATCH_'
        with self.assertRaisesRegex(ValueError, 'no lines'):
            self.contract()

    def test_native_analysis_command_uses_only_the_bound_erb(self):
        args = ['--analysis', '{game}/ERB/MAIN.ERB', '--analysis-root', '{game}',
                '--analysis-log', '{game}/Analysis.log', '--debug']
        recipe = {'arguments': args, 'files': {'ERB/MAIN.ERB': b''}}
        self.assertEqual(native_command(recipe), (('-DEBUG', 'ERB/MAIN.ERB'), 'Analysis.log'))
        self.assertIsNone(native_command(dict(recipe, files={})))
        self.assertIsNone(native_command(dict(recipe, arguments=[*args, '--other'])))

    def test_native_debug_runtime_accepts_both_game_root_spellings(self):
        for root in ('.', '{game}'):
            for args in ([root, '--debug'], ['--debug', root]):
                self.assertEqual(native_command({'arguments': args}), (('-DEBUG',), 'emuera.log'))

    def test_native_stop_reason_is_compared_without_engine_prefix(self):
        evidence = self.root / 'evidence/native.log'
        raw = 'エラー内容：理由はこのまま  \r\n'.encode('utf-16')
        evidence.write_bytes(raw)
        check = self.row['checks'][0]
        check.update(kind='stop_reason', channel='diagnostic_message')
        check.pop('prefix')
        check['expected']['sha256'] = sha256(raw).hexdigest()
        contract = self.contract()
        stderr = 'ERB/FILE.ERB:7: E_INDEX: 理由はこのまま'
        exact = pyemuera_diagnostics(stderr + '  \r\n', 1)
        self.assertEqual(exact['diagnostic'], ['file.erb', 7])
        self.assertEqual(compare(contract, exact)['outcome'], 'matched_scoped')
        self.assertEqual(compare(contract, pyemuera_diagnostics(stderr, 1))['outcome'], 'different')
        self.assertEqual(compare(contract, pyemuera_diagnostics('', 0))['outcome'], 'different')
        self.assertEqual(compare(contract, pyemuera_diagnostics('', 1))['outcome'], 'unverified')

    def test_logical_reader_reason_strips_only_the_native_wrapper(self):
        wrapper = 'MinorShift.Emuera.Sub.CodeEE:'
        reason = "予期しない行連結終端記号'}'が見つかりました"
        evidence = self.root / 'evidence/native.log'
        check = self.row['checks'][0]
        check.update(kind='stop_reason', channel='diagnostic_message')
        check.pop('prefix')
        for prefix, expected in ((wrapper, reason), ('エラー内容：' + wrapper, wrapper + reason)):
            raw = (prefix + reason + '\r\n').encode('utf-16')
            evidence.write_bytes(raw)
            check['expected']['sha256'] = sha256(raw).hexdigest()
            self.assertEqual(compare(self.contract(), {'diagnostic_message': expected})['outcome'], 'matched_scoped')

    def test_erh_loader_rejection_requires_the_native_warning_and_loader_abort(self):
        warning = '警告Lv2:CONTEXT.ERH:1行目:この機能は現バージョンでは使えません\r\n'
        abort = 'ERHの読み込み中にエラーが発生したため処理を終了しました\r\n'
        evidence = self.root / 'evidence/native.log'
        check = self.row['checks'][0]
        check.update(kind='erh_load_rejection', channel='erh_load_rejection')
        check.pop('prefix')
        for source in (warning, warning + 'unrelated\r\n' + abort, warning + abort):
            raw = source.encode('utf-16')
            evidence.write_bytes(raw)
            check['expected']['sha256'] = sha256(raw).hexdigest()
            if source != warning + abort:
                with self.assertRaisesRegex(ValueError, 'Unrecognized Native ERH loader rejection'):
                    self.contract()
        contract = self.contract()
        stderr = 'ERB/CONTEXT.ERH:1: E_UNSUPPORTED: ERH directive #FUNCTIONS\r\n'
        observation = pyemuera_diagnostics(stderr, 1)
        self.assertEqual(compare(contract, observation)['outcome'], 'matched_scoped')
        self.assertEqual(compare(contract, pyemuera_diagnostics(stderr.replace(':1:', ':2:'), 1))['outcome'], 'different')
        for output, exit_code in ((stderr, 0), (stderr + stderr, 1),
                                  (stderr.replace('E_UNSUPPORTED', 'E_INDEX'), 1),
                                  (stderr.replace('CONTEXT.ERH', 'CONTEXT.ERB'), 1),
                                  (stderr.replace('#FUNCTIONS', '#OTHER'), 1)):
            self.assertEqual(compare(contract, pyemuera_diagnostics(output, exit_code))['outcome'], 'unverified')
        self.row['missing'] = ['native_natural_exit_or_unprinted_state_not_observed']
        result = compare(self.contract(), observation)
        self.assertEqual(result['checks'][0]['outcome'], 'matched')
        self.assertEqual(result['outcome'], 'unverified')

    def test_stop_type_is_preserved_for_native_unexpected_and_header_failures(self):
        evidence = self.root / 'evidence/native.log'
        check = self.row['checks'][0]
        check.pop('prefix')
        cases = (
            ('unexpected_stop', 'unexpected_runtime', 'MAIN.ERB', NATIVE_MACRO_READ_FAULT,
             'MAIN.ERBの2行目で予期しないエラーが発生しました:Emuera1824+v24\n' + NATIVE_MACRO_READ_FAULT),
            ('erh_header_line_rejection', 'header_load', 'HEADER.ERH', NATIVE_ERH_INVALID_HEADER,
             f'警告Lv2:HEADER.ERH:2行目:{NATIVE_ERH_INVALID_HEADER}\nERHの読み込み中にエラーが発生したため処理を終了しました'),
        )
        for channel, kind, name, message, log in cases:
            with self.subTest(kind=kind):
                raw = (log + '\n').encode('utf-16')
                evidence.write_bytes(raw)
                check.update(kind=channel, channel=channel)
                check['expected']['sha256'] = sha256(raw).hexdigest()
                contract = self.contract()
                self.assertEqual(compare(contract, pyemuera_diagnostics(log, 1))['outcome'], 'matched_scoped')
                self.assertEqual(compare(contract, pyemuera_diagnostics(log, 0))['outcome'], 'unverified')
                self.assertEqual(compare(contract, pyemuera_diagnostics(log.split('\n')[0], 1))['outcome'], 'unverified')
                stop = {'file': name, 'line': 2, 'message': message, 'kind': kind}
                actual = adapter_diagnostics(json.dumps({'stop': stop}).encode())
                self.assertEqual(compare(contract, actual)['outcome'], 'matched_scoped')
                stop['line'] = 3
                actual = adapter_diagnostics(json.dumps({'stop': stop}).encode())
                self.assertEqual(compare(contract, actual)['outcome'], 'different')

    def test_current_contracts_bind_the_six_conditions_without_changing_sealed_evidence(self):
        root = Path(__file__).resolve().parents[2]
        review = root / 'evidence/version-comparison-3.2.0/review-05-current'
        summary = json.loads((review / 'summary.json').read_bytes())
        for suite, expected in (
                ('main', {'CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116': [4, 4],
                          'UNICODE_UNIT_REGEX_OBSERVER_INVALID_STRLENU_20261116': [5, 8]}),
                ('syntax', {'GRAMMAR_SW_20261116_SW_ERH_FUNCTION': [1],
                            'GRAMMAR_RESIDUAL_20261116_ERH_FUNCTIONS': [1]})):
            with self.subTest(suite=suite):
                cases, _ = plan(suite)
                conditions = {(case, key) for case, keys in cases.items() for key in keys}
                sealed = (review / 'native-expectations' / f'{suite}.jsonl').read_bytes()
                checksum = summary['playlists'][suite]['native_compatibility']['expectations_sha256']
                self.assertEqual(sha256(sealed).hexdigest(), checksum)
                archived_conditions = conditions
                if suite == 'main':
                    recovered = root / 'harness/fixtures/main/recovered.jsonl'
                    archived_conditions = conditions | {
                        (row['id'], row['replaces_condition'])
                        for row in map(json.loads, recovered.read_bytes().splitlines())
                        if row.get('replaces_condition')
                    }
                previous = load(root, suite, archived_conditions, content=sealed)
                current = load(root, suite, conditions)
                for case, counts in expected.items():
                    keys = cases[case]
                    self.assertFalse(any(row['checks'] for (cid, _), row in previous.items() if cid == case))
                    bound = [current[case, key] for key in keys]
                    self.assertEqual([len(row['checks']) for row in bound], counts)
                    if suite == 'main':
                        self.assertTrue(all(row['missing'] for row in bound))
                        original, followup = bound
                        self.assertTrue(all('/original-stops/' in check['expected']['path'] for check in original['checks']))
                        self.assertTrue(all('/verified-followups/' in check['expected']['path'] for check in followup['checks']))
                    else:
                        self.assertFalse(bound[0]['missing'])
                        check = bound[0]['checks'][0]
                        self.assertEqual(check['kind'], 'erh_load_rejection')
                        self.assertEqual(check['value'], ['context.erh', 1])
                        self.assertTrue(check['expected']['path'].endswith(f'/{case}.utf16.bin'))


    def test_an_independent_adapter_supplies_a_pinned_stop_observation(self):
        evidence = self.root / 'evidence/native.log'
        raw = 'FILE.ERBの7行目でエラーが発生しました:Emuera1824+v24\r\n'.encode('utf-16')
        evidence.write_bytes(raw)
        check = self.row['checks'][0]
        check.update(kind='stop_location', channel='diagnostic')
        check.pop('prefix')
        check['expected']['sha256'] = sha256(raw).hexdigest()
        contract = self.contract()

        engine = self.root / 'engine.py'
        engine.write_text(
            "from pathlib import Path\n"
            "Path('diag.json').write_bytes("
            "b'{\"stop\":{\"file\":\"File.ERB\",\"line\":7,\"message\":\"test\"}}')\n"
            "raise SystemExit(1)\n", encoding='utf-8')
        config = self.root / 'adapter.json'
        adapter = {'argv': [sys.executable, '-I', '-B', '{engine}'], 'stdout_encoding': 'utf-8',
                   'diagnostics': 'survey-json', 'diagnostic_file': 'diag.json'}
        config.write_bytes(json.dumps(adapter).encode())
        recipe = {'empty_dirs': [], 'files': {}, 'arguments': [], 'stdin_hex': ''}
        output = self.root / 'capture'
        receipt, observation = execute(engine, read_adapter(config, engine), recipe, output, 5)
        diagnostic = (output / 'adapter_diagnostic.json').read_bytes()
        self.assertEqual(receipt['streams']['adapter_diagnostic']['sha256'], sha256(diagnostic).hexdigest())
        self.assertEqual(compare(contract, observation)['outcome'], 'matched_scoped')

        adapter['diagnostic_file'] = 'unwritten.json'
        config.write_bytes(json.dumps(adapter).encode())
        _, observation = execute(engine, read_adapter(config, engine), recipe, self.root / 'unwritten', 5)
        self.assertEqual(compare(contract, observation)['outcome'], 'unverified')

        adapter['diagnostic_file'] = '../diag.json'
        config.write_bytes(json.dumps(adapter).encode())
        with self.assertRaises(ValueError):
            read_adapter(config, engine)


    def test_restored_recipe_binds_old_bytes_and_changes_its_condition_key(self):
        old_file = self.root / 'evidence/MAIN.ERB'
        old_file.write_bytes(b'original')
        header = self.root / 'evidence/MAIN.ERH'
        header.write_bytes(b'header')
        relative = self.root / 'harness/fixtures/main/recovered.jsonl'
        relative.parent.mkdir(parents=True)
        row = {'id': 'test-case', 'replaces_condition': 'recorded', 'empty_dirs': ['CSV'],
               'files': {'ERB/MAIN.ERB': {'path': 'evidence/MAIN.ERB', 'sha256': sha256(b'original').hexdigest()},
                         'ERB/MAIN.ERH': {'path': 'evidence/MAIN.ERH', 'sha256': sha256(b'header').hexdigest()}}}
        relative.write_bytes(json.dumps(row).encode() + b'\n')
        cases = {'test-case': ('recorded',)}
        recorded = {'files': {'ERB/MAIN.ERB': b'original'}, 'arguments': ['.'],
                    'stdin_hex': '', 'empty_dirs': []}
        recipes = {'recorded': recorded}
        merge_recovered_main(self.root, cases, recipes)
        restored, = cases['test-case']
        self.assertNotEqual(restored, 'recorded')
        self.assertEqual(recipes[restored]['files']['ERB/MAIN.ERH'], b'header')
        self.assertEqual(recipes['recorded'], recorded)
        header.write_bytes(b'wrong')
        cases['test-case'] = ('recorded',)
        with self.assertRaisesRegex(ValueError, 'Recovered input digest mismatch'):
            merge_recovered_main(self.root, cases, recipes)
        header.write_bytes(b'header')
        old_file.write_bytes(b'updated')
        row['files']['ERB/MAIN.ERB']['sha256'] = sha256(b'updated').hexdigest()
        relative.write_bytes(json.dumps(row).encode() + b'\n')
        with self.assertRaisesRegex(ValueError, 'Recovered main condition changes prior input'):
            merge_recovered_main(self.root, cases, recipes)


if __name__ == '__main__':
    unittest.main()
