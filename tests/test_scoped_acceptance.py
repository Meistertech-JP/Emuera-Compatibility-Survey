"""Ensure focused reruns cannot create full-suite results for another zipapp."""
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
import case_database
from survey_suites import FINAL_REPLAY, SCOPED_ACCEPTANCE, load_scoped_acceptance


def encoded(obj):
    return json.dumps(obj).encode('utf8')


class ScopedAcceptanceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.history = {'engine_sha256':'1'*64, 'source_zip_sha256':'2'*64,
                        'playlists':{suite:{} for suite in ('main','syntax','supplemental','regression')}}
        self.build = {'engine_sha256':'3'*64, 'source_zip_sha256':'4'*64}
        registry = self.root / 'cases/regression-inventories'
        registry.mkdir(parents=True)
        inventory = encoded({**self.build,'test_ids':['test.hover','test.resources']})
        (registry/'candidate.json').write_bytes(inventory)
        (registry/'index.json').write_bytes(encoded({'engines':{self.build['engine_sha256']:{
            'inventory':'candidate.json','inventory_sha256':sha256(inventory).hexdigest()}}}))
        previous = self.root / FINAL_REPLAY
        previous.mkdir(parents=True)
        previous_bytes = encoded(self.history)
        (previous/'summary.json').write_bytes(previous_bytes)
        self.scoped = self.root / SCOPED_ACCEPTANCE
        self.scoped.mkdir(parents=True)
        raw = b'fixture observation'
        (self.scoped/'raw.txt').write_bytes(raw)
        self.row = {**self.build, 'id':'resources', 'formal_ids':['test.resources'], 'outcome':'PASS',
                    'scope_ja':'資源選択','scope_en':'Resource selection',
                    'evidence':[{'path':SCOPED_ACCEPTANCE+'/raw.txt','sha256':sha256(raw).hexdigest()}]}
        self.report = {**self.build, 'historical_summary_sha256':sha256(previous_bytes).hexdigest(),
                       'inheritance':{s:{'ja':'保存済み観測','en':'Saved observation'} for s in self.history['playlists']},
                       'affected_formal_ids':['test.resources','test.hover']}

    def load(self):
        rows = encoded(self.row)+b'\n'
        (self.scoped/'results.jsonl').write_bytes(rows)
        self.report['results_sha256'] = sha256(rows).hexdigest()
        (self.scoped/'summary.json').write_bytes(encoded(self.report))
        return load_scoped_acceptance(self.root,self.history)

    def test_results_and_retained_scope_stay_on_their_respective_builds(self):
        self.assertIsNone(load_scoped_acceptance(self.root,self.history))
        data = self.load()
        self.assertEqual(data['unmeasured_affected_formal_ids'],['test.hover'])
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript(case_database.SCHEMA)
        case_database._insert_scoped_acceptance(db,data)
        self.assertEqual(db.execute('SELECT engine_sha256,id FROM scoped_acceptance_results').fetchall(),
                         [(self.build['engine_sha256'],'resources')])
        self.assertEqual(db.execute('SELECT DISTINCT historical_engine_sha256 FROM playlist_inheritance').fetchall(),
                         [(self.history['engine_sha256'],)])
        self.assertEqual(db.execute('SELECT COUNT(*) FROM playlist_inheritance').fetchone(),(4,))
        self.assertEqual(db.execute('SELECT COUNT(*) FROM playlist_replay_results').fetchone(),(0,))

    def test_full_formal_ledger_uses_the_intermediate_engine(self):
        core = '5'*64
        data = b'\n'.join(encoded({'id':tid,'outcome':'PASS','engine_sha256':core})
                          for tid in ('test.resources','test.hover')) + b'\n'
        (self.scoped/'core.jsonl').write_bytes(data)
        self.report['formal_comparison'] = {'engine_sha256':core,'measured_source_zip_sha256':None,
            'test_inputs_sha256':'6'*64,'ledger':SCOPED_ACCEPTANCE+'/core.jsonl','ledger_sha256':sha256(data).hexdigest(),
            'outcome_counts':{'PASS':2}}
        observed = self.load()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.executescript(case_database.SCHEMA)
        case_database._insert_scoped_acceptance(db,observed)
        self.assertEqual(db.execute('SELECT engine_sha256,count(*) FROM playlist_replay_results GROUP BY engine_sha256').fetchall(),[(core,2)])
        self.assertEqual(db.execute("SELECT historical_engine_sha256,historical_source_zip_sha256 FROM playlist_inheritance WHERE suite='regression'").fetchone(),(core,None))

    def test_rejects_historical_row_or_different_evidence(self):
        self.row['engine_sha256'] = self.history['engine_sha256']
        with self.assertRaisesRegex(ValueError,'another build'):
            self.load()
        self.row.update(self.build)
        (self.scoped/'raw.txt').write_bytes(b'wrong source')
        with self.assertRaisesRegex(ValueError,'evidence digest'):
            self.load()
