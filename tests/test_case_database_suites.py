"""SQLite suite identities, observations and invalid source links."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from zipfile import ZipFile

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
import case_database as db
from survey_suites import _native_playlist_records, load_suites


class SuiteDatabaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/'cases').mkdir()
        data = b'fixture'
        (self.root/'test.erb').write_bytes(data)
        self.sha = hashlib.sha256(data).hexdigest()
        with ZipFile(self.root/'raw.zip','w') as archive:
            archive.writestr('stream', data)
        self.rows = {s:[dict(id=key, title_ja='試験', title_en='Test',
                             fixture={}, observations={}, evidence=['test.erb'])]
                     for s,key in zip(db.SUITES,('grammar-id','shared-id','mode-id'))}
        syntax = self.rows['syntax'][0]
        syntax['fixture'] = {'files':{'ERB/test.erb':{'path':'test.erb','sha256':self.sha}}}
        syntax['observations'] = dict(case_id='grammar-id', records='actual.jsonl', archive='raw.zip',
                                      recorded_versions=['old','new'], expected_version='new', exit_code=1)
        self.actual = dict(case_id='grammar-id', observations={
            v:dict(exit_code=code, streams={'stdout':{'member':'stream','sha256':self.sha}})
            for v,code in [('old',0),('new',1)]})
        self.rows['supplemental-items'][0]['fixture'] = {'mode_ids':['mode-id']}
        self.rows['supplemental-modes'][0]['item_ids'] = ['shared-id']
        self.catalog = dict(grammar=[{'case_id':'grammar-id'}], supplemental=[{'id':'shared-id'}],
                            supplementalModes=[{'case_id':'mode-id','work_item_ids':['shared-id']}])
        self.write_sources()
        self.path = self.root/'cases.db'
        self.conn = sqlite3.connect(self.path)
        self.addCleanup(self.conn.close)
        self.conn.execute('PRAGMA foreign_keys=ON')
        self.conn.executescript(db.SCHEMA)
        self.conn.executemany('INSERT INTO cases(case_id,category,payload) VALUES(?,?,?)', [
            ('grammar-id','grammar','{}'),('mode-id','supplemental_mode','{}'),('shared-id','main','{}')])
        self.conn.commit()

    def write_sources(self):
        for suite, rows in self.rows.items():
            (self.root/'cases'/f'{suite}.jsonl').write_text(
                ''.join(json.dumps(row)+'\n' for row in rows), encoding='utf8')
        (self.root/'actual.jsonl').write_text(json.dumps(self.actual)+'\n',encoding='utf8')

    def ingest(self):
        with self.conn:
            db._ingest_suites(self.conn, self.root, self.catalog)

    def test_existing_detail_and_explicit_collision(self):
        self.ingest()
        self.assertEqual(db.query_case(self.path,'shared-id')['category'],'main')
        self.assertEqual(db.query_case(self.path,'shared-id','supplemental-items')['fixture']['mode_ids'],['mode-id'])
        self.assertIsNone(db.query_case(self.path,'shared-id','syntax'))
        self.assertEqual(db.query_case(self.path,'mode-id')['suite_record']['item_ids'],['shared-id'])
        detail = db.query_case(self.path,'grammar-id')['suite_record']
        self.assertEqual({k:v['exit_code'] for k,v in detail['version_observations'].items()},{'old':0,'new':1})
        self.assertEqual(db.database_stats(self.path)['counts']['cases'],3)

    def test_distinguish_final_replay_from_historical_version(self):
        self.ingest()
        pin = hashlib.sha256(b"another build reporting 3.2.0").hexdigest()
        record = {"id": "grammar-id", "exit_code": 1}
        self.conn.execute("INSERT INTO playlist_replay_results VALUES(?,?,?,?)",
                          (pin, "syntax", record["id"], json.dumps(record)))
        self.conn.commit()
        detail = db.query_case(self.path, "grammar-id", "syntax")
        self.assertEqual(detail["playlist_replay_results"], {pin: record})
        self.assertEqual(set(detail["version_observations"]), {"old", "new"})

    def test_duplicate_and_foreign_key_constraints(self):
        self.ingest()
        for sql in ["INSERT INTO suite_mode_items(mode_id,item_id) VALUES('mode-id','shared-id')",
                    "INSERT INTO suite_mode_items(mode_id,item_id) VALUES('grammar-id','shared-id')",
                    "INSERT INTO suite_evidence VALUES('syntax','unknown',1,'test.erb')",
                    "INSERT INTO suite_evidence VALUES('syntax','grammar-id',1,'test.erb')"]:
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.conn.execute(sql)

    def test_evidence_paths_and_required_fields(self):
        row = self.rows['syntax'][0]
        for key, value in [('evidence',['../test.erb']),('evidence',['/test.erb']),
                           ('evidence',['missing']),('evidence',['test.erb','test.erb']),
                           ('title_en',' '),('observations',[]),('fixture',None),('id',3)]:
            with self.subTest(key=key,value=value):
                previous = row[key]
                row[key] = value
                self.write_sources()
                with self.assertRaisesRegex(ValueError,'syntax.jsonl:1:'):
                    load_suites(self.root)
                row[key] = previous
        self.rows['syntax'].append(dict(row))
        self.write_sources()
        with self.assertRaisesRegex(ValueError,'duplicate id'):
            load_suites(self.root)

    def test_missing_item_and_ledger_mismatch(self):
        self.rows['supplemental-modes'][0]['item_ids'] = ['absent']
        self.write_sources()
        with self.assertRaisesRegex(ValueError,'missing supplemental item'):
            self.ingest()
        self.rows['supplemental-modes'][0]['item_ids'] = ['shared-id']
        self.catalog['grammar'] = []
        self.write_sources()
        with self.assertRaisesRegex(ValueError,'ID mismatch'):
            self.ingest()

    def test_fixture_and_observation_integrity(self):
        (self.root/'test.erb').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'fixture SHA-256 mismatch'):
            self.ingest()
        (self.root/'test.erb').write_bytes(b'fixture')
        self.actual['observations']['old']['streams']['stdout']['member'] = 'missing'
        self.write_sources()
        with self.assertRaisesRegex(ValueError,'missing member'):
            self.ingest()
        self.actual['observations']['old']['streams']['stdout']['member'] = 'stream'
        self.actual['observations']['old']['streams']['stdout']['sha256'] = '0'*64
        self.write_sources()
        with self.assertRaisesRegex(ValueError,'observation SHA-256 mismatch'):
            self.ingest()
        self.actual['case_id'] = 'wrong-id'
        self.write_sources()
        with self.assertRaisesRegex(ValueError,'misassigned observation'):
            self.ingest()

    def test_native_playlist_stream_must_match_both_archive_and_execution_receipt(self):
        root = TOOLS.parent
        path = root/'evidence/native-v24/playlist-replays-review05/main.json'
        report = json.loads(path.read_bytes())
        capture = next(row for row in report['followups']
                       if row['archive']['path'].endswith('main-ref-load-stops-7c93d0a3.zip'))
        engine = capture['engine_sha256']
        self.assertEqual([len(rows) for _, rows in _native_playlist_records(root, report, capture, engine)], [3, 3])
        metadata = capture['archive']
        with ZipFile(root/metadata['path']) as original:
            members = {name: original.read(name) for name in original.namelist()}
        name = next(name for name in members if name.endswith('/stdout.bin'))
        members[name] += b'Unexpected\n'
        metadata['members'][name] = hashlib.sha256(members[name]).hexdigest()
        bad = self.root/'modified.zip'
        with ZipFile(bad, 'x') as archive:
            for name, payload in members.items():
                archive.writestr(name, payload)
        metadata.update(path=bad.name, sha256=hashlib.sha256(bad.read_bytes()).hexdigest())
        with self.assertRaisesRegex(ValueError, 'Native replay stream receipt'):
            list(_native_playlist_records(self.root, report, capture, engine))


if __name__ == '__main__':
    unittest.main()
