"""Related-case links allow an explicit empty set without weakening negatives."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'verify_case_evidence_map', ROOT / 'results/verify_case_evidence_map.py')
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)


class RelatedCaseIdTest(unittest.TestCase):
    def test_p37_empty_related_ids_preserve_scoped_clock_evidence(self):
        case_id = 'P37_LIVE_CLOCK_FORMAT_20261112'
        case_ids = {row['case_id'] for row in json.loads(
            (ROOT / 'results/survey.json').read_text(encoding='utf-8'))['main_scenarios']}
        related = json.loads((ROOT / 'results/related-case-observations.json').read_text(encoding='utf-8'))
        record = related[case_id]
        scope_records = record['scope_records']
        has_case_scope = any(
            item['path'] != record['source'] and VERIFY.scope_record_identifies_case(item, case_id)
            for item in scope_records)
        VERIFY.validate_related_case_ids(case_id, record['cases'], case_ids,
                                         has_case_scope_evidence=has_case_scope)
        self.assertEqual(record['cases'], [])
        self.assertTrue(has_case_scope)
        self.assertIn('fixture_config_supplied=false', record['en'])
        self.assertIn('fixture_config_supplied=false', record['ja'])
        self.assertIn('does not establish every setting actually loaded', record['en'])

        pilot_path = ROOT / record['source']
        self.assertEqual(hashlib.sha256(pilot_path.read_bytes()).hexdigest(), record['source_sha256'])
        pilot = json.loads(pilot_path.read_text(encoding='utf-8'))['cases'][case_id]
        self.assertIn('separate unsynchronized runs', pilot['historical_scope'])
        self.assertIn('live timestamp values differ', pilot['historical_scope'])
        self.assertIn('expected', pilot['historical_scope'])

        scope_records = {item['path']: item for item in record['scope_records']}
        for path, item in scope_records.items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), item['sha256'])
        launch = json.loads((ROOT / 'evidence/p37-clock-replay-evidence-197/historical-launch-readback.json')
                            .read_text(encoding='utf-8'))
        current = json.loads((ROOT / 'evidence/p37-current-clock/index.json').read_text(encoding='utf-8'))
        current_case = current['cases'][case_id]['historical']
        self.assertFalse(launch['native']['fixture_config_supplied'])
        self.assertFalse(launch['pyemuera']['fixture_config_supplied'])
        self.assertFalse(current_case['historical_process_receipt_available'])
        self.assertFalse(current_case['historical_cli_configuration_confirmed'])
        self.assertIn('which configuration', current_case['scope'])
        self.assertIn('every host setting', launch['limits']['en'])

        survey_case = next(row for row in json.loads((ROOT / 'results/survey.json').read_text(encoding='utf-8'))
                           ['main_scenarios'] if row['case_id'] == case_id)
        self.assertEqual(survey_case['scenario_verdict'], 'matched_scoped')
        self.assertEqual(record['source'], 'evidence/pilot-archived-outputs-and-whitespace/index.json')

    def test_related_ids_reject_self_duplicate_unknown_and_non_list(self):
        known = {'P37_LIVE_CLOCK_FORMAT_20261112', 'P36EMPTY02'}
        validate = VERIFY.validate_related_case_ids
        case_id = 'P37_LIVE_CLOCK_FORMAT_20261112'
        validate(case_id, [], known, has_case_scope_evidence=True)
        validate(case_id, ['P36EMPTY02'], known)
        with self.assertRaises(ValueError):
            validate(case_id, [], known)
        for invalid in (
                [case_id],
                ['P36EMPTY02', 'P36EMPTY02'],
                ['NOT_A_SURVEY_CASE'],
                None,
                'P36EMPTY02'):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate(case_id, invalid, known, has_case_scope_evidence=True)

    def test_generic_source_index_alone_is_not_case_scope_evidence(self):
        case_id = 'P37_LIVE_CLOCK_FORMAT_20261112'
        related = json.loads((ROOT / 'results/related-case-observations.json').read_text(encoding='utf-8'))
        record = related[case_id]
        generic_source = {'path': record['source'], 'sha256': record['source_sha256']}
        self.assertFalse(VERIFY.scope_record_identifies_case(generic_source, case_id))
        self.assertFalse(VERIFY.case_ledger_scope_evidence({
            'case_id': case_id,
            'evidence': {'supplemental_links': [generic_source]},
        }, case_id))
        with self.assertRaises(ValueError):
            VERIFY.validate_related_case_ids(
                case_id, [], {case_id}, has_case_scope_evidence=False)

    def test_ledger_scope_pointer_is_case_specific_and_pinned(self):
        case_id = 'CONFIG_METHOD_STOP_GETCONFIGS_CMD_DISALLOWED_20261116'
        ledger = next(json.loads(line) for line in (ROOT / 'cases/cases.jsonl')
                      .read_text(encoding='utf-8').splitlines()
                      if json.loads(line)['case_id'] == case_id)
        self.assertTrue(VERIFY.case_ledger_scope_evidence(ledger, case_id))


if __name__ == '__main__':
    unittest.main()
