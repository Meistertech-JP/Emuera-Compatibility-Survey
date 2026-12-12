#!/usr/bin/env python3
"""Offline SQLite derivation of the survey case index.

Inputs are provided by sibling modules and are never reimplemented here:

- tools/survey_browser/case_catalog.py exposes case_catalog.load(root), which
  returns exactly the data dict embedded in docs/survey-browser.html.
- tools/version_observations.py exposes iter_runs(root), which yields run dicts
  carrying at least case_id and engine (versioned observations).

Derived relations:

- targets: the 694 primary typed targets plus scenario-linked supplementary
  targets flagged is_primary=0. Supplementary edges such as
  RENAMEEDGE01 -> parser_preprocessing:"_Rename.csv duplicate key last wins"
  stay referable without inflating the primary target count.
- requirements and cases (2,898 main scenarios, 114 grammar cases, 83
  supplemental modes) with case_targets and requirement_cases junctions.
  requirement_cases keeps the raw ledger reference (for example CASE00001) and
  stores a resolved case id only when that id exists in the case universe.
- artifacts with path, sha256, role, source and assignment, joined per case
  through case_evidence.
- case_evidence_links with their nested evidence_link_files per case.
- per-case historical observations matched by explicit case id: saved.records,
  saved.runOutputs, frozenResults.records, recovery, native.rows,
  relatedCaseObservations and historicalObservationScopes, with decoded
  observation texts attached by content sha256. Catalog rows whose ids are
  not registered cases stay unmatched and counted. For many cases these
  sections hold the only observations; they are preserved as their own tables
  and never counted as runs.
- runs for the versioned observations supplied by iter_runs.

The database is derived state, not a repository artifact: the default location
is the OS temp directory, rebuilds are atomic (staging file plus os.replace),
and the file is never committed. Usage:

    python -B tools/case_database.py build
    python -B tools/case_database.py build --db C:/tmp/index.sqlite3
    python -B tools/case_database.py query PRINTW01
    python -B tools/case_database.py query PRINTW01 --json
    python -B tools/case_database.py stats
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from contextlib import ExitStack
from zipfile import BadZipFile, ZipFile

from release_history import insert_history, load_history, query_history
from survey_suites import (
    GUI_PERFORMANCE_REPLAY, REVIEW05_CURRENT_REPLAY, SUITES,
    load_final_replay, load_latest_formal, load_native_playlist_replay, load_scoped_acceptance, load_suites,
    registered_review05_directories, repository_file,
)

TOOLS_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = TOOLS_DIR.parent
DEFAULT_DB = Path(tempfile.gettempdir()) / 'emuera-survey-case-index.sqlite3'
SCHEMA_VERSION = '6'

INPUT_SLOTS = ('byte_match_only', 'shared_inputs', 'case_linked_evidence')
OUTPUT_CATEGORY = 'output'
RUN_VERSION_KEYS = ('version', 'engine_version', 'run_version', 'observed_version')
LINK_PAYLOAD_OMIT = ('preview', 'observation_files')
TARGET_EVIDENCE_SOURCE = 'target_evidence_index'

SCHEMA = '''
CREATE TABLE meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE targets (
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    is_primary INTEGER NOT NULL CHECK (is_primary IN (0, 1)),
    comparison_outcome TEXT,
    primary_genre TEXT,
    secondary_genres TEXT,
    payload TEXT,
    PRIMARY KEY (kind, name)
);

CREATE TABLE requirements (
    requirement_id TEXT PRIMARY KEY,
    target_kind TEXT NOT NULL,
    target_name TEXT NOT NULL,
    text TEXT,
    status TEXT,
    ja TEXT,
    plain_ja TEXT,
    original_sha256 TEXT,
    derived_sha256 TEXT,
    note TEXT,
    payload TEXT,
    FOREIGN KEY (target_kind, target_name) REFERENCES targets (kind, name)
);
CREATE INDEX idx_requirements_target ON requirements (target_kind, target_name);

CREATE TABLE cases (
    case_id TEXT PRIMARY KEY,
    category TEXT NOT NULL CHECK (category IN ('main', 'grammar', 'supplemental_mode', 'registered')),
    verdict TEXT,
    is_priority INTEGER NOT NULL DEFAULT 0 CHECK (is_priority IN (0, 1)),
    offline_verified INTEGER NOT NULL DEFAULT 0 CHECK (offline_verified IN (0, 1)),
    native_windows INTEGER NOT NULL DEFAULT 0 CHECK (native_windows IN (0, 1)),
    payload TEXT
);
CREATE INDEX idx_cases_category ON cases (category);
CREATE INDEX idx_cases_verdict ON cases (verdict);

CREATE TABLE case_targets (
    case_id TEXT NOT NULL,
    target_kind TEXT NOT NULL,
    target_name TEXT NOT NULL,
    PRIMARY KEY (case_id, target_kind, target_name),
    FOREIGN KEY (case_id) REFERENCES cases (case_id),
    FOREIGN KEY (target_kind, target_name) REFERENCES targets (kind, name)
);
CREATE INDEX idx_case_targets_target ON case_targets (target_kind, target_name);

CREATE TABLE requirement_cases (
    requirement_id TEXT NOT NULL,
    referenced_case TEXT NOT NULL,
    case_id TEXT,
    field TEXT NOT NULL,
    role TEXT NOT NULL,
    PRIMARY KEY (requirement_id, referenced_case, field, role),
    FOREIGN KEY (requirement_id) REFERENCES requirements (requirement_id),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);
CREATE INDEX idx_requirement_cases_case ON requirement_cases (case_id);

CREATE TABLE artifacts (
    asset_id INTEGER PRIMARY KEY,
    path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    role TEXT,
    source TEXT,
    assignment TEXT,
    archive_member TEXT,
    archive_sha256 TEXT
);
CREATE INDEX idx_artifacts_path ON artifacts (path);
CREATE INDEX idx_artifacts_sha256 ON artifacts (sha256);

CREATE TABLE case_evidence (
    case_id TEXT NOT NULL,
    engine TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL,
    position INTEGER NOT NULL,
    asset_id INTEGER NOT NULL,
    PRIMARY KEY (case_id, engine, category, position),
    FOREIGN KEY (case_id) REFERENCES cases (case_id),
    FOREIGN KEY (asset_id) REFERENCES artifacts (asset_id)
);
CREATE INDEX idx_case_evidence_asset ON case_evidence (asset_id);

CREATE TABLE case_evidence_links (
    case_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    source TEXT,
    collection TEXT,
    availability TEXT,
    role TEXT,
    path TEXT,
    sha256 TEXT,
    record_path TEXT,
    record_pointer TEXT,
    payload TEXT NOT NULL,
    PRIMARY KEY (case_id, position),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);

CREATE TABLE evidence_link_files (
    case_id TEXT NOT NULL,
    link_position INTEGER NOT NULL,
    file_position INTEGER NOT NULL,
    path TEXT NOT NULL,
    sha256 TEXT,
    label TEXT,
    role TEXT,
    size INTEGER,
    bytes INTEGER,
    PRIMARY KEY (case_id, link_position, file_position),
    FOREIGN KEY (case_id, link_position)
        REFERENCES case_evidence_links (case_id, position)
);

CREATE TABLE case_saved_records (
    case_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    source TEXT,
    payload TEXT NOT NULL,
    PRIMARY KEY (case_id, position),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);

CREATE TABLE case_saved_run_outputs (
    case_id TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY (case_id),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);

CREATE TABLE case_frozen_records (
    case_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    verdict TEXT,
    registry_sha256 TEXT,
    limits TEXT,
    payload TEXT NOT NULL,
    PRIMARY KEY (case_id, position),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);

CREATE TABLE case_recovery_records (
    case_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    record_type TEXT,
    verdict TEXT,
    payload TEXT NOT NULL,
    PRIMARY KEY (case_id, position),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);

CREATE TABLE case_native_rows (
    case_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    bundle TEXT,
    reach_state TEXT,
    comparison TEXT,
    payload TEXT NOT NULL,
    PRIMARY KEY (case_id, position),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);

CREATE TABLE case_related_observations (
    case_id TEXT NOT NULL,
    source TEXT,
    source_sha256 TEXT,
    payload TEXT NOT NULL,
    PRIMARY KEY (case_id),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);

CREATE TABLE case_observation_scopes (
    case_id TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY (case_id),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);

CREATE TABLE case_comparisons (
    case_id TEXT PRIMARY KEY REFERENCES cases(case_id),
    path TEXT NOT NULL, sha256 TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE TABLE unbound_observations (
    source_section TEXT NOT NULL,
    recorded_id TEXT NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX idx_unbound_id ON unbound_observations(recorded_id);
CREATE TABLE observation_texts (
    sha256 TEXT PRIMARY KEY,
    text TEXT NOT NULL
);

CREATE TABLE runs (
    run_id INTEGER PRIMARY KEY,
    case_id TEXT NOT NULL,
    engine TEXT NOT NULL,
    engine_sha256 TEXT,
    version TEXT,
    digest TEXT NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE (case_id, engine, digest),
    FOREIGN KEY (case_id) REFERENCES cases (case_id)
);
CREATE INDEX idx_runs_case ON runs (case_id);

CREATE TABLE registered_runs (
    id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(case_id),
    engine_sha256 TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX idx_registered_runs_case ON registered_runs(case_id, engine_sha256);
CREATE TABLE registered_case_links (
    historical_case_id TEXT NOT NULL REFERENCES cases(case_id),
    followup_case_id TEXT NOT NULL REFERENCES cases(case_id),
    PRIMARY KEY (historical_case_id, followup_case_id)
);
CREATE TABLE registered_artifacts (
    id TEXT PRIMARY KEY, sha256 TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE TABLE registered_run_artifacts (
    run_id TEXT REFERENCES registered_runs(id),
    artifact_id TEXT REFERENCES registered_artifacts(id),
    role TEXT NOT NULL, PRIMARY KEY (run_id, artifact_id, role)
);
CREATE TABLE registered_observations (
    id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES registered_runs(id),
    channel TEXT NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX idx_registered_observations_run ON registered_observations(run_id);
CREATE TABLE registered_comparisons (
    id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(case_id),
    left_id TEXT NOT NULL REFERENCES registered_observations(id),
    right_id TEXT NOT NULL REFERENCES registered_observations(id),
    verdict TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX idx_registered_comparisons_case ON registered_comparisons(case_id);
CREATE TABLE registered_requirement_comparisons (
    requirement_id TEXT REFERENCES requirements(requirement_id),
    comparison_id TEXT REFERENCES registered_comparisons(id),
    PRIMARY KEY (requirement_id, comparison_id)
);
CREATE TABLE accepted_stop_boundaries (
    case_id TEXT PRIMARY KEY REFERENCES cases(case_id), payload TEXT NOT NULL
);

CREATE TABLE suite_records (
    suite TEXT NOT NULL CHECK(suite IN ('syntax','supplemental-items','supplemental-modes')),
    id TEXT NOT NULL,
    case_id TEXT UNIQUE REFERENCES cases(case_id),
    title_ja TEXT NOT NULL, title_en TEXT NOT NULL,
    fixture TEXT NOT NULL, observations TEXT NOT NULL,
    PRIMARY KEY(suite, id),
    CHECK((suite='supplemental-items' AND case_id IS NULL) OR
          (suite!='supplemental-items' AND case_id IS NOT NULL AND id=case_id))
);
CREATE INDEX idx_suite_records_id ON suite_records(id);
CREATE TABLE suite_mode_items (
    mode_id TEXT NOT NULL, item_id TEXT NOT NULL,
    mode_suite TEXT NOT NULL DEFAULT 'supplemental-modes' CHECK(mode_suite='supplemental-modes'),
    item_suite TEXT NOT NULL DEFAULT 'supplemental-items' CHECK(item_suite='supplemental-items'),
    PRIMARY KEY(mode_id,item_id),
    FOREIGN KEY(mode_suite,mode_id) REFERENCES suite_records(suite,id),
    FOREIGN KEY(item_suite,item_id) REFERENCES suite_records(suite,id)
);
CREATE INDEX idx_suite_mode_items_item ON suite_mode_items(item_id);
CREATE TABLE suite_evidence (
    suite TEXT NOT NULL, id TEXT NOT NULL, position INTEGER NOT NULL, path TEXT NOT NULL,
    PRIMARY KEY(suite,id,position), UNIQUE(suite,id,path),
    FOREIGN KEY(suite,id) REFERENCES suite_records(suite,id)
);
CREATE INDEX idx_suite_evidence_path ON suite_evidence(path);
CREATE TABLE suite_fixture_files (
    suite TEXT NOT NULL, id TEXT NOT NULL, destination TEXT NOT NULL,
    path TEXT NOT NULL, sha256 TEXT NOT NULL,
    PRIMARY KEY(suite,id,destination), FOREIGN KEY(suite,id) REFERENCES suite_records(suite,id)
);
CREATE INDEX idx_suite_fixture_sha ON suite_fixture_files(sha256);
CREATE INDEX idx_suite_fixture_path ON suite_fixture_files(path);
CREATE TABLE scoped_acceptance_results (
    engine_sha256 TEXT NOT NULL, source_zip_sha256 TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(engine_sha256,source_zip_sha256,id)
);
CREATE TABLE scoped_serial_trials (
    engine_sha256 TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(engine_sha256,id)
);
CREATE TABLE playlist_inheritance (
    engine_sha256 TEXT NOT NULL, source_zip_sha256 TEXT NOT NULL, suite TEXT NOT NULL,
    historical_engine_sha256 TEXT NOT NULL, historical_source_zip_sha256 TEXT, rationale TEXT NOT NULL,
    PRIMARY KEY(engine_sha256,source_zip_sha256,suite)
);
CREATE TABLE formal_regression_followups (
    engine_sha256 TEXT NOT NULL, initial_source_zip_sha256 TEXT NOT NULL,
    distribution_source_zip_sha256 TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(engine_sha256,initial_source_zip_sha256,id)
);
CREATE TABLE gui_observations (
    engine_sha256 TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(engine_sha256,id)
);
CREATE TABLE playlist_replay_results (
    engine_sha256 TEXT NOT NULL, suite TEXT NOT NULL, id TEXT NOT NULL,
    payload TEXT NOT NULL, PRIMARY KEY(engine_sha256,suite,id)
);
CREATE TABLE suite_version_observations (
    suite TEXT NOT NULL, id TEXT NOT NULL, version TEXT NOT NULL,
    exit_code INTEGER, payload TEXT NOT NULL,
    PRIMARY KEY(suite,id,version), FOREIGN KEY(suite,id) REFERENCES suite_records(suite,id)
);
CREATE INDEX idx_suite_observations_version ON suite_version_observations(version,exit_code);
'''


def canonical_json(value):
    """Compact deterministic JSON used for payloads and run digests."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'))


def load_catalog(root):
    """Return case_catalog.load(root), importing the sibling module on demand."""
    module = sys.modules.get('case_catalog')
    if module is None:
        survey_browser = str(TOOLS_DIR / 'survey_browser')
        if survey_browser not in sys.path:
            sys.path.insert(0, survey_browser)
        import case_catalog as module
    return module.load(root)


def load_runs_iterable():
    from version_observations import iter_runs
    return iter_runs


def _case_rows(catalog):
    """Yield (case_id, category, verdict, original_row) for the case universe."""
    registered = catalog.get('registeredCases', {})
    for row in catalog['scenarios']:
        group = registered.get(row['i'])
        category = 'registered' if group and group['case'] else 'main'
        yield row['i'], category, row['v'], row
    for row in catalog['grammar']:
        yield row['case_id'], 'grammar', row.get('verdict'), row
    for row in catalog['supplementalModes']:
        yield row['case_id'], 'supplemental_mode', row.get('scenario_verdict'), row


def _ingest_targets_and_requirements(conn, catalog):
    """Insert the 694 primary targets plus their requirements in one pass.

    Also collects the per-requirement role references with their caseLinks
    maps, and the per-case evidence links from the targets' ev field, for the
    later junction ingests.
    """
    role_rows = []
    case_links = {}
    ev_links = {}
    requirement_rows = []
    target_rows = []
    for target in catalog['targets']:
        kind, name = target['k'], target['n']
        target_rows.append((
            kind, name, 1, target.get('o'), target.get('g'),
            canonical_json(target['sg']) if 'sg' in target else None,
            canonical_json(target['ref']) if 'ref' in target else None,
        ))
        for requirement in target['r']:
            requirement_id = requirement['i']
            note = requirement.get('note')
            extras = {key: requirement[key] for key in
                      ('caseLinks', 'boundaryObservation', 'observation')
                      if key in requirement}
            requirement_rows.append((
                requirement_id, kind, name, requirement.get('t'),
                requirement.get('status'), requirement.get('ja'),
                requirement.get('plain'), requirement.get('hash'),
                requirement.get('derivedHash'),
                canonical_json(note) if note is not None else None,
                canonical_json(extras) if extras else None,
            ))
            case_links[requirement_id] = requirement.get('caseLinks') or {}
            for ref in requirement['roles']:
                role_rows.append((requirement_id, ref['case'], ref['field'],
                                  ref['role']))
            for link in target['ev']:
                entries = ev_links.setdefault(link['c'], [])
                triple = (link['j'], link['e'])
                if triple not in entries:
                    entries.append(triple)
    conn.executemany(
        'INSERT INTO targets (kind, name, is_primary, comparison_outcome,'
        ' primary_genre, secondary_genres, payload) VALUES (?,?,?,?,?,?,?)',
        target_rows)
    conn.executemany(
        'INSERT INTO requirements (requirement_id, target_kind, target_name,'
        ' text, status, ja, plain_ja, original_sha256, derived_sha256, note,'
        ' payload) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
        requirement_rows)
    return ev_links, set(role_rows), case_links


def _ingest_cases(conn, catalog, case_ids):
    priority = set(catalog['priorityCaseIds'])
    verification = catalog['verification']
    offline = set(verification['offline'])
    native = set(verification['nativeWindows'])
    for label, subset in (('priority', priority), ('offline', offline),
                          ('nativeWindows', native)):
        outside = subset - case_ids
        if outside:
            raise ValueError(f'{label} list references unknown cases: '
                             f'{sorted(outside)[:5]}')
    rows = []
    for case_id, category, verdict, original in _case_rows(catalog):
        if category == 'main':
            payload = {'i': original['i'], 'v': original['v'], 't': original['t']}
        else:
            payload = original
        rows.append((case_id, category, verdict,
                     int(case_id in priority), int(case_id in offline),
                     int(case_id in native), canonical_json(payload)))
    conn.executemany(
        'INSERT INTO cases (case_id, category, verdict, is_priority,'
        ' offline_verified, native_windows, payload) VALUES (?,?,?,?,?,?,?)',
        rows)


def _ingest_case_targets(conn, catalog):
    """Insert case->target edges; unknown pairs become supplementary targets."""
    primary = {(row['k'], row['n']) for row in catalog['targets']}
    supplementary = {}
    edges = set()
    for row in catalog['scenarios']:
        for pair in row['t']:
            target = (pair['kind'], pair['name'])
            edges.add((row['i'], *target))
            if target not in primary:
                supplementary[target] = supplementary.get(target, 0) + 1
    conn.executemany(
        'INSERT INTO targets (kind, name, is_primary) VALUES (?,?,0)',
        [(kind, name) for kind, name in supplementary])
    conn.executemany(
        'INSERT INTO case_targets (case_id, target_kind, target_name)'
        ' VALUES (?,?,?)', sorted(edges))
    return len(supplementary), len(edges)


def _ingest_requirement_cases(conn, case_ids, role_rows, case_links, registered):
    """Insert requirement-case references, resolving ids when possible.

    The raw ledger reference (for example CASE00001) is always kept; case_id
    is filled only when the reference itself, or the requirement's caseLinks
    alias, names a case in the universe. Registered case declarations are
    inserted as direct links.
    """
    rows = []
    resolved = 0
    for requirement_id, referenced, field, role in sorted(role_rows):
        canonical = (case_links.get(requirement_id) or {}).get(referenced)
        if canonical is not None and canonical in case_ids:
            case_id = canonical
        elif referenced in case_ids:
            case_id = referenced
        else:
            case_id = None
        if case_id is not None:
            resolved += 1
        rows.append((requirement_id, referenced, case_id, field, role))
    for case_id, group in sorted(registered.items()):
        case = group['case']
        if case is not None:
            for requirement_id in case['requirement_ids']:
                rows.append((requirement_id, case_id, case_id,
                             'requirement_ids', 'REGISTERED_CASE_REQUIREMENT'))
                resolved += 1
    conn.executemany(
        'INSERT INTO requirement_cases (requirement_id, referenced_case,'
        ' case_id, field, role) VALUES (?,?,?,?,?)', rows)
    return len(rows), resolved


def _ingest_artifacts_and_evidence(conn, catalog):
    identity_to_id = {}
    artifact_rows = []
    asset_ids = []
    for asset in catalog['rawAssets']:
        if not asset.get('path') or not asset.get('sha256'):
            raise ValueError('raw asset lacks path or sha256: '
                             + canonical_json(asset)[:200])
        identity = (asset['path'], asset['sha256'], asset.get('role'),
                    asset.get('source'), asset.get('assignment'),
                    asset.get('archive_member'), asset.get('archive_sha256'))
        asset_id = identity_to_id.get(identity)
        if asset_id is None:
            asset_id = len(artifact_rows) + 1
            identity_to_id[identity] = asset_id
            artifact_rows.append(identity)
        asset_ids.append(asset_id)
    conn.executemany(
        'INSERT INTO artifacts (path, sha256, role, source, assignment,'
        ' archive_member, archive_sha256) VALUES (?,?,?,?,?,?,?)',
        artifact_rows)

    evidence_rows = []
    for row in catalog['scenarios']:
        case_id = row['i']
        raw = row['rawEvidence']
        for slot in INPUT_SLOTS:
            for position, index in enumerate(raw['inputs'].get(slot, [])):
                evidence_rows.append((case_id, '', slot, position,
                                      asset_ids[index]))
        for engine, indexes in raw['outputs'].items():
            for position, index in enumerate(indexes):
                evidence_rows.append((case_id, engine, OUTPUT_CATEGORY,
                                      position, asset_ids[index]))
    conn.executemany(
        'INSERT INTO case_evidence (case_id, engine, category, position,'
        ' asset_id) VALUES (?,?,?,?,?)', evidence_rows)
    return len(artifact_rows), len(evidence_rows)


def _ingest_evidence_links(conn, catalog, ev_links):
    """Insert per-case evidence links and their nested observation files."""
    link_rows = []
    file_rows = []
    for row in catalog['scenarios']:
        case_id = row['i']
        position = 0
        for link in row['rawEvidence'].get('supplemental_links', []):
            payload = {key: value for key, value in link.items()
                       if key not in LINK_PAYLOAD_OMIT}
            link_rows.append((case_id, position, link.get('source'),
                              link.get('collection'), link.get('availability'),
                              link.get('role'), link.get('path'),
                              link.get('sha256'), link.get('record_path'),
                              link.get('record_pointer'),
                              canonical_json(payload)))
            for file_position, member in enumerate(
                    link.get('observation_files', [])):
                file_rows.append((case_id, position, file_position,
                                  member['path'], member.get('sha256'),
                                  member.get('label'), member.get('role'),
                                  member.get('size'), member.get('bytes')))
            position += 1
        for readme_ja, readme_en in ev_links.get(case_id, ()):
            link_rows.append((case_id, position, TARGET_EVIDENCE_SOURCE, None,
                              None, None, None, None, None, None,
                              canonical_json({'readme_ja': readme_ja,
                                              'readme_en': readme_en})))
            position += 1
    conn.executemany(
        'INSERT INTO case_evidence_links (case_id, position, source,'
        ' collection, availability, role, path, sha256, record_path,'
        ' record_pointer, payload) VALUES (?,?,?,?,?,?,?,?,?,?,?)', link_rows)
    conn.executemany(
        'INSERT INTO evidence_link_files (case_id, link_position,'
        ' file_position, path, sha256, label, role, size, bytes)'
        ' VALUES (?,?,?,?,?,?,?,?,?)', file_rows)
    return len(link_rows), len(file_rows)


def _ingest_case_observations(conn, catalog, case_ids):
    """Preserve catalog observation sections matched by explicit case id.

    saved.records, saved.runOutputs, frozenResults.records, recovery,
    native.rows, relatedCaseObservations and historicalObservationScopes hold
    the only observations for many cases. Rows whose id is not a registered
    case stay unmatched and counted; they are never forced into the case
    universe. Decoded texts (saved.texts, native.texts) are stored keyed by
    content sha256 so queries can attach the observed content.

    None of these support records are runs: the runs table stays reserved
    for version_observations.iter_runs.
    """
    saved = catalog.get('saved') or {}
    counts = {}

    def retain_unbound(section, recorded_id, payload):
        conn.execute("INSERT INTO unbound_observations VALUES (?,?,?)",
                     (section, recorded_id, canonical_json(payload)))
        count_key = section + "_unmatched"
        counts[count_key] = counts.get(count_key, 0) + 1

    saved_rows = []
    saved_positions = {}
    for record in saved.get('records', []):
        case_id = record['id']
        if case_id not in case_ids:
            retain_unbound('saved_records', case_id, record)
            continue
        position = saved_positions.get(case_id, 0)
        saved_positions[case_id] = position + 1
        saved_rows.append((case_id, position, record.get('source'),
                           canonical_json(record)))
    conn.executemany(
        'INSERT INTO case_saved_records (case_id, position, source, payload)'
        ' VALUES (?,?,?,?)', saved_rows)

    run_output_rows = []
    for case_id, outputs in (saved.get('runOutputs') or {}).items():
        if case_id not in case_ids:
            retain_unbound('saved_run_outputs', case_id, outputs)
            continue
        run_output_rows.append((case_id, canonical_json(outputs)))
    conn.executemany(
        'INSERT INTO case_saved_run_outputs (case_id, payload)'
        ' VALUES (?,?)', run_output_rows)

    frozen = catalog.get('frozenResults') or {}
    frozen_rows = []
    frozen_positions = {}
    for record in frozen.get('records', []):
        case_id = record['id']
        if case_id not in case_ids:
            retain_unbound('frozen_records', case_id, record)
            continue
        position = frozen_positions.get(case_id, 0)
        frozen_positions[case_id] = position + 1
        frozen_rows.append((case_id, position, record.get('verdict'),
                            record.get('registry_sha256'),
                            record.get('limits'), canonical_json(record)))
    conn.executemany(
        'INSERT INTO case_frozen_records (case_id, position, verdict,'
        ' registry_sha256, limits, payload) VALUES (?,?,?,?,?,?)',
        frozen_rows)

    recovery_rows = []
    recovery_positions = {}
    for record in catalog.get('recovery', ()):
        case_id = record['id']
        if case_id not in case_ids:
            retain_unbound('recovery_records', case_id, record)
            continue
        position = recovery_positions.get(case_id, 0)
        recovery_positions[case_id] = position + 1
        recovery_rows.append((case_id, position, record.get('type'),
                              record.get('v'), canonical_json(record)))
    conn.executemany(
        'INSERT INTO case_recovery_records (case_id, position, record_type,'
        ' verdict, payload) VALUES (?,?,?,?,?)', recovery_rows)

    native_rows = []
    native_positions = {}
    for row in (catalog.get('native') or {}).get('rows', ()):
        case_id = row['id']
        if case_id not in case_ids:
            retain_unbound('native_rows', case_id, row)
            continue
        position = native_positions.get(case_id, 0)
        native_positions[case_id] = position + 1
        native_rows.append((case_id, position, row.get('bundle'),
                             row.get('reach_state'), row.get('comparison'),
                             canonical_json(row)))
    conn.executemany(
        'INSERT INTO case_native_rows (case_id, position, bundle,'
        ' reach_state, comparison, payload) VALUES (?,?,?,?,?,?)',
        native_rows)

    related_rows = []
    for case_id, row in (catalog.get('relatedCaseObservations')
                         or {}).items():
        if case_id not in case_ids:
            retain_unbound('related_observations', case_id, row)
            continue
        related_rows.append((case_id, row.get('source'),
                              row.get('source_sha256'), canonical_json(row)))
    conn.executemany(
        'INSERT INTO case_related_observations (case_id, source,'
        ' source_sha256, payload) VALUES (?,?,?,?)', related_rows)

    scope_rows = []
    for case_id, row in (catalog.get('historicalObservationScopes')
                         or {}).items():
        if case_id not in case_ids:
            retain_unbound('observation_scopes', case_id, row)
            continue
        scope_rows.append((case_id, canonical_json(row)))
    conn.executemany(
        'INSERT INTO case_observation_scopes (case_id, payload)'
        ' VALUES (?,?)', scope_rows)

    text_rows = []
    seen_text_shas = set()
    for section in ('native', 'saved'):
        texts = (catalog.get(section) or {}).get('texts') or {}
        for sha256, text in texts.items():
            if sha256 not in seen_text_shas:
                seen_text_shas.add(sha256)
                text_rows.append((sha256, text))
    conn.executemany(
        'INSERT INTO observation_texts (sha256, text) VALUES (?,?)',
        text_rows)

    counts.update({
        'saved_records': len(saved_rows),
        'saved_run_outputs': len(run_output_rows),
        'frozen_records': len(frozen_rows),
        'recovery_records': len(recovery_rows),
        'native_rows': len(native_rows),
        'related_observations': len(related_rows),
        'observation_scopes': len(scope_rows),
        'observation_texts': len(text_rows),
    })
    return counts


def _ingest_runs(conn, root, case_ids, iter_runs):
    """Store versioned runs; fail loudly on unknown cases or missing fields."""
    if iter_runs is None:
        return 0
    inserted = 0
    for run in iter_runs(root):
        case_id = run.get('case_id')
        engine = run.get('engine')
        if not isinstance(case_id, str) or not case_id or \
                not isinstance(engine, str) or not engine:
            raise ValueError('run record lacks case_id or engine: '
                             + canonical_json(run)[:200])
        if case_id not in case_ids:
            raise ValueError(f'run references unknown case: {case_id}')
        version = next((run[key] for key in RUN_VERSION_KEYS
                        if run.get(key) is not None), None)
        engine_sha = run.get('engine_sha256')
        payload = canonical_json(run)
        digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()
        before = conn.total_changes
        conn.execute(
            'INSERT OR IGNORE INTO runs (case_id, engine, engine_sha256,'
            ' version, digest, payload) VALUES (?,?,?,?,?,?)',
            (case_id, engine,
             engine_sha if isinstance(engine_sha, str) else None,
             version, digest, payload))
        inserted += conn.total_changes - before
    return inserted


def _insert_scoped_acceptance(conn, scoped):
    if not scoped:
        return
    address = (scoped['engine_sha256'], scoped['source_zip_sha256'])
    conn.executemany('INSERT INTO scoped_acceptance_results VALUES(?,?,?,?)', (
        (*address, row['id'], canonical_json(row)) for row in scoped['results']))
    comparison = scoped.get('serial_comparison')
    if comparison:
        conn.executemany('INSERT INTO scoped_serial_trials VALUES(?,?,?)', (
            (row['pyz_sha256'], row['id'], canonical_json(row)) for row in comparison['trials']))
    host = scoped['host_comparison']
    if host:
        conn.execute('INSERT INTO gui_observations VALUES(?,?,?)',(host['engine_sha256'],host['id'],canonical_json(host)))
    formal = scoped['formal_comparison']
    if formal:
        conn.executemany('INSERT INTO playlist_replay_results VALUES(?,?,?,?)', (
            (formal['engine_sha256'], 'regression', row['id'], canonical_json(row)) for row in formal['rows']))
    for suite, reason in scoped['inheritance'].items():
        pin = scoped['historical_engine_sha256']
        source = scoped['historical_source_zip_sha256']
        if suite == 'regression':
            reason = dict(reason, affected_formal_ids=scoped['affected_formal_ids'],
                          unmeasured_affected_formal_ids=scoped['unmeasured_affected_formal_ids'])
            if formal:
                pin = formal['engine_sha256']
                source = formal.get('measured_source_zip_sha256')
                reason['measured_test_inputs_sha256'] = formal['test_inputs_sha256']
        conn.execute('INSERT INTO playlist_inheritance VALUES(?,?,?,?,?,?)',
                     (*address, suite, pin, source, canonical_json(reason)))



def _insert_meta(conn, catalog, runs_source, runs_count, observation_counts):
    reference_sources = catalog.get('referenceSources') or {}
    saved = catalog.get('saved') or {}
    frozen = catalog.get('frozenResults') or {}
    values = {
        'schema_version': SCHEMA_VERSION,
        'built_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'root': '.',  # Evidence paths are relative to the extracted Survey tree.
        'catalog_generated_at': str(reference_sources.get('generated_at') or ''),
        'runs_source': runs_source,
        'runs_count': str(runs_count),
        'saved_coverage': canonical_json(saved.get('coverage') or {}),
        'frozen_schema': str(frozen.get('schema') or ''),
        'frozen_baseline': str(frozen.get('baseline') or ''),
    }
    for key, count in sorted(observation_counts.items()):
        if key.endswith('_unmatched'):
            values[key] = str(count)
    conn.executemany('INSERT INTO meta (key, value) VALUES (?,?)',
                     sorted(values.items()))


def _suite_archive_members(value, default_archive):
    if isinstance(value, dict):
        if 'member' in value:
            yield value.get('path', default_archive), value
        else:
            for child in value.values():
                yield from _suite_archive_members(child, default_archive)
    elif isinstance(value, list):
        for child in value:
            yield from _suite_archive_members(child, default_archive)


def _suite_versions(root, cid, obs, records_by_path):
    if 'records' not in obs:
        return obs.get('versions', {})
    path = obs['records']
    if path not in records_by_path:
        records = {}
        with repository_file(root, path).open(encoding='utf-8') as source:
            for line in source:
                record = json.loads(line)
                key = record['case_id']
                if key in records:
                    raise ValueError(f'{path}: duplicate observation ID {key}')
                records[key] = record
        records_by_path[path] = records
    if obs.get('case_id') != cid or cid not in records_by_path[path]:
        raise ValueError(f'{cid}: missing or misassigned observation in {path}')
    versions = records_by_path[path][cid]['observations']
    if set(obs['recorded_versions']) != set(versions):
        raise ValueError(f'{cid}: recorded versions disagree with {path}')
    expected = versions.get(obs.get('expected_version'), {})
    for field in ('exit_code', 'diagnostic', 'last_case_output'):
        if field in obs and obs[field] != expected.get(field):
            raise ValueError(f'{cid}: expected {field} disagrees with {path}')
    return versions


def _ingest_suites(conn, root, catalog):
    root = Path(root).resolve()
    suites = load_suites(root)
    legacy = {'syntax': {r['case_id'] for r in catalog['grammar']},
              'supplemental-items': {r['id'] for r in catalog['supplemental']},
              'supplemental-modes': {r['case_id'] for r in catalog['supplementalModes']}}
    mode_items = {r['case_id']: set(r['work_item_ids']) for r in catalog['supplementalModes']}
    item_modes = {item: set() for item in legacy['supplemental-items']}
    for mode, items in mode_items.items():
        for item in items:
            item_modes[item].add(mode)

    hashes = {}
    records_by_path = {}
    archives = {}
    archived_hashes = {}
    with ExitStack() as stack:
        for suite, rows in suites.items():
            ids = {r['id'] for r in rows}
            if ids != legacy[suite]:
                raise ValueError(f'{suite}: ID mismatch with original ledger: {sorted(ids ^ legacy[suite])}')
            for row in rows:
                cid = row['id']
                fixture = row['fixture']
                obs = row['observations']
                case_id = None if suite == 'supplemental-items' else cid
                conn.execute('INSERT INTO suite_records VALUES(?,?,?,?,?,?,?)',
                             (suite, cid, case_id, row['title_ja'], row['title_en'],
                              canonical_json(fixture), canonical_json(obs)))
                conn.executemany('INSERT INTO suite_evidence VALUES(?,?,?,?)',
                                 ((suite,cid,i,p) for i,p in enumerate(row['evidence'])))
                if suite == 'supplemental-items' and 'mode_ids' in fixture:
                    refs = fixture['mode_ids']
                    if not isinstance(refs,list) or len(refs)!=len(item_modes[cid]) or set(refs)!=item_modes[cid]:
                        raise ValueError(f'{cid}: mode_ids disagree with the original membership')
                if suite == 'supplemental-modes':
                    if set(row['item_ids']) != mode_items[cid]:
                        raise ValueError(f'{cid}: item_ids disagree with the original membership')
                    conn.executemany('INSERT INTO suite_mode_items(mode_id,item_id) VALUES(?,?)',
                                     ((cid,item) for item in row['item_ids']))
                files = fixture.get('files', {})
                entries = files.items() if isinstance(files,dict) else ((f['destination'],f) for f in files)
                for dest, entry in entries:
                    path = entry['path']
                    if path not in hashes:
                        hashes[path] = hashlib.sha256(repository_file(root,path).read_bytes()).hexdigest()
                    if hashes[path] != entry['sha256']:
                        raise ValueError(f'{cid}: fixture SHA-256 mismatch: {path}')
                    conn.execute('INSERT INTO suite_fixture_files VALUES(?,?,?,?,?)',
                                 (suite,cid,dest,path,hashes[path]))

                versions = _suite_versions(root, cid, obs, records_by_path)
                if 'expected_version' in obs and obs['expected_version'] not in versions:
                    raise ValueError(f'{cid}: missing expected version')
                for version, result in versions.items():
                    for path, ref in _suite_archive_members(result, obs.get('archive')):
                        if path not in archives:
                            archives[path] = stack.enter_context(ZipFile(repository_file(root,path)))
                        key = (path, ref['member'])
                        if key not in archived_hashes:
                            try:
                                raw = archives[path].read(ref['member'])
                            except KeyError as exc:
                                raise ValueError(f'{cid}: missing member {key}') from exc
                            archived_hashes[key] = hashlib.sha256(raw).hexdigest()
                        if archived_hashes[key] != ref['sha256']:
                            raise ValueError(f'{cid}: observation SHA-256 mismatch: {key}')
                    conn.execute('INSERT INTO suite_version_observations VALUES(?,?,?,?,?)',
                                 (suite,cid,version,result['exit_code'],canonical_json(result)))
    return {suite:len(rows) for suite,rows in suites.items()}


def derive(conn, root, catalog, iter_runs):
    """Fill a fresh database from the catalog and the run iterator."""
    case_ids = {case_id for case_id, _, _, _ in _case_rows(catalog)}
    conn.executescript(SCHEMA)
    ev_links, role_rows, case_links = _ingest_targets_and_requirements(
        conn, catalog)
    _ingest_cases(conn, catalog, case_ids)
    suite_counts = _ingest_suites(conn, root, catalog)
    replay = load_final_replay(root)
    scoped = load_scoped_acceptance(root, replay)
    _insert_scoped_acceptance(conn, scoped)
    optimized = load_final_replay(root, GUI_PERFORMANCE_REPLAY)
    replays = [replay, optimized]
    previous = None
    for directory in registered_review05_directories(root):
        review = load_final_replay(root, directory, previous=previous)
        if directory == REVIEW05_CURRENT_REPLAY:
            previous = review
        replays.append(review)
    for replay in (r for r in replays if r is not None):
        conn.executemany('INSERT INTO formal_regression_followups VALUES(?,?,?,?,?)', (
            (replay['engine_sha256'], replay['source_zip_sha256'], replay['distribution_source_zip_sha256'], key, canonical_json(row))
            for key, row in replay['formal_followups'].items()))
        conn.executemany('INSERT INTO formal_regression_followups VALUES(?,?,?,?,?)', (
            (replay['engine_sha256'], replay['source_zip_sha256'],
             replay['distribution_source_zip_sha256'], key, canonical_json(row))
            for key, row in replay.get('environment_followups', {}).items()))
        conn.executemany('INSERT INTO gui_observations VALUES(?,?,?)', (
            (replay['engine_sha256'], row['id'], canonical_json(row)) for row in replay['gui']))
        conn.executemany('INSERT INTO playlist_replay_results VALUES(?,?,?,?)', (
            (replay['engine_sha256'], name, cid, canonical_json(row))
            for name, records in replay['playlists'].items() for cid, row in records.items()))
    conn.executemany('INSERT INTO playlist_replay_results VALUES(?,?,?,?)', (
        (record['engine_sha256'], suite + '-native', case_id, canonical_json(record))
        for suite in ('main', 'supplemental')
        for case_id, record in load_native_playlist_replay(root, suite).items()))
    formal = load_latest_formal(root)
    if formal:
        conn.executemany('INSERT INTO playlist_replay_results VALUES(?,?,?,?)', (
            (formal['engine_sha256'], 'regression', cid, canonical_json(row))
            for cid, row in formal['rows'].items()))
    insert_history(conn, load_history(root))
    supplementary_count, edge_count = _ingest_case_targets(conn, catalog)
    registered = catalog.get('registeredCases', {})
    requirement_case_count, resolved_count = _ingest_requirement_cases(
        conn, case_ids, role_rows, case_links, registered)
    artifact_count, evidence_count = _ingest_artifacts_and_evidence(
        conn, catalog)
    link_count, file_count = _ingest_evidence_links(conn, catalog, ev_links)
    observation_counts = _ingest_case_observations(conn, catalog, case_ids)
    comparison_dir = root / "evidence/case-condition-comparisons"
    comparison_index = json.loads((comparison_dir / "index.json").read_bytes())
    for cid, entry in comparison_index["cases"].items():
        source = comparison_dir / "cases" / (cid + ".json")
        rel = source.relative_to(root).as_posix()
        digest = next(f["sha256"] for f in entry["files"] if f["path"] == rel)
        raw = source.read_bytes()
        record = json.loads(raw)
        if hashlib.sha256(raw).hexdigest() != digest or record["case_id"] != cid:
            raise ValueError(f"Comparison does not match its case: {cid}")
        conn.execute("INSERT INTO case_comparisons VALUES(?,?,?,?)",
                     (cid, rel, digest, canonical_json(record)))
    runs_count = _ingest_runs(conn, root, case_ids, iter_runs)
    _ingest_registered(conn, registered)
    conn.executemany('INSERT INTO accepted_stop_boundaries VALUES(?,?)', (
        (cid, canonical_json(row)) for cid, row in catalog.get('acceptedStopBoundaries', {}).items()))
    runs_source = 'version_observations' if iter_runs is not None else 'unavailable'
    _insert_meta(conn, catalog, runs_source, runs_count,
                 observation_counts)
    categories = {}
    for _, category, _, _ in _case_rows(catalog):
        categories[category] = categories.get(category, 0) + 1
    violations = conn.execute('PRAGMA foreign_key_check').fetchall()
    if violations:
        raise ValueError('foreign key violations: ' + repr(violations[:5]))
    return {
        'primary_targets': len(catalog['targets']),
        'supplementary_targets': supplementary_count,
        'requirements': sum(len(target['r']) for target in catalog['targets']),
        'cases': len(case_ids),
        'case_categories': categories,
        'suite_counts': suite_counts,
        'case_target_edges': edge_count,
        'requirement_case_refs': requirement_case_count,
        'requirement_cases_resolved': resolved_count,
        'artifacts': artifact_count,
        'case_evidence': evidence_count,
        'evidence_links': link_count,
        'evidence_link_files': file_count,
        'observations': observation_counts,
        'runs': runs_count,
        'runs_source': runs_source,
    }


def _ingest_registered(conn, groups):
    artifacts = {key: value for group in groups.values() for key, value in group['artifacts'].items()}
    conn.executemany('INSERT INTO registered_artifacts VALUES(?,?,?)', (
        (key, row['sha256'], canonical_json(row)) for key, row in artifacts.items()))
    for cid, group in groups.items():
        conn.executemany('INSERT INTO registered_case_links VALUES(?,?)',
                         ((related, cid) for related in group['related_case_ids']))
        for row in group['runs']:
            conn.execute('INSERT INTO registered_runs VALUES(?,?,?,?)',
                         (row['id'], cid, row['engine_sha256'], canonical_json(row)))
            conn.executemany('INSERT INTO registered_run_artifacts VALUES(?,?,?)', (
                (row['id'], aid, role) for role in ('fixture', 'evidence') for aid in row[role]))
        conn.executemany('INSERT INTO registered_observations VALUES(?,?,?,?,?)', (
            (row['id'], row['run_id'], row['channel'], row['status'], canonical_json(row))
            for row in group['observations']))
        for row in group['comparisons']:
            conn.execute('INSERT INTO registered_comparisons VALUES(?,?,?,?,?,?)',
                         (row['id'], cid, *row['observations'], row['verdict'], canonical_json(row)))
            conn.executemany('INSERT INTO registered_requirement_comparisons VALUES(?,?)',
                             ((rid, row['id']) for rid in row['requirement_ids']))


def build_database(root, db_path):
    """Derive the catalog into db_path through an atomic rebuild."""
    root = Path(root)
    db_path = Path(db_path)
    try:
        inside = db_path.resolve().is_relative_to(root.resolve())
    except (OSError, ValueError):
        inside = False
    if inside:
        print(f'warning: {db_path} is inside the repository; '
              'derived databases are not repository artifacts',
              file=sys.stderr)
    _assert_replaceable(db_path)
    catalog = load_catalog(root)
    iter_runs = load_runs_iterable()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    staging = db_path.with_name(f'.{db_path.name}.rebuild-{os.getpid()}.tmp')
    try:
        conn = sqlite3.connect(staging)
        try:
            conn.execute('PRAGMA foreign_keys = ON')
            conn.execute('PRAGMA journal_mode = OFF')
            conn.execute('PRAGMA synchronous = OFF')
            summary = derive(conn, root, catalog, iter_runs)
            conn.commit()
        finally:
            conn.close()
        os.replace(staging, db_path)
    except BaseException:
        staging.unlink(missing_ok=True)
        raise
    return summary


def _connect_readonly(db_path):
    """Open an existing database read-only through a percent-encoded URI."""
    uri = 'file:' + quote(Path(db_path).resolve().as_posix()) + '?mode=ro'
    return sqlite3.connect(uri, uri=True)


def _assert_replaceable(db_path):
    """Refuse to replace an existing file that is not our derived database.

    Atomic rebuilds must never clobber unrelated data: a destination may only
    be replaced when it is absent, or when it is a SQLite file carrying this
    tool's meta schema_version marker.
    """
    if not db_path.exists():
        return
    if db_path.is_dir():
        raise ValueError(f'{db_path} is a directory; '
                         'choose a database file path')
    try:
        conn = _connect_readonly(db_path)
        try:
            row = conn.execute(
                "SELECT value FROM meta WHERE key='schema_version'"
            ).fetchone()
        finally:
            conn.close()
    except sqlite3.DatabaseError as error:
        raise ValueError(
            f'{db_path} exists and is not a case database ({error}); '
            'refusing to replace it') from None
    if row is None:
        raise ValueError(
            f'{db_path} exists without case-database metadata; '
            'refusing to replace it')


def _collect_text_sha_values(value, found):
    """Gather sha256 and display_sha256 strings nested in a payload."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ('sha256', 'display_sha256') and isinstance(item, str):
                found.add(item)
            else:
                _collect_text_sha_values(item, found)
    elif isinstance(value, list):
        for item in value:
            _collect_text_sha_values(item, found)


def _replay_results(conn, suite, record_id):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='playlist_replay_results'").fetchone():
        return {}
    return {pin: json.loads(payload) for pin, payload in conn.execute(
        'SELECT engine_sha256,payload FROM playlist_replay_results WHERE suite=? AND id=?', (suite, record_id))}


def _suite_detail(conn, record_id, suite=None, *, linked_case=False):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='suite_records'").fetchone():
        return None
    key = 'case_id' if linked_case else 'id'
    sql = f'SELECT * FROM suite_records WHERE {key}=?'
    parameters = [record_id]
    if suite is not None:
        sql += ' AND suite=?'
        parameters.append(suite)
    rows = conn.execute(sql, parameters).fetchall()
    if not rows:
        return None
    if len(rows) > 1:
        raise ValueError(f'{record_id}: specify --suite to select a ledger')
    detail = dict(rows[0])
    suite = detail['suite']
    for field in ('fixture', 'observations'):
        detail[field] = json.loads(detail[field])
    detail['evidence'] = [r[0] for r in conn.execute(
        'SELECT path FROM suite_evidence WHERE suite=? AND id=? ORDER BY position', (suite,record_id))]
    detail['version_observations'] = {v:json.loads(payload) for v,payload in conn.execute(
        'SELECT version,payload FROM suite_version_observations WHERE suite=? AND id=? ORDER BY version',
        (suite,record_id))}
    playlist = {'syntax': 'syntax', 'supplemental-modes': 'supplemental'}.get(suite)
    if playlist:
        detail['playlist_replay_results'] = _replay_results(conn, playlist, record_id)
    if suite == 'supplemental-modes':
        detail['native_playlist_replay_results'] = _replay_results(conn, 'supplemental-native', record_id)
        detail['item_ids'] = [r[0] for r in conn.execute(
            'SELECT item_id FROM suite_mode_items WHERE mode_id=? ORDER BY item_id', (record_id,))]
    return detail


def query_case(db_path, case_id, suite=None):
    """Return every indexed relation for one case, or None when unknown."""
    conn = _connect_readonly(db_path)
    conn.row_factory = sqlite3.Row
    try:
        if suite == 'regression':
            records = _replay_results(conn, suite, case_id)
            release = query_history(conn, case_id, regression=True)
            if not (records or release):
                return None
            detail = {'suite': suite, 'id': case_id, 'playlist_replay_results': records}
            if release:
                detail['release_history'] = release
            return detail
        if suite:
            return _suite_detail(conn, case_id, suite)
        row = conn.execute('SELECT * FROM cases WHERE case_id=?',
                           (case_id,)).fetchone()
        if row is None:
            return _suite_detail(conn, case_id)
        result = {
            'case_id': row['case_id'],
            'category': row['category'],
            'playlist_replay_results': _replay_results(conn, 'main', case_id),
            'native_playlist_replay_results': _replay_results(conn, 'main-native', case_id),
            'verdict': row['verdict'],
            'is_priority': bool(row['is_priority']),
            'offline_verified': bool(row['offline_verified']),
            'native_windows': bool(row['native_windows']),
            'payload': json.loads(row['payload']),
            'targets': [dict(target) for target in conn.execute(
                'SELECT t.kind, t.name, t.is_primary, t.comparison_outcome'
                ' FROM case_targets ct JOIN targets t'
                ' ON t.kind = ct.target_kind AND t.name = ct.target_name'
                ' WHERE ct.case_id=?'
                ' ORDER BY t.is_primary DESC, t.kind, t.name', (case_id,))],
            'requirements': [dict(item) for item in conn.execute(
                'SELECT r.requirement_id, rc.referenced_case, rc.case_id,'
                ' rc.field, rc.role, r.status'
                ' FROM requirement_cases rc JOIN requirements r'
                ' ON r.requirement_id = rc.requirement_id'
                ' WHERE rc.case_id=? OR rc.referenced_case=?'
                ' ORDER BY r.requirement_id, rc.referenced_case, rc.field',
                (case_id, case_id))],
            'evidence_inputs': [dict(item) for item in conn.execute(
                'SELECT ce.category, ce.position, a.path, a.sha256, a.role,'
                ' a.source, a.assignment'
                ' FROM case_evidence ce JOIN artifacts a'
                ' ON a.asset_id = ce.asset_id'
                ' WHERE ce.case_id=? AND ce.category != ?'
                ' ORDER BY ce.category, ce.position',
                (case_id, OUTPUT_CATEGORY))],
            'evidence_outputs': [dict(item) for item in conn.execute(
                'SELECT ce.engine, ce.position, a.path, a.sha256, a.role,'
                ' a.source, a.assignment'
                ' FROM case_evidence ce JOIN artifacts a'
                ' ON a.asset_id = ce.asset_id'
                ' WHERE ce.case_id=? AND ce.category = ?'
                ' ORDER BY ce.engine, ce.position',
                (case_id, OUTPUT_CATEGORY))],
            'evidence_links': [],
            'saved_records': [],
            'saved_run_outputs': None,
            'frozen_records': [],
            'recovery_records': [],
            'native_rows': [],
            'related_observations': None,
            'observation_scope': None,
            'observation_texts': {},
            'runs': [dict(item) for item in conn.execute(
                'SELECT engine, engine_sha256, version, digest, payload'
                ' FROM runs'
                ' WHERE case_id=? ORDER BY engine, version, run_id',
                (case_id,))],
        }
        if row['category'] in ('grammar', 'supplemental_mode'):
            detail = _suite_detail(conn, case_id, linked_case=True)
            if detail is not None:
                result['suite_record'] = detail
        release = query_history(conn, case_id)
        if release:
            result['release_history'] = release
        comparison = conn.execute("SELECT path, sha256, payload FROM case_comparisons WHERE case_id=?",
                                  (case_id,)).fetchone()
        result["condition_comparison"] = None if comparison is None else {
            "path": comparison["path"], "sha256": comparison["sha256"], "record": json.loads(comparison["payload"])}
        boundary = conn.execute('SELECT payload FROM accepted_stop_boundaries WHERE case_id=?', (case_id,)).fetchone()
        if boundary:
            result['accepted_stop_boundary'] = json.loads(boundary[0])
        for item in result['runs']:
            item['payload'] = json.loads(item['payload'])
        result['registered'] = {
            key: [json.loads(row[0]) for row in conn.execute(query, (case_id,))]
            for key, query in {
                'runs': 'SELECT payload FROM registered_runs WHERE case_id=? ORDER BY id',
                'observations': (
                    'SELECT o.payload FROM registered_observations o JOIN registered_runs r ON r.id=o.run_id'
                    ' WHERE r.case_id=? ORDER BY o.id'),
                'comparisons': 'SELECT payload FROM registered_comparisons WHERE case_id=? ORDER BY id',
                'artifacts': (
                    'SELECT a.payload FROM registered_artifacts a WHERE id IN ('
                    'SELECT link.artifact_id FROM registered_run_artifacts link JOIN registered_runs r'
                    ' ON r.id=link.run_id WHERE r.case_id=?) ORDER BY a.id'),
            }.items()
        }
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='registered_case_links'").fetchone():
            related = [item[0] for item in conn.execute(
                'SELECT historical_case_id FROM registered_case_links WHERE followup_case_id=? ORDER BY historical_case_id',
                (case_id,))]
            followups = [item[0] for item in conn.execute(
                'SELECT followup_case_id FROM registered_case_links WHERE historical_case_id=? ORDER BY followup_case_id',
                (case_id,))]
            if related:
                result['related_historical_case_ids'] = related
            if followups:
                result['registered_followup_ids'] = followups
        links = conn.execute(
            'SELECT position, source, collection, availability, role, path,'
            ' sha256, record_path, record_pointer, payload'
            ' FROM case_evidence_links WHERE case_id=? ORDER BY position',
            (case_id,)).fetchall()
        for link in links:
            files = [dict(member) for member in conn.execute(
                'SELECT file_position, path, sha256, label, role, size, bytes'
                ' FROM evidence_link_files WHERE case_id=? AND link_position=?'
                ' ORDER BY file_position', (case_id, link['position']))]
            entry = dict(link)
            entry['payload'] = json.loads(entry['payload'])
            entry['files'] = files
            result['evidence_links'].append(entry)
        for table, key in (('case_saved_records', 'saved_records'),
                           ('case_frozen_records', 'frozen_records'),
                           ('case_recovery_records', 'recovery_records'),
                           ('case_native_rows', 'native_rows')):
            result[key] = [json.loads(item[0]) for item in conn.execute(
                f'SELECT payload FROM {table} WHERE case_id=?'
                ' ORDER BY position', (case_id,))]
        single = conn.execute(
            'SELECT payload FROM case_saved_run_outputs WHERE case_id=?',
            (case_id,)).fetchone()
        result['saved_run_outputs'] = json.loads(single[0]) if single else None
        single = conn.execute(
            'SELECT payload FROM case_related_observations WHERE case_id=?',
            (case_id,)).fetchone()
        result['related_observations'] = (
            json.loads(single[0]) if single else None)
        single = conn.execute(
            'SELECT payload FROM case_observation_scopes WHERE case_id=?',
            (case_id,)).fetchone()
        result['observation_scope'] = (
            json.loads(single[0]) if single else None)
        sha_values = set()
        for section in ('saved_records', 'frozen_records',
                        'recovery_records', 'native_rows'):
            for payload in result[section]:
                _collect_text_sha_values(payload, sha_values)
        for sha256 in sorted(sha_values):
            found = conn.execute(
                'SELECT text FROM observation_texts WHERE sha256=?',
                (sha256,)).fetchone()
            if found is not None:
                result['observation_texts'][sha256] = found[0]
        return result
    finally:
        conn.close()


def database_stats(db_path):
    """Return table counts and meta rows for a built database."""
    conn = _connect_readonly(db_path)
    try:
        counts = {}
        for table in ('targets', 'requirements', 'cases', 'case_targets',
                      'requirement_cases', 'artifacts', 'case_evidence',
                      'case_evidence_links', 'evidence_link_files',
                      'case_saved_records', 'case_saved_run_outputs',
                      'case_frozen_records', 'case_recovery_records',
                      'case_native_rows', 'case_related_observations',
                      'case_observation_scopes', 'observation_texts',
                      'runs'):
            counts[table] = conn.execute(
                f'SELECT COUNT(*) FROM {table}').fetchone()[0]
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for table in ('suite_records','suite_evidence','suite_mode_items',
                      'suite_fixture_files','suite_version_observations'):
            if table in tables:
                counts[table] = conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
        if 'formal_regression_followups' in tables:
            counts['formal_regression_followups'] = conn.execute(
                'SELECT COUNT(*) FROM formal_regression_followups').fetchone()[0]
        counts['targets_primary'] = conn.execute(
            'SELECT COUNT(*) FROM targets WHERE is_primary=1').fetchone()[0]
        counts['targets_supplementary'] = conn.execute(
            'SELECT COUNT(*) FROM targets WHERE is_primary=0').fetchone()[0]
        meta = dict(conn.execute('SELECT key, value FROM meta'))
        return {'counts': counts, 'meta': meta}
    finally:
        conn.close()


def formal_regression_followups(db_path):
    """Return initial and rerun evidence separately, keyed by formal test ID."""
    conn = _connect_readonly(db_path)
    try:
        return [
            {'engine_sha256': row[0], 'initial_source_zip_sha256': row[1],
             'distribution_source_zip_sha256': row[2], 'test_id': row[3],
             'record': json.loads(row[4])}
            for row in conn.execute(
                'SELECT engine_sha256, initial_source_zip_sha256, '
                'distribution_source_zip_sha256, id, payload '
                'FROM formal_regression_followups ORDER BY id')
        ]
    finally:
        conn.close()


def _print_suite(record, out):
    print(f"{record['suite']}  {record['id']}", file=out)
    if record['suite'] != 'regression':
        print(record['title_ja'], file=out)
        print(record['title_en'], file=out)
    for key in ('fixture','item_ids','observations','version_observations','evidence','release_history'):
        if key in record:
            print(f'  {key}: {canonical_json(record[key])}', file=out)
    for pin, row in record.get('playlist_replay_results', {}).items():
        print(f'  recorded replay {pin}: {canonical_json(row)}', file=out)


def _print_case(result, out=sys.stdout):
    if 'suite' in result:
        _print_suite(result, out)
        return
    flags = [label for label, value in
             (('priority', result['is_priority']),
              ('offline-verified', result['offline_verified']),
              ('native-windows', result['native_windows'])) if value]
    print(f"case: {result['case_id']}", file=out)
    print(f"  category: {result['category']}", file=out)
    print(f"  verdict: {result['verdict']}", file=out)
    if 'release_history' in result:
        print(f"  release history: {canonical_json(result['release_history'])}", file=out)
    print('  flags: ' + (', '.join(flags) if flags else 'none'), file=out)
    print('targets:', file=out)
    for target in result['targets']:
        marker = 'primary' if target['is_primary'] else 'supplementary'
        outcome = target['comparison_outcome'] or '?'
        print(f"  {target['kind']}:{target['name']} [{marker}] {outcome}",
              file=out)
    print(f"requirements ({len(result['requirements'])}):", file=out)
    for item in result['requirements']:
        resolved = item['case_id'] or 'unresolved'
        print(f"  {item['requirement_id']} {item['role']} ({item['field']})"
              f" -> {item['referenced_case']} [{resolved}]", file=out)
    print(f"evidence inputs ({len(result['evidence_inputs'])}):", file=out)
    for item in result['evidence_inputs']:
        print(f"  {item['category']}[{item['position']}] {item['path']}", file=out)
        print(f"    sha256={item['sha256']} role={item['role']}"
              f" assignment={item['assignment']}", file=out)
    print(f"evidence outputs ({len(result['evidence_outputs'])}):", file=out)
    for item in result['evidence_outputs']:
        print(f"  {item['engine']}[{item['position']}] {item['path']}", file=out)
        print(f"    sha256={item['sha256']} role={item['role']}"
              f" assignment={item['assignment']}", file=out)
    print(f"evidence links ({len(result['evidence_links'])}):", file=out)
    for link in result['evidence_links']:
        print(f"  #{link['position']} source={link['source']}"
              f" collection={link['collection']}"
              f" availability={link['availability']}", file=out)
        if link['path']:
            print(f"     {link['path']}", file=out)
        if link['sha256']:
            print(f"     sha256={link['sha256']}", file=out)
        if link['record_pointer']:
            print(f"     record: {link['record_pointer']}"
                  f" ({link['record_path']})", file=out)
        readme_ja = link['payload'].get('readme_ja')
        if link['source'] == TARGET_EVIDENCE_SOURCE:
            print(f"     readme: {readme_ja} / {link['payload'].get('readme_en')}",
                  file=out)
        print(f"     nested files: {len(link['files'])}", file=out)
    print(f"saved records ({len(result['saved_records'])}):", file=out)
    for record in result['saved_records']:
        print(f"  [{record.get('id')}] source={record.get('source')}"
              f" fields={sorted((record.get('fields') or {}))}", file=out)
    if result['saved_run_outputs'] is not None:
        engines = ', '.join(f"{engine}={len(outputs)}"
                            for engine, outputs in
                            sorted(result['saved_run_outputs'].items()))
        print(f"saved run outputs: {engines}", file=out)
    print(f"frozen records ({len(result['frozen_records'])}):", file=out)
    for record in result['frozen_records']:
        print(f"  [{record.get('id')}] verdict={record.get('verdict')}"
              f" excerpts={len(record.get('excerpts', []))}", file=out)
    print(f"recovery records ({len(result['recovery_records'])}):", file=out)
    for record in result['recovery_records']:
        print(f"  [{record.get('id')}] type={record.get('type')}"
              f" verdict={record.get('v')}", file=out)
    print(f"native rows ({len(result['native_rows'])}):", file=out)
    for row in result['native_rows']:
        print(f"  [{row.get('id')}] bundle={row.get('bundle')}"
              f" reach={row.get('reach_state')}"
              f" comparison={row.get('comparison')}", file=out)
    if result['related_observations'] is not None:
        related = result['related_observations']
        print(f"related observations: source={related.get('source')}"
              f" ({len(related.get('cases', []))} related cases)", file=out)
    if result['observation_scope'] is not None:
        print('observation scope: ja/en retained', file=out)
    print(f"observation texts ({len(result['observation_texts'])}):",
          file=out)
    for sha256, text in result['observation_texts'].items():
        preview = text.splitlines()[0] if text.splitlines() else ''
        print(f"  {sha256} {preview[:80]}", file=out)
    print(f"runs ({len(result['runs'])}):", file=out)
    for run in result['runs']:
        version = '' if run['version'] is None else f" version={run['version']}"
        print(f"  {run['engine']} sha={run['engine_sha256']}{version}"
              f" digest={run['digest']}", file=out)
    for key, rows in result['registered'].items():
        if rows:
            print(f"registered {key} ({len(rows)}):", file=out)
            for row in rows:
                print(f"  {canonical_json(row)}", file=out)
    if 'accepted_stop_boundary' in result:
        print(f"accepted stop boundary: {canonical_json(result['accepted_stop_boundary'])}", file=out)
    for replay in result['playlist_replay_results'].values():
        review = replay.get('m3_case_review')
        if review:
            record = review['record']
            source = review['source']
            print(f"review-05 fixed follow-up: {record['m3判定']}", file=out)
            print(f"  {record['判断根拠']}", file=out)
            print(f"  {source['path']}:{source['line']} sha256={source['sha256']}", file=out)
            supplement = review.get('supplementary_evidence')
            if supplement:
                print(f"  Follow-up conditions: {supplement['condition_delta']}", file=out)
                for run in supplement['runs']:
                    print(f"    {run['run_id']} sha256={run['engine_sha256']}", file=out)
                    if 'observed' in run:
                        print(f"      {canonical_json(run['observed'])}", file=out)
                    for ref in run['evidence']:
                        print(f"      {ref['path']}{ref.get('pointer', '')}", file=out)
        saved = replay.get('supplementary_evidence')
        if saved is None:
            continue
        extra = saved['observation']
        main = saved['main_replay']
        ledger = main['ledger']
        print('saved supplementary evidence:', file=out)
        print('  recorded main replay: ' + ', '.join(f'{os}={outcome}'
              for os, outcome in main['outcomes'].items()), file=out)
        print(f"  {ledger['path']}:{ledger['line']} sha256={ledger['sha256']}", file=out)
        source = saved['observation_ledger']
        if source != ledger:
            print(f"  observation source: {source['path']}:{source['line']} sha256={source['sha256']}", file=out)
        print(f"  {extra['scope_en']}", file=out)
        for ref in extra['details']['evidence_locators']:
            suffix = '#' + ref['pointer'] if ref['pointer'] else ''
            print(f"  {ref['path']}{suffix} sha256={ref['sha256']}", file=out)
        for ref in saved['readback_files']:
            location = f"{ref['path']}:{ref['line']}" if 'line' in ref else ref['path']
            print(f"  [{ref['availability']}] {location} sha256={ref['sha256']}", file=out)
        for link in saved['case_links']:
            print(f"  {link['relation']}: {link['case_id']}", file=out)
    if 'suite_record' in result:
        _print_suite(result['suite_record'],out)


def _print_summary(summary, db_path):
    print(f'built {db_path}')
    print(f"  targets: {summary['primary_targets']} primary,"
          f" {summary['supplementary_targets']} supplementary")
    print(f"  requirements: {summary['requirements']}")
    categories = ', '.join(f"{count} {name}" for name, count in
                           sorted(summary['case_categories'].items()))
    print(f"  cases: {summary['cases']} ({categories})")
    print('  suite records: ' + ', '.join(f'{k}={v}' for k,v in summary['suite_counts'].items()))
    print(f"  case-target edges: {summary['case_target_edges']}")
    print(f"  requirement-case refs: {summary['requirement_case_refs']}"
          f" ({summary['requirement_cases_resolved']} resolved)")
    print(f"  artifacts: {summary['artifacts']}")
    print(f"  case evidence rows: {summary['case_evidence']}")
    print(f"  evidence links: {summary['evidence_links']}"
          f" (+ {summary['evidence_link_files']} nested files)")
    observations = summary['observations']
    print(f"  saved records: {observations['saved_records']}"
          f" ({observations.get('saved_records_unmatched', 0)} unmatched)"
          f" + run outputs {observations['saved_run_outputs']}")
    print(f"  frozen records: {observations['frozen_records']}")
    print(f"  recovery records: {observations['recovery_records']}"
          f" ({observations.get('recovery_records_unmatched', 0)} unmatched)")
    print(f"  native rows: {observations['native_rows']}"
          f" ({observations.get('native_rows_unmatched', 0)} unmatched)")
    print(f"  related observations: {observations['related_observations']}"
          f" + scopes {observations['observation_scopes']}")
    print(f"  observation texts: {observations['observation_texts']}")
    print(f"  runs: {summary['runs']} (source: {summary['runs_source']})")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)

    def add_common(sub):
        sub.add_argument('--root', type=Path, default=DEFAULT_ROOT,
                         help='survey repository root (default: %(default)s)')
        sub.add_argument('--db', type=Path, default=DEFAULT_DB,
                         help='database path (default: %(default)s)')

    build_parser = commands.add_parser(
        'build', help='derive the database atomically')
    add_common(build_parser)

    query_parser = commands.add_parser(
        'query', help='print every indexed relation for one case')
    add_common(query_parser)
    query_parser.add_argument('case_id')
    query_parser.add_argument('--suite', choices=(*SUITES, 'regression'),
                              help='return the record in this canonical suite')
    query_parser.add_argument('--json', action='store_true',
                              help='emit the full result as JSON')

    stats_parser = commands.add_parser(
        'stats', help='print table counts and build metadata')
    add_common(stats_parser)

    args = parser.parse_args(argv)
    try:
        if args.command == 'build':
            summary = build_database(args.root, args.db)
            _print_summary(summary, args.db)
            return 0
        if not args.db.exists():
            if args.command == 'stats':
                parser.error(f'database not found: {args.db}')
            print(f'database not found; building {args.db}', file=sys.stderr)
            summary = build_database(args.root, args.db)
            if not (args.command == 'query' and args.json):
                _print_summary(summary, args.db)
        if args.command == 'query':
            result = query_case(args.db, args.case_id, suite=args.suite)
            if result is None:
                print(f'unknown case: {args.case_id}', file=sys.stderr)
                return 1
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                _print_case(result)
            return 0
        stats = database_stats(args.db)
        for key, value in sorted(stats['meta'].items()):
            print(f'meta {key}: {value}')
        for table, count in sorted(stats['counts'].items()):
            print(f'{table}: {count}')
        return 0
    except (ValueError, OSError, BadZipFile, sqlite3.DatabaseError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
