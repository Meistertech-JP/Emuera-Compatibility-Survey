"""Keep the recorded evidence of a separate condition out of main replay verdicts."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'harness/playlists'))
from native_expectations import (NATIVE_ERH_ABORT, NATIVE_INDEX_READ_FAULT, NATIVE_MACRO_READ_FAULT,
                                 PYEMUERA_OUTPUTLOG_WARNING, pyemuera_diagnostics)
from native_replay import adapter_diagnostics, merge_recovered_main
from replay_survey import main
from survey_browser.playlist_browser import comparison_view
from survey_suites import (NATIVE_PLAYLIST_DIRECTORY, REVIEW05_CURRENT_REPLAY, REVIEW05_REPLAY,
                           _attach_m3_review, _attach_native_gui_followup, _attach_review05_evidence, _verify_shared_streams,
                           load_final_replay, load_native_playlist_replay, load_preferred_review05,
                           registered_review05_directories)

FOLLOWUP_REVIEW = REVIEW05_REPLAY + '-test-release'
M3_REVIEW_DIRECTORY = 'evidence/version-comparison-3.2.0/review-05-03f8e194'


class SharedStreamEvidenceTest(unittest.TestCase):
    def test_shared_capture_rejects_an_equal_length_replacement_or_false_size(self):
        original = b'VALUE=3\n'
        pin = sha256(original).hexdigest()
        member = 'objects/' + pin
        stream = {'sha256': pin, 'size': len(original)}
        run = {'termination': 'exit', 'streams': {'stdout': stream, 'stderr': stream}}
        for stored in (original, b'VALUE=4\n'):
            contents = BytesIO()
            with ZipFile(contents, 'w') as archive:
                archive.writestr(member, stored)
            with ZipFile(contents) as archive:
                if stored != original:
                    with self.assertRaisesRegex(ValueError, 'content'):
                        _verify_shared_streams(archive, {member: pin}, set(), run)
                    continue
                verified = set()
                _verify_shared_streams(archive, {member: pin}, verified, run)
                self.assertEqual(verified, {member})
                with self.assertRaisesRegex(ValueError, 'size'):
                    _verify_shared_streams(archive, {member: pin}, verified,
                                           {'streams': {'stdout': dict(stream, size=0)}})


class NativeRuntimeDiagnosticTest(unittest.TestCase):
    def test_outputlog_warning_before_an_unexpected_stop(self):
        diagnostic = ('SEARCHBOUND01.ERBの9行目で予期しないエラーが発生しました:Emuera1824+v24\n'
                      f'{NATIVE_MACRO_READ_FAULT}\n  at @SYSTEM_TITLE ERB/SEARCHBOUND01.ERB:9\n')
        expected = {'unexpected_stop': ['searchbound01.erb', 9]}
        self.assertEqual(pyemuera_diagnostics(diagnostic, 1), expected)
        self.assertEqual(pyemuera_diagnostics(PYEMUERA_OUTPUTLOG_WARNING + '\r\n' + diagnostic, 1), expected)
        self.assertNotIn('unexpected_stop', pyemuera_diagnostics('unrecognized text\n' + diagnostic, 1))
        self.assertNotIn('unexpected_stop', pyemuera_diagnostics(diagnostic.replace(NATIVE_MACRO_READ_FAULT, 'other'), 1))

    def test_native_index_stop_keeps_the_unexpected_runtime_category(self):
        location = 'MAIN.ERBの15行目で予期しないエラーが発生しました:Emuera1824+v24'
        stderr = f'{PYEMUERA_OUTPUTLOG_WARNING}\n{location}\n{NATIVE_INDEX_READ_FAULT}\n'
        expected = {'unexpected_index_stop': ['main.erb', 15]}
        self.assertEqual(pyemuera_diagnostics(stderr, 1), expected)
        ordinary = f'ERB/MAIN.ERB:15: E_INDEX: {NATIVE_INDEX_READ_FAULT}\n'
        self.assertNotIn('unexpected_index_stop', pyemuera_diagnostics(ordinary, 1))
        self.assertNotIn('unexpected_stop', pyemuera_diagnostics(stderr, 1))
        document = {'stop': {'kind': 'unexpected_runtime', 'file': 'MAIN.ERB', 'line': 15,
                             'message': NATIVE_INDEX_READ_FAULT}}
        self.assertEqual(adapter_diagnostics(json.dumps(document).encode()), expected)

    def test_erh_warning_requires_its_loader_abort(self):
        reason = 'SAVEDATAキーワードが二重に指定されています'
        warning = f'警告Lv2:PROBE.ERH:1行目:{reason}\n'
        expected = {'erh_load_stop': ['probe.erh', 1, reason]}
        self.assertEqual(pyemuera_diagnostics(warning + NATIVE_ERH_ABORT + '\n', 1), expected)
        self.assertNotIn('erh_load_stop', pyemuera_diagnostics(warning, 1))
        self.assertEqual(pyemuera_diagnostics(f'ERB/PROBE.ERH:1: E_DECLARATION: {reason}\n', 1)
                         ['erh_load_stop'], [])
        doc = {'stop': {'file': 'PROBE.ERH', 'line': 1, 'kind': 'header_load', 'message': reason}}
        self.assertEqual(adapter_diagnostics(json.dumps(doc).encode()), expected)

    def test_exact_duplicate_erb_aliases_can_restore_one_original(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'evidence/native.ERB'
            source.parent.mkdir()
            original = b'@SYSTEM_TITLE\nQUIT\n'
            source.write_bytes(original)
            restored_name = 'ERB/ORIGINAL.ERB'
            condition = {'id': 'original', 'replaces_condition': 'prior', 'empty_dirs': ['CSV'],
                         'files': {restored_name: {'path': 'evidence/native.ERB',
                                                  'sha256': sha256(original).hexdigest()}},
                         'relocations': {'ERB/A.ERB': restored_name, 'ERB/B.ERB': restored_name}}
            ledger = root / 'harness/fixtures/main/recovered.jsonl'
            ledger.parent.mkdir(parents=True)
            ledger.write_text(json.dumps(condition) + '\n', encoding='utf-8')
            recipe = {'files': {'ERB/A.ERB': original, 'ERB/B.ERB': original},
                      'arguments': ['.'], 'empty_dirs': [], 'stdin_hex': '', 'main_fixture': True}
            cases, recipes = {'original': ('prior',)}, {'prior': recipe}
            merge_recovered_main(root, cases, recipes)
            self.assertEqual(recipes[cases['original'][0]]['files'], {restored_name: original})
            recipe['files']['ERB/B.ERB'] += b'\n'
            with self.assertRaisesRegex(ValueError, 'locations collide'):
                merge_recovered_main(root, {'original': ('prior',)}, {'prior': recipe})


class SupplementaryEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = load_final_replay(ROOT, REVIEW05_CURRENT_REPLAY)
        cls.rows = cls.replay['playlists']['main']
        cls.recorded = [json.loads(line) for line in
                        (ROOT / REVIEW05_CURRENT_REPLAY / 'main.jsonl').read_bytes().splitlines()]

    def test_all_and_only_the_both_host_unverified_cases(self):
        def selected(row):
            return ('additional_observation' in row and all(
                row['native_compatibility'][host]['outcome'] == 'unverified' for host in ('windows', 'linux')))

        expected = {row['id']: line for line, row in enumerate(self.recorded, 1) if selected(row)}
        self.assertEqual(len(expected), 147)
        self.assertEqual(sum('additional_observation' in row for row in self.recorded), 222)
        self.assertEqual({case: row['supplementary_evidence']['main_replay']['ledger']['line']
                          for case, row in self.rows.items() if 'supplementary_evidence' in row}, expected)
        for row in self.recorded:
            self.assertEqual(self.rows[row['id']]['native_compatibility'], row['native_compatibility'])
        view = comparison_view(self.replay)['playlists']['main']
        self.assertEqual({case for case, row in view.items() if 'supplementary_evidence' in row}, set(expected))

    def test_boundary_links_keep_original_and_followup_conditions_distinct(self):
        for case, successor, scope in (
                ('CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116', 'CONVERT_FINAL_CONVERT_EXPR_RADIX_1_20261116', 'line 25'),
                ('CONVERT_EXPLORATORY_ROUTING_LITERAL_FAILURE_20261116', 'CONVERT_FINAL_CONVERT_EXPR_MINVALUE_20261116', 'line 71'),
                ('UNICODE_UNIT_REGEX_OBSERVER_INVALID_STRLENU_20261116', 'UNICODE_UNIT_REGEX_OBSERVER_20261116', 'line 12')):
            with self.subTest(case=case):
                row = self.rows[case]
                evidence = row['supplementary_evidence']
                self.assertEqual(evidence['main_replay']['outcomes'], {'windows': 'unverified', 'linux': 'unverified'})
                self.assertIn(scope, row['additional_observation']['scope_en'])
                links = {link['case_id']: link for link in evidence['case_links']}
                self.assertIn(successor, links)
                original = links[case + '_REVIEW05_ARCHIVED_BOUNDARY']
                self.assertEqual(original['relation'], 'registered_condition')
                run = next(run for run in original['runs'] if run['id'].endswith('-native'))
                self.assertIn('Archived', run['execution']['outcome'])
                self.assertNotEqual(run['engine_sha256'], evidence['main_replay']['engine_sha256'])

    def test_links_distinguish_retained_bytes_from_recorded_locations(self):
        key = self.rows['CLASSIC243_GETKEY_65']['supplementary_evidence']['readback_files']
        self.assertTrue(any(ref['availability'] == 'retained' for ref in key))
        self.assertTrue(any(ref['availability'] == 'recorded_path_only' for ref in key))
        graphics = self.rows['GRAPHICS234_addframe-expression-missing']['supplementary_evidence']['readback_files']
        self.assertTrue(any(ref['path'].startswith('evidence/') and '/assets/' in ref['path']
                            and ref['availability'] == 'retained' for ref in graphics))

    def test_standard_cli_queries_saved_evidence_without_launching_an_engine(self):
        case = 'CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116'
        graphics = 'GRAPHICS233_gfillrectangle-expr-positive'
        stream = StringIO()
        with (patch('survey_suites.load_preferred_review05', return_value=self.replay),
              patch('replay_survey.subprocess.call', side_effect=AssertionError('unexpected engine launch')),
              redirect_stdout(stream)):
            self.assertEqual(main(['main', '--mode', 'evidence', '--case', case, '--case', graphics]), 0)
        result = json.loads(stream.getvalue())
        self.assertEqual(result['engines_executed'], 0)
        self.assertEqual(result['case_count'], 147)
        self.assertEqual(set(result['cases']), {case, graphics})
        self.assertEqual(result['cases'][case]['supplementary_evidence'], self.rows[case]['supplementary_evidence'])
        saved = result['cases'][graphics]
        self.assertEqual({entry['outcome'] for entry in saved['native_playlist_replay']['platforms'].values()},
                         {'unverified'})
        followup = saved['native_playlist_replay']['gui_followup']
        self.assertEqual(followup['outcome'], 'matched_scoped')
        self.assertEqual(set(followup['engine_sha256_by_host']), {'windows', 'linux'})
        self.assertEqual(followup['registered_case_id'], 'REVIEW05_GRAPHICS_TK_' + graphics)
        group = next(group for group in saved['registered_followups']
                     if group['case']['id'] == 'REVIEW05_GRAPHICS_TK_' + graphics)
        self.assertIn(graphics, group['related_case_ids'])
        self.assertEqual(len(group['comparisons']), 2)
        self.assertEqual({entry['verdict'] for entry in group['comparisons']}, {'matched'})
        self.assertTrue(all(entry['value'] for entry in group['observations']))

    def test_regression_evidence_queries_the_latest_formal_receipt(self):
        case = 'test_new_release_case'
        formal = {
            'engine_sha256': 'a' * 64,
            'source_zip_sha256': 'b' * 64,
            'archive': 'evidence/official-cases.zip',
            'rows': {case: {'id': case, 'platforms': {'windows': {'outcome': 'PASS'}}}},
        }
        stream = StringIO()
        with (patch('survey_suites.load_latest_review05_formal', return_value=formal),
              patch('survey_suites.load_preferred_review05', side_effect=AssertionError('historical replay queried')),
              patch('replay_survey.subprocess.call', side_effect=AssertionError('unexpected engine launch')),
              redirect_stdout(stream)):
            self.assertEqual(main(['regression', '--mode', 'evidence', '--case', case]), 0)
        result = json.loads(stream.getvalue())
        self.assertEqual(result['ledger'], formal['archive'])
        self.assertEqual(result['engine_sha256'], formal['engine_sha256'])
        self.assertEqual(result['cases'], formal['rows'])

    def test_spriteabsent_keeps_original_normal_and_both_debug_conditions(self):
        case = 'SPRITEABSENT_SPRITEHEIGHTEXPR'
        rows = load_native_playlist_replay(ROOT, 'main')[case]['platforms']
        self.assertEqual(rows['windows'], rows['linux'])
        self.assertEqual(rows['windows']['outcome'], 'matched_scoped')
        conditions = rows['windows']['conditions']
        self.assertEqual(len({row['condition_key'] for row in conditions}), 3)
        self.assertEqual([row['observations'][0]['outcome'] for row in conditions], ['matched'] * 3)
        self.assertEqual(sum('native-spriteabsent-debug9.zip' in row['evidence'][0]
                             for row in conditions), 2)

    def test_final_projection_keeps_historical_provenance_and_new_outcomes(self):
        case = 'CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116'
        outcomes = {'windows': {'outcome': 'matched_scoped'}, 'linux': {'outcome': 'unverified'}}
        row = {'id': case, 'native_compatibility': outcomes}
        report = {'engine_sha256': 'f' * 64, 'source_zip_sha256': 'e' * 64,
                  'playlists': {'main': {'ledger_sha256': 'd' * 64}}}
        _attach_review05_evidence(ROOT, report, [row], FOLLOWUP_REVIEW, self.replay)
        saved = row['supplementary_evidence']
        self.assertEqual(saved['main_replay']['ledger']['path'], FOLLOWUP_REVIEW + '/main.jsonl')
        self.assertEqual(saved['observation_ledger']['path'], REVIEW05_CURRENT_REPLAY + '/main.jsonl')
        self.assertEqual(saved['observation'], self.rows[case]['additional_observation'])
        self.assertEqual(saved['main_replay']['outcomes'], {'windows': 'matched_scoped', 'linux': 'unverified'})
        self.assertIs(row['native_compatibility'], outcomes)

    def test_native_gui_groups_preserve_terminal_verdicts_and_reject_duplicate_cases(self):
        report = json.loads((ROOT / NATIVE_PLAYLIST_DIRECTORY / 'main.json').read_bytes())
        groups = report['gui_followups']
        merged = load_native_playlist_replay(ROOT, 'main')
        gui_cases = {case for group in groups for case in group['case_ids']}
        self.assertGreaterEqual(len(groups), 2)
        self.assertEqual(len(gui_cases), sum(len(group['case_ids']) for group in groups))
        self.assertEqual({case for case, row in merged.items() if 'gui_followup' in row}, gui_cases)
        case = 'UIQUERY236_cbgclear-method-direct'
        saved = merged[case]
        self.assertEqual({view['outcome'] for view in saved['platforms'].values()}, {'unverified'})
        self.assertEqual(saved['gui_followup']['registered_case_id'], 'REVIEW05_TK_' + case)
        self.assertNotIn('gui_followup', merged['DISPLAYLINES202_C202_13'])
        with self.assertRaisesRegex(ValueError, 'Duplicate saved GUI comparison'):
            _attach_native_gui_followup(ROOT, groups[-1], report['native_sha256'], set(), merged)

    def test_m3_review_projects_fixed_membership_and_rejects_changed_evidence(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'review' / 'case-review.jsonl'
            path.parent.mkdir()
            record = {'case_id': 'one', 'm3判定': '限定・未確認'}
            raw = (json.dumps(record) + '\n').encode()
            path.write_bytes(raw)
            indexed = {'one': {'additional_observation': {}, 'platforms': {'windows': {'outcome': 'unverified'}}}}
            ref = {'path': path.name, 'sha256': sha256(raw).hexdigest(), 'outcomes': {'限定・未確認': 1}}
            report = {'m3_case_evidence': ref}
            _attach_m3_review(root, 'review', report, indexed)
            self.assertEqual(indexed['one']['m3_case_review']['record'], record)
            self.assertEqual(indexed['one']['platforms']['windows']['outcome'], 'unverified')
            with self.assertRaisesRegex(ValueError, 'membership mismatch'):
                _attach_m3_review(root, 'review', report, {'two': {'additional_observation': {}}})
            path.write_bytes(raw + raw)
            with self.assertRaisesRegex(ValueError, 'evidence digest'):
                _attach_m3_review(root, 'review', report, indexed)

    def test_m3_evidence_supplement_validates_digest_and_json_pointer(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            review = root / 'review'
            review.mkdir()
            record = {'case_id': 'one', 'm3判定': '限定・未確認'}
            ledger = (json.dumps(record, ensure_ascii=False) + '\n').encode()
            (review / 'm3-case-review.jsonl').write_bytes(ledger)
            target = review / 'observation.json'
            observation = {'engine_sha256': 'a' * 64, 'selected': {'line': 23}}
            target.write_text(json.dumps(observation), encoding='utf-8')
            digest = sha256(target.read_bytes()).hexdigest()
            reference = {'path': 'review/observation.json', 'sha256': digest}
            supplement = {
                'schema': 'm3-case-evidence-supplement/1',
                'cases': [{
                    'case_id': 'one',
                    'condition_delta': 'Derived condition recorded separately.',
                    'condition_delta_ja': '派生条件として別に記録。',
                    'inputs': [],
                    'runs': [{
                        'run_id': 'saved-run',
                        'engine_sha256': 'a' * 64,
                        'engine_identity': {**reference, 'pointer': '#/engine_sha256'},
                        'evidence': [{**reference, 'pointer': '#/selected',
                                      'role': 'wording may change', 'display_value': True}],
                    }],
                }],
            }
            (review / 'm3-case-review-evidence.json').write_text(
                json.dumps(supplement), encoding='utf-8')
            report = {'m3_case_evidence': {
                'path': 'm3-case-review.jsonl',
                'sha256': sha256(ledger).hexdigest(),
                'outcomes': {'限定・未確認': 1},
            }}
            indexed = {'one': {'additional_observation': {},
                               'platforms': {'windows': {'outcome': 'unverified'}}}}
            _attach_m3_review(root, 'review', report, indexed)
            attached = indexed['one']['m3_case_review']['supplementary_evidence']
            self.assertEqual(attached['runs'][0]['engine_sha256'], 'a' * 64)
            self.assertEqual(attached['runs'][0]['observed'], [{
                'path': 'review/observation.json', 'pointer': '#/selected',
                'value': {'line': 23},
            }])
            self.assertEqual(indexed['one']['m3_case_review']['record'], record)
            self.assertEqual(indexed['one']['platforms']['windows']['outcome'], 'unverified')

            supplement['cases'][0]['runs'][0]['evidence'][0]['sha256'] = 'b' * 64
            (review / 'm3-case-review-evidence.json').write_text(
                json.dumps(supplement), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'supplementary evidence digest'):
                _attach_m3_review(root, 'review', report, indexed)

            supplement['cases'][0]['runs'][0]['evidence'][0]['sha256'] = digest
            supplement['cases'][0]['runs'][0]['evidence'][0]['pointer'] = '#/missing'
            (review / 'm3-case-review-evidence.json').write_text(
                json.dumps(supplement), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'supplementary evidence pointer'):
                _attach_m3_review(root, 'review', report, indexed)

            supplement['cases'][0]['runs'][0]['evidence'][0].pop('pointer')
            (review / 'm3-case-review-evidence.json').write_text(
                json.dumps(supplement), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'display_value requires a JSON Pointer'):
                _attach_m3_review(root, 'review', report, indexed)

    def test_fixed_222_m3_supplement_links_original_and_final_b786_runs(self):
        replay = load_final_replay(ROOT, M3_REVIEW_DIRECTORY)
        rows = replay['playlists']['main']
        expected_operators = {
            'OPISOLATED263_type-mixed-uncalled': 'type-mixed-uncalled',
            'OPISOLATED263_type-strstr-uncalled': 'type-strstr-uncalled',
            'OPISOLATED263_type-unary-uncalled': 'type-unary-uncalled',
            'OPISOLATED263_ternary-mixed-uncalled': 'ternary-mixed-uncalled',
            'OPISOLATED263_ternary-missing-uncalled': 'ternary-missing-uncalled',
        }
        final_sha = 'ddd26405d09404313fde42609b26e1d9477763cd5b41e73a6a7be99aa7cd93ea'
        for case, slug in expected_operators.items():
            with self.subTest(case=case):
                row = rows[case]
                attached = row['m3_case_review']['supplementary_evidence']
                self.assertTrue(attached['condition_delta_ja'])
                self.assertEqual(row['m3_case_review']['record']['過去判定'], 'blocked')
                self.assertEqual(row['native_compatibility']['windows']['outcome'], 'unverified')
                self.assertEqual(row['native_compatibility']['linux']['outcome'], 'unverified')
                original = row['m3_case_review']['record']['原票パス・ポインタ']
                self.assertIn('review05-uncalled-operator-observer', original)
                self.assertIn('review05-uncalled-operator-observer',
                              attached['original_attempt'][0]['path'])
                old = [run for run in attached['runs'] if run['engine_sha256'] == '8604852a235e4848b43f561925d9982a5e2c2342917f46415c01ce2a9986faa6']
                current = [run for run in attached['runs'] if run['engine_sha256'] == final_sha]
                self.assertEqual(len(old), 3)
                self.assertEqual(len(current), 4)
                ref = next(ref for run in current for ref in run['evidence']
                           if ref['path'].endswith(run['run_id'].removeprefix('b786d4dd-') + '.json'))
                self.assertEqual(ref['pointer'], f'#/cases/{slug}/selected')
                final_run = current[0]
                self.assertTrue(final_run['observed'])
                self.assertEqual(final_run['observed'][0]['pointer'], f'#/cases/{slug}/selected')
                self.assertNotIn('C:', json.dumps(final_run['observed']))
                self.assertFalse(any(entry['path'].endswith('.zip') for entry in final_run['observed']))

        for case in ('P37_LIVE_CLOCK_FORMAT_20261112',
                     'KEY_RUNTIME10_WARM_GETKEY_EXPRESSION',
                     'KEY_RUNTIME10_WARM_GETKEYTRIGGERED_EXPRESSION'):
            with self.subTest(case=case):
                row = rows[case]
                self.assertIn('supplementary_evidence', row['m3_case_review'])
                self.assertEqual(row['native_compatibility']['windows']['outcome'], 'unverified')
                self.assertEqual(row['native_compatibility']['linux']['outcome'], 'unverified')
        p37 = rows['P37_LIVE_CLOCK_FORMAT_20261112']['m3_case_review']['supplementary_evidence']
        self.assertTrue(p37['condition_delta_ja'])
        self.assertEqual(sum(run['engine_sha256'] == final_sha for run in p37['runs']), 4)
        for run in p37['runs']:
            self.assertTrue(run['observed'])
        final_clock = next(run for run in p37['runs'] if run['engine_sha256'] == final_sha)
        clock_value = next(item['value'] for item in final_clock['observed']
                           if item['pointer'] == '#/cases/P37/selected')
        self.assertTrue(clock_value['values']['RESULT:0']['value'])
        for case in ('KEY_RUNTIME10_WARM_GETKEY_EXPRESSION',
                     'KEY_RUNTIME10_WARM_GETKEYTRIGGERED_EXPRESSION'):
            attached = rows[case]['m3_case_review']['supplementary_evidence']
            self.assertTrue(attached['condition_delta_ja'])
            final_runs = [run for run in attached['runs'] if run['engine_sha256'] == final_sha]
            self.assertEqual(len(final_runs), 4)
            self.assertEqual({host for host in ('windows-held240', 'windows-held285',
                                                'linux-cpython', 'linux-pypy')
                              if any(run['run_id'].endswith('-' + host) for run in final_runs)},
                             {'windows-held240', 'windows-held285', 'linux-cpython', 'linux-pypy'})
            displayed = [observation for run in attached['runs'] for observation in run['observed']]
            self.assertTrue(displayed)
            self.assertTrue(any(item['pointer'] in ('#/values', '#/observation') for item in displayed))
            self.assertTrue(all(any(item['pointer'] == '#/observation/values'
                                    and item['value']['input_result_slots'] == [701, 861116]
                                    for item in run['observed']) for run in final_runs))
            self.assertTrue(all(any(item['path'].endswith('.log') for item in run['evidence'])
                                for run in final_runs))
            self.assertTrue(all(any(item['path'].endswith('comparison.json')
                                    and item['pointer'].endswith('/timing') for item in run['evidence'])
                                for run in final_runs))
            native = next(run for run in attached['runs'] if run['run_id'] == 'native-archived')
            native_values = next(item['value'] for item in native['observed']
                                 if item['pointer'] == '#/values')
            self.assertEqual(native_values['input_result_slots'], [701, 861116])
            self.assertTrue(any(run['engine_sha256'] ==
                                '1947869783688a7f9e90be6ec59f3461470ced6f0b9c0290aa952d44d8e258ad'
                                for run in attached['runs']))

    def test_review_selection_falls_back_then_prefers_final(self):
        with TemporaryDirectory() as temp, patch('survey_suites.load_final_replay') as loader:
            root = Path(temp)
            older = REVIEW05_REPLAY + '-z-first'
            newest = REVIEW05_REPLAY + '-a-last'
            for review, metadata in ((REVIEW05_REPLAY, {}), (REVIEW05_CURRENT_REPLAY, {}),
                                     (FOLLOWUP_REVIEW, {}), (older, {'review_generation': 2}),
                                     (newest, {'review_generation': 4})):
                summary = root / review / 'summary.json'
                summary.parent.mkdir(parents=True)
                summary.write_text(json.dumps(metadata), encoding='utf-8')
                self.assertIs(load_preferred_review05(root), loader.return_value)
                selected = REVIEW05_CURRENT_REPLAY if review == FOLLOWUP_REVIEW else review
                loader.assert_called_with(root, selected)
            self.assertEqual(registered_review05_directories(root), [REVIEW05_REPLAY, REVIEW05_CURRENT_REPLAY,
                                                                    older, newest])
            (root / FOLLOWUP_REVIEW / 'summary.json').write_text('{"review_generation": 4}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'duplicate review_generation'):
                load_preferred_review05(root)

    def test_final_review_reads_all_four_ledgers_and_uses_registered_inventory(self):
        case = 'CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116'
        pin, source = 'a' * 64, 'b' * 64
        with TemporaryDirectory() as temp:
            root = Path(temp)
            def write(path, record):
                path = root / path
                path.parent.mkdir(parents=True, exist_ok=True)
                raw = json.dumps(record).encode('utf-8') + b'\n'
                path.write_bytes(raw)
                return sha256(raw).hexdigest()

            written = write('cases/regression-inventories/final.json', {
                'engine_sha256': pin, 'source_zip_sha256': source, 'test_ids': ['formal-id'],
            })
            write('cases/regression-inventories/index.json', {
                'engines': {pin: {'inventory': 'final.json', 'inventory_sha256': written}},
            })
            ledgers = {}
            for suite, name, test_id, id_field in (
                    ('main', 'cases', case, 'case_id'), ('syntax', 'syntax', 'syntax-id', 'id'),
                    ('supplemental', 'supplemental-modes', 'mode-id', 'id'),
                    ('regression', None, 'formal-id', None)):
                hosts = ('windows', 'linux')
                row = {'id': test_id, 'platforms': {host: {'outcome': 'PASS'} for host in hosts}}
                meta = {'count': 1}
                if name:
                    write(f'cases/{name}.jsonl', {id_field: test_id})
                    expectation = write(f'{FOLLOWUP_REVIEW}/native-expectations/{suite}.jsonl', {'id': test_id})
                    row['native_compatibility'] = {host: {'id': test_id, 'outcome': 'unverified',
                                                         'conditions': [{}]} for host in hosts}
                    meta['native_compatibility'] = {'expectations_sha256': expectation,
                                                   'outcome_counts': {host: {'unverified': 1} for host in hosts}}
                meta['ledger_sha256'] = write(f'{FOLLOWUP_REVIEW}/{suite}.jsonl', row)
                ledgers[suite] = meta
            write(f'{FOLLOWUP_REVIEW}/summary.json', {
                'engine_sha256': pin, 'source_zip_sha256': source, 'playlists': ledgers,
                'review_generation': 2,
            })
            final = load_final_replay(root, FOLLOWUP_REVIEW, previous={
                'playlists': {'main': {case: self.rows[case]}},
            })
            view = comparison_view(final, include_regression=True)
            self.assertEqual(view['engine_sha256'], pin)
            self.assertEqual(set(view['playlists']), set(ledgers))
            self.assertIn('formal-id', view['playlists']['regression'])
            self.assertIn(FOLLOWUP_REVIEW, view['playlists']['main'][case]['supplementary_evidence']
                          ['main_replay']['ledger']['path'])


if __name__ == '__main__':
    unittest.main()
