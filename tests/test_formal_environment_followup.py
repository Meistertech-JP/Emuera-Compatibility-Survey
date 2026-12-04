"""The canonical Windows reruns remain separate from initial formal results."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from survey_suites import GUI_PERFORMANCE_REPLAY, load_final_replay, repository_file


class FormalEnvironmentFollowupTests(unittest.TestCase):
    def test_comspec_reruns_match_initial_errors_and_keep_evidence_links(self):
        replay = load_final_replay(ROOT, GUI_PERFORMANCE_REPLAY)
        self.assertEqual(replay['formal_outcome_counts'],
                         {'PASS': 4091, 'FAIL': 0, 'ERROR': 2, 'SKIP': 8})
        rows = replay['environment_followups']
        self.assertEqual(len(rows), 2)
        self.assertEqual({row['initial_outcome'] for row in rows.values()}, {'ERROR'})
        self.assertEqual({row['followup_outcome'] for row in rows.values()}, {'PASS'})
        self.assertEqual({row['engine_sha256'] for row in rows.values()},
                         {'e5f26ade2d887c3be41756b21bce77b0cabce25e69ead959a659c13badb1700c'})
        self.assertEqual({row['initial_source_zip_sha256'] for row in rows.values()},
                         {'60ea0e4e0fba4fc416f2739a6ab3f9d163ad45483ea5e64a5648e8a6a4616ff6'})
        for test_id, row in rows.items():
            self.assertEqual(test_id, row['test_id'])
            self.assertIn('ComSpec', row['followup_condition'])
            self.assertEqual(row['followup_date'], '2026-12-03T16:49:08Z')
            self.assertEqual(row['initial_ledger_line'], list(replay['playlists']['regression']).index(test_id) + 1)
            self.assertTrue(row['timestamp_basis'])
            for evidence in row['evidence']:
                repository_file(ROOT, evidence['path'])


if __name__ == '__main__':
    unittest.main()
