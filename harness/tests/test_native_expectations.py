"""Keep Native compatibility and implementation-version comparisons independent."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'playlists'))
from native_replay import execute, merge_recovered_main, read_adapter
from native_expectations import NATIVE_SHA256, change_from_native, compare, load, pyemuera_diagnostics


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

    def test_rendered_difference_has_no_semantic_verdict(self):
        self.row['checks'][0]['kind'] = 'rendered_line'
        result = compare(self.contract(), {'stdout': 'RESULT=\n7 \n'})
        self.assertEqual(result['checks'][0]['outcome'], 'text_difference_unclassified')
        self.assertEqual(result['outcome'], 'unverified')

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
        adapter = {'argv': [sys.executable, '{engine}'], 'stdout_encoding': 'utf-8',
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
