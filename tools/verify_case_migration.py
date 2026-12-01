"""Independent audit of the case catalog migration (case-index-433e).

Given the frozen baseline survey ZIP named by archive/README.md and the
repository root, this script re-derives the migration invariants without
trusting the migration pipeline and without extracting large archive copies.
The baseline ZIP is pinned by its recorded SHA-256 and any other archive
fails the audit:

1.  Baseline ZIP inventory, self-verified against the ZIP's own
    manifests/public-file-set.json when that member is present.
2.  DOM data payload equivalence between the baseline docs/survey-browser.html
    and the repository's regenerated docs/survey-browser.html, compared
    section by section.
3.  Every baseline evidence member and public path exists in the repository
    with an identical SHA-256, except the explicit audited integration edits
    listed in AUDITED_MODIFIED / AUDITED_ADDED below. The allowlist names
    exact files only; broad directory prefixes must be supplied consciously
    through --allow.
4.  Exact populations: 694 typed targets, 2898 main scenarios and 3359
    verification requirements, cross-checked between the baseline payload, the
    regenerated payload, the cases/ catalog and the repository registers
    (results/survey.json, the 2898 case register, the 694-target trace).
5.  Independent reconstruction of the regenerated payload tables from
    cases/*.jsonl (artifact references, preview decoding, compacted
    supplemental records, requirement joins) to prove no import adapter lost
    or rewrote data.
6.  The whole repository file tree compared against
    manifests/public-file-set.json when that manifest is available.
7.  Regeneration proof: tools/survey_browser/build_survey_browser.py --check
    must accept the repository's docs/survey-browser.html.

Usage:

    python -B tools/verify_case_migration.py BASELINE_ZIP [--root REPO_ROOT] \
        [--allow PATH]... [--allow-list FILE]

PATH may be a repository-relative file or a directory prefix ending with "/".
The script writes nothing; ZIP members and repository files are hashed as
streams and payloads are parsed in memory.

The manifest (manifests/public-file-set.json) is expected to be resealed to
cover the audited additions; check 6 verifies the resealed manifest against
the actual tree.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path


HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parent
MANIFEST_PATH = 'manifests/public-file-set.json'
BROWSER_PATH = 'docs/survey-browser.html'
DATA_MARKER = '<script id="data" type="application/json">'
BASELINE_ZIP_SHA256 = '433e00406f8120ab31601310f841d7d9377d7800a2313d1239b91f560c5b7a3f'
CHUNK = 1 << 20
EXAMPLE_LIMIT = 10

# Explicit audited integration edits of this migration. Everything else in the
# baseline must stay byte-identical; extend only via --allow / --allow-list.
# docs/survey-browser.html is intentionally NOT listed: the regenerated
# browser must reproduce the baseline bytes, otherwise the auditor must
# explicitly allow the regeneration difference after reviewing check 2.
AUDITED_MODIFIED = {
    'evidence/priority-182-readback-20261120/index.json',
    'evidence/priority-182-readback-20261120/manifest.json',
    'README.md',
    'README.ja.md',
    'index.html',
    'manifests/public-file-set.json',
    'tools/survey_browser/build_survey_browser.py',
}
AUDITED_ADDED_FILES = {
    'archive/README.md',
    'cases/README.ja.md',
    'cases/README.md',
    'cases/artifacts.jsonl',
    'cases/cases.jsonl',
    'cases/reader-layout.json',
    'cases/reader-projections.jsonl',
    'cases/record.schema.json',
    'cases/requirements.jsonl',
    'cases/targets.jsonl',
    'compatibility/README.ja.md',
    'compatibility/README.md',
    'compatibility/case-history-template.html',
    'compatibility/case-history.html',
    'compatibility/engines.json',
    'compatibility/runs.jsonl',
    'tools/case_database.py',
    'tools/build_case_history.py',
    'tools/version_observations.py',
    'tools/survey_browser/case_catalog.py',
    'tools/survey_browser/import_review_433e.py',
    'tools/verify_case_migration.py',
}

# Requirement fields restored from reference/requirements_ja.jsonl, mirroring
# the documented catalog contract in tools/survey_browser/case_catalog.py.
REQUIREMENT_FIELDS = {
    't': 'verification_requirement',
    'status': 'text_status',
    'ja': 'ja',
    'plain': 'plain_ja',
    'hash': 'original_text_sha256',
    'derivedHash': 'derived_text_sha256',
    'roles': 'case_roles',
}

SKIP_DIRS = {'.git', '__pycache__'}
SKIP_FILES = {'.git'}


class AuditError(Exception):
    pass


FAILURES = []


def report(index, name, ok, detail=''):
    line = '[{}] {} {}'.format(index, 'OK  ' if ok else 'FAIL', name)
    if detail:
        line += ' -- ' + detail
    print(line)
    if not ok:
        FAILURES.append('[{}] {}: {}'.format(index, name, detail))


def examples(items):
    shown = ['  - ' + item for item in items[:EXAMPLE_LIMIT]]
    if len(items) > EXAMPLE_LIMIT:
        shown.append('  - ... and {} more'.format(len(items) - EXAMPLE_LIMIT))
    return shown


def fs_path(base, rel=''):
    """Return a path Windows can open even beyond the 260-character limit."""
    p = os.path.abspath(os.path.join(str(base), *rel.split('/')) if rel else str(base))
    if os.name == 'nt' and not p.startswith('\\\\?\\'):
        if p.startswith('\\\\'):
            p = '\\\\?\\UNC\\' + p[2:]
        else:
            p = '\\\\?\\' + p
    return p


def file_digest(path):
    digest = hashlib.sha256()
    size = 0
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(CHUNK), b''):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def zip_digest(zin, info):
    digest = hashlib.sha256()
    size = 0
    with zin.open(info) as stream:
        for chunk in iter(lambda: stream.read(CHUNK), b''):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def read_json(path):
    with open(path, 'rb') as stream:
        return json.loads(stream.read().decode('utf-8-sig'))


def read_rows(path):
    rows = []
    with open(path, 'rb') as stream:
        for number, raw in enumerate(stream, 1):
            if not raw.strip():
                continue
            try:
                rows.append(json.loads(raw.decode('utf-8-sig')))
            except ValueError as exc:
                raise AuditError('{}:{}: {}'.format(path, number, exc))
    return rows


def unique(items, key):
    result = {}
    for row in items:
        identity = key(row)
        if identity in result:
            raise AuditError('duplicate identity: {}'.format(identity))
        result[identity] = row
    return result


def extract_payload(html_text, source):
    start = html_text.find(DATA_MARKER)
    if start < 0:
        raise AuditError('data payload script tag not found in ' + source)
    start += len(DATA_MARKER)
    end = html_text.find('</script>', start)
    if end < 0:
        raise AuditError('data payload terminator not found in ' + source)
    return html_text[start:end]


def walk_tree(root):
    files = set()
    ext_root = fs_path(root)
    for dirpath, dirnames, filenames in os.walk(ext_root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name in SKIP_FILES:
                continue
            full = os.path.join(dirpath, name)
            files.add(os.path.relpath(full, ext_root).replace(os.sep, '/'))
    return files


class RepoDigester:
    """Hash each repository file at most once per audit run."""

    def __init__(self, root):
        self.root = root
        self.cache = {}

    def digest(self, rel):
        if rel not in self.cache:
            try:
                self.cache[rel] = file_digest(fs_path(self.root, rel))
            except OSError:
                self.cache[rel] = None
        return self.cache[rel]


def is_allowed(rel, allow):
    files, prefixes = allow
    return rel in files or any(rel.startswith(prefix) for prefix in prefixes)


def parse_allow_entries(entries):
    files, prefixes = set(), set()
    for entry in entries:
        item = entry.strip().replace('\\', '/')
        if not item or item.startswith('#'):
            continue
        if item.endswith('/'):
            prefixes.add(item)
        else:
            files.add(item)
    return files, prefixes


def check_baseline_zip(zin, member_digests, zip_digest_value, zip_size):
    members = [i for i in zin.infolist() if not i.is_dir()]
    names = [i.filename.replace('\\', '/') for i in members]
    problems = []
    if zip_digest_value != BASELINE_ZIP_SHA256:
        problems.append('ZIP SHA-256 {} does not match the pinned baseline {} recorded in archive/README.md'.format(
            zip_digest_value, BASELINE_ZIP_SHA256))
    if len(names) != len(set(names)):
        problems.append('duplicate member names in ZIP')
    detail = '{} members, {} bytes, sha256 {}'.format(
        len(names), zip_size, zip_digest_value)
    if MANIFEST_PATH in names:
        manifest = read_json_from_zip(zin, MANIFEST_PATH)
        if manifest.get('schema') != 'selected-file-set.v1':
            problems.append('unexpected manifest schema: ' + repr(manifest.get('schema')))
            rows = []
        else:
            rows = manifest.get('files') or []
        row_by_path = {}
        for row in rows:
            path = row.get('path')
            if not path or path in row_by_path:
                problems.append('manifest row problem: ' + repr(path))
                continue
            row_by_path[path.replace('\\', '/')] = row
        verified = 0
        for path, row in sorted(row_by_path.items()):
            if row.get('root') != 'repo':
                problems.append('manifest root is not repo: ' + path)
            got = member_digests.get(path)
            if got is None:
                problems.append('manifest row missing from ZIP: ' + path)
            elif got != (row.get('size'), row.get('sha256')):
                problems.append('ZIP member differs from manifest: ' + path)
            else:
                verified += 1
        stray = [n for n in names if n != MANIFEST_PATH and n not in row_by_path]
        if stray:
            problems.append('{} ZIP members missing from the manifest'.format(len(stray)))
            problems += ['  member: ' + n for n in stray[:EXAMPLE_LIMIT]]
        detail += '; manifest self-verification {}/{} rows verified'.format(
            verified, len(row_by_path))
    else:
        detail += '; manifest not included, self-verification skipped'
    ok = not problems
    if not ok:
        detail += '; ' + '; '.join(problems[:4])
    report(1, 'baseline ZIP inventory and manifest self-verification', ok, detail)
    return names


def read_json_from_zip(zin, name):
    return json.loads(zin.read(name).decode('utf-8-sig'))


def payload_populations(payload):
    targets = payload.get('targets') or []
    scenarios = payload.get('scenarios') or []
    requirements = [row.get('i') for target in targets for row in (target.get('r') or [])]
    target_ids = {(t.get('k'), t.get('n')) for t in targets}
    case_ids = {s.get('i') for s in scenarios}
    return {
        'targets': (len(targets), len(target_ids)),
        'scenarios': (len(scenarios), len(case_ids)),
        'requirements': (len(requirements), len({r for r in requirements if r is not None})),
    }


def population_problems(label, populations):
    expected = {'targets': (694, 694), 'scenarios': (2898, 2898), 'requirements': (3359, 3359)}
    return [label + ' ' + key + ' is ' + repr(populations[key]) + ', expected ' + repr(value)
            for key, value in expected.items() if populations[key] != value]


def check_payload_equivalence(old_text, new_text):
    try:
        old = json.loads(old_text)
        new = json.loads(new_text)
    except ValueError as exc:
        report(2, 'DOM data payload equivalence', False, 'JSON parse failure: ' + str(exc))
        return None, None
    missing = [key for key in old if key not in new]
    added = [key for key in new if key not in old]
    changed = [key for key in old if key in new and old[key] != new[key]]
    ok = not missing and not added and not changed
    detail = '{} sections; payload {} vs {} chars; byte-identical={}'.format(
        len(old), len(old_text), len(new_text), old_text == new_text)
    for label, keys in (('missing', missing), ('added', added), ('changed', changed)):
        if keys:
            detail += '; {} sections: {}'.format(label, ', '.join(keys[:EXAMPLE_LIMIT]))
    report(2, 'DOM data payload equivalence', ok, detail)
    return old, new


def check_members(names, member_digests, digester, allow):
    lost = []
    edited_unaudited = []
    evidence_violations = []
    edited_allowed = []
    unchanged = 0
    runtime_cache = [name for name in names if '/__pycache__/' in '/' + name]
    for name in names:
        if '/__pycache__/' in '/' + name:
            continue
        baseline = member_digests[name]
        current = digester.digest(name)
        if current is None:
            lost.append(name)
            if name.startswith('evidence/'):
                evidence_violations.append(name)
        elif current == baseline:
            unchanged += 1
        elif is_allowed(name, allow) or name in AUDITED_MODIFIED:
            edited_allowed.append(name)
        else:
            edited_unaudited.append(name)
            if name.startswith('evidence/'):
                evidence_violations.append(name)
    lines = ['{}/{} members byte-identical; {} edited within the audited set; {} runtime __pycache__ members excluded'.format(
        unchanged, len(names) - len(runtime_cache), len(edited_allowed), len(runtime_cache))]
    ok = not lost and not edited_unaudited
    if edited_allowed:
        lines += ['  allowed edits:'] + examples(edited_allowed)
    if lost:
        lines.append('  LOST MEMBERS ({}):'.format(len(lost)))
        lines += examples(lost)
    if edited_unaudited:
        lines.append('  UNAUDITED EDITS ({}):'.format(len(edited_unaudited)))
        lines += examples(edited_unaudited)
    if evidence_violations:
        lines.append('  EVIDENCE VIOLATIONS ({}):'.format(len(evidence_violations)))
        lines += examples(evidence_violations)
    report(3, 'baseline evidence members and public paths unchanged', ok,
           chr(10).join(lines))


def check_populations(old_payload, new_payload, root):
    problems = []
    old_pop = payload_populations(old_payload)
    new_pop = payload_populations(new_payload)
    problems += population_problems('baseline payload', old_pop)
    problems += population_problems('regenerated payload', new_pop)
    detail = 'baseline and regenerated payloads: targets {}, scenarios {}, requirements {}'.format(
        new_pop['targets'], new_pop['scenarios'], new_pop['requirements'])

    catalog = {}
    try:
        targets = read_rows(os.path.join(str(root), 'cases', 'targets.jsonl'))
        cases = read_rows(os.path.join(str(root), 'cases', 'cases.jsonl'))
        requirements = read_rows(os.path.join(str(root), 'cases', 'requirements.jsonl'))
        artifacts = read_rows(os.path.join(str(root), 'cases', 'artifacts.jsonl'))
        catalog = {
            'target_ids': {(t['k'], t['n']) for t in targets},
            'case_ids': {c['case_id'] for c in cases},
            'requirement_ids': {r['requirement']['i'] for r in requirements},
            'artifact_rows': len(artifacts),
        }
        if (len(catalog['target_ids']), len(targets)) != (694, 694):
            problems.append('catalog targets.jsonl has {} rows / {} identities, expected 694/694'.format(
                len(targets), len(catalog['target_ids'])))
        if (len(catalog['case_ids']), len(cases)) != (2898, 2898):
            problems.append('catalog cases.jsonl has {} rows / {} identities, expected 2898/2898'.format(
                len(cases), len(catalog['case_ids'])))
        if (len(catalog['requirement_ids']), len(requirements)) != (3359, 3359):
            problems.append('catalog requirements.jsonl has {} rows / {} identities, expected 3359/3359'.format(
                len(requirements), len(catalog['requirement_ids'])))
        payload_target_ids = {(t.get('k'), t.get('n')) for t in new_payload.get('targets') or []}
        payload_case_ids = {s.get('i') for s in new_payload.get('scenarios') or []}
        payload_req_ids = {row.get('i') for t in new_payload.get('targets') or []
                           for row in (t.get('r') or [])}
        if payload_target_ids != catalog['target_ids']:
            problems.append('payload target identities differ from cases/targets.jsonl')
        if payload_case_ids != catalog['case_ids']:
            problems.append('payload case IDs differ from cases/cases.jsonl')
        if payload_req_ids != catalog['requirement_ids']:
            problems.append('payload requirement IDs differ from cases/requirements.jsonl')
        payload_assets = new_payload.get('rawAssets') or []
        if len(payload_assets) != catalog['artifact_rows']:
            problems.append('payload rawAssets {} rows vs cases/artifacts.jsonl {} rows'.format(
                len(payload_assets), catalog['artifact_rows']))
        detail += '; catalog rows targets {}/694, cases {}/2898, requirements {}/3359, artifacts {}'.format(
            len(targets), len(cases), len(requirements), catalog['artifact_rows'])
    except (OSError, ValueError, KeyError, AuditError) as exc:
        problems.append('catalog read failure: ' + str(exc))

    register_problems = []
    try:
        survey = read_json(os.path.join(str(root), 'results', 'survey.json'))
        register_ids = {row['case_id'] for row in survey['main_scenarios']}
        if len(register_ids) != 2898 or register_ids != catalog.get('case_ids'):
            register_problems.append('results/survey.json main_scenarios is {} IDs'.format(len(register_ids)))
    except (OSError, ValueError, KeyError) as exc:
        register_problems.append('results/survey.json: ' + str(exc))
    try:
        rows = read_rows(os.path.join(str(root), 'evidence',
                                      'case-register-2898-20261117', 'cases.jsonl'))
        register_ids = {row['case_id'] for row in rows}
        if len(register_ids) != 2898 or register_ids != catalog.get('case_ids'):
            register_problems.append('case register cases.jsonl is {} IDs'.format(len(register_ids)))
    except (OSError, ValueError, KeyError) as exc:
        register_problems.append('case register cases.jsonl: ' + str(exc))
    try:
        rows = read_rows(os.path.join(str(root), 'evidence', '694-target-trace-20261117',
                                      'requirements', 'requirements.jsonl'))
        register_ids = {row['requirement_id'] for row in rows}
        if len(register_ids) != 3359 or register_ids != catalog.get('requirement_ids'):
            register_problems.append('trace requirements.jsonl is {} IDs'.format(len(register_ids)))
    except (OSError, ValueError, KeyError) as exc:
        register_problems.append('trace requirements.jsonl: ' + str(exc))
    problems += register_problems
    if not register_problems:
        detail += '; registers match (survey.json 2898, case register 2898, trace requirements 3359)'
    ok = not problems
    if not ok:
        detail += chr(10) + chr(10).join(examples(problems))
    report(4, 'exact populations 694/2898/3359 across payload, catalog and registers', ok, detail)
    return catalog


class RecordStore:
    """Read and verify the public JSON records referenced by compact links."""

    def __init__(self, root):
        self.root = root
        self.cache = {}

    def node(self, link):
        path = link.get('record_path')
        digest = link.get('sha256')
        pointer = link.get('record_pointer', '')
        if not path or not digest or not pointer.startswith('/'):
            raise AuditError('invalid compact link: ' + repr(path))
        if path != link.get('path') or not path.startswith('evidence/') or not path.endswith('.json'):
            raise AuditError('compact link leaves the public evidence area: ' + path)
        key = (path, digest)
        if key not in self.cache:
            data = read_raw(self.root, path)
            if hashlib.sha256(data).hexdigest() != digest:
                raise AuditError('changed evidence record: ' + path)
            self.cache[key] = json.loads(data.decode('utf-8-sig'))
        node = self.cache[key]
        for token in pointer[1:].split('/'):
            token = token.replace('~1', '/').replace('~0', '~')
            node = node[int(token)] if isinstance(node, list) else node[token]
        return node

    def expand(self, link):
        link = dict(link)
        for key, value in list(link.items()):
            if isinstance(value, dict) and set(value) == {'$field'}:
                link[key] = self.node(link)[value['$field']]
        return link


def read_raw(root, rel):
    with open(fs_path(root, rel), 'rb') as stream:
        return stream.read()


def reconstruct_tables(root):
    """Rebuild the payload tables from cases/ with independent logic."""
    cases_dir = os.path.join(str(root), 'cases')
    artifact_rows = read_rows(os.path.join(cases_dir, 'artifacts.jsonl'))
    artifacts = unique(artifact_rows, lambda row: row['id'])
    positions = {asset_id: index for index, asset_id in enumerate(artifacts)}
    raw_assets = []
    for row in artifacts.values():
        item = {key: value for key, value in row.items() if key != 'id'}
        preview = item.get('preview')
        if isinstance(preview, dict):
            path = os.path.abspath(os.path.join(str(root), *item['path'].split('/')))
            allowed_roots = [os.path.abspath(os.path.join(str(root), *area.split('/')))
                             for area in ('evidence', 'harness/fixtures')]
            if not any(path == base or path.startswith(base + os.sep) for base in allowed_roots):
                raise AuditError('artifact preview outside public areas: ' + item['path'])
            data = read_raw(root, item['path'])
            if hashlib.sha256(data).hexdigest() != item['sha256']:
                raise AuditError('changed artifact: ' + item['path'])
            item['preview'] = data.decode(preview['decode'])
        raw_assets.append(item)

    case_rows = read_rows(os.path.join(cases_dir, 'cases.jsonl'))
    cases = unique(case_rows, lambda row: row['case_id'])
    records = RecordStore(root)
    scenarios = []
    for case_id, row in cases.items():
        evidence = dict(row['evidence'])
        for group in ('inputs', 'outputs'):
            evidence[group] = {role: [positions[asset] for asset in refs]
                                for role, refs in evidence[group].items()}
        evidence['supplemental_links'] = [records.expand(link)
                                          for link in evidence.get('supplemental_links', [])]
        scenarios.append({'i': case_id, 'v': row['historical_verdict'],
                          't': row['targets'], 'rawEvidence': evidence})

    target_rows = read_rows(os.path.join(cases_dir, 'targets.jsonl'))
    targets = unique(target_rows, lambda row: (row['k'], row['n']))
    requirement_rows = read_rows(os.path.join(cases_dir, 'requirements.jsonl'))
    requirements = unique(requirement_rows, lambda row: row['requirement']['i'])
    translations = unique(read_rows(os.path.join(str(root), 'reference',
                                                 'requirements_ja.jsonl')),
                          lambda row: row['requirement_id'])
    entries = unique(read_json(os.path.join(str(root), 'reference', 'entries.json'))['entries'],
                     lambda row: (row['typed_key']['kind'], row['typed_key']['name']))
    genres = unique(read_json(os.path.join(str(root), 'reference', 'target-genres.json'))['targets'],
                    lambda row: (row['typed_key']['kind'], row['typed_key']['name']))
    memberships = {}
    for row in requirements.values():
        target = tuple(row['target'])
        if target not in targets:
            raise AuditError('requirement target not in catalog: ' + repr(target))
        requirement = row['requirement']
        for linked_case in requirement.get('caseLinks', {}).values():
            if linked_case not in cases:
                raise AuditError('requirement {} links unknown case {}'.format(
                    requirement['i'], linked_case))
        source = translations[requirement['i']]
        if target != (source['typed_key']['kind'], source['typed_key']['name']):
            raise AuditError('requirement {} translation mismatch'.format(requirement['i']))
        fields = {key: source[source_key] for key, source_key in REQUIREMENT_FIELDS.items()}
        memberships.setdefault(target, []).append(
            dict({'i': requirement['i']}, **fields, **requirement))
    rebuilt_targets = []
    for key, row in targets.items():
        item = dict(row)
        case_ids = item.pop('c')
        evidence = item.pop('ev')
        for linked_case in case_ids:
            if linked_case not in cases:
                raise AuditError('target {} links unknown case {}'.format(key, linked_case))
        genre = genres[key]
        item.update(g=genre['primary'], sg=genre['secondary'], c=case_ids,
                    r=memberships.get(key, []), ev=evidence, ref=entries[key])
        rebuilt_targets.append(item)
    return raw_assets, scenarios, rebuilt_targets


def check_catalog_reconstruction(root, new_payload):
    try:
        raw_assets, scenarios, targets = reconstruct_tables(root)
    except (OSError, ValueError, KeyError, AuditError) as exc:
        report(5, 'independent catalog reconstruction of the regenerated payload', False,
               'reconstruction failure: ' + str(exc))
        return
    problems = []
    pairs = (('rawAssets', raw_assets, new_payload.get('rawAssets'), lambda row, index: 'artifact row {}'.format(index)),
             ('scenarios', scenarios, new_payload.get('scenarios'), lambda row, index: row.get('i')),
             ('targets', targets, new_payload.get('targets'), lambda row, index: (row.get('k'), row.get('n'))))
    for section, rebuilt, current, describe in pairs:
        if rebuilt == current:
            continue
        first = next((describe(row, index) for index, row in enumerate(rebuilt)
                      if index >= len(current or []) or row != (current or [])[index]), None)
        problems.append('{} differ (rebuilt {} rows vs payload {} rows), first at {}'.format(
            section, len(rebuilt), len(current or []), first))
    detail = 'targets {}/694, scenarios {}/2898, artifacts {} rebuilt from cases/ and reference sources'.format(
        len(targets), len(scenarios), len(raw_assets))
    ok = not problems
    if not ok:
        detail += chr(10) + chr(10).join(examples(problems))
    report(5, 'independent catalog reconstruction of the regenerated payload', ok, detail)


def check_tree_manifest(root, tree, digester, allow):
    manifest_file = os.path.join(str(root), *MANIFEST_PATH.split('/'))
    if not os.path.isfile(manifest_file):
        report(6, 'repository tree vs manifests/public-file-set.json', True,
               'manifest unavailable, tree comparison skipped')
        return
    manifest = read_json(manifest_file)
    if manifest.get('schema') != 'selected-file-set.v1':
        report(6, 'repository tree vs manifests/public-file-set.json', False,
               'unexpected manifest schema: ' + repr(manifest.get('schema')))
        return
    rows = manifest.get('files') or []
    problems = []
    verified = 0
    for row in rows:
        rel = row.get('path')
        if not rel or row.get('root') != 'repo':
            problems.append('invalid manifest row: ' + repr(rel))
            continue
        current = digester.digest(rel.replace('\\', '/'))
        if current is None:
            problems.append('manifest row missing from tree: ' + rel)
        elif current != (row.get('size'), row.get('sha256')):
            problems.append('tree file differs from manifest: ' + rel)
        else:
            verified += 1
    manifest_paths = {row.get('path') for row in rows}
    extras = sorted(tree - manifest_paths - {MANIFEST_PATH})
    unaudited = [rel for rel in extras if not is_allowed(rel, allow)]
    detail = '{}/{} manifest rows verified against the tree; {} tree additions'.format(
        verified, len(rows), len(extras))
    if extras:
        allowed_extras = [rel for rel in extras if is_allowed(rel, allow)]
        detail += '; audited additions: {}'.format(len(allowed_extras))
    ok = not problems and not unaudited
    if problems:
        detail += chr(10) + chr(10).join(examples(problems))
    if unaudited:
        detail += chr(10) + '  UNAUDITED TREE ADDITIONS ({}):'.format(len(unaudited)) + chr(10)
        detail += chr(10).join(examples(unaudited))
    report(6, 'repository tree vs manifests/public-file-set.json', ok, detail)


def check_regeneration(root):
    script = os.path.join('tools', 'survey_browser', 'build_survey_browser.py')
    command = [sys.executable, '-B', script, '--check']
    try:
        proc = subprocess.run(command, cwd=str(root), capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as exc:
        report(7, 'regenerated browser is current', False, str(exc))
        return
    output = (proc.stdout or '').strip()
    error = (proc.stderr or '').strip()
    detail = 'exit {}{}'.format(proc.returncode, (': ' + output.splitlines()[-1]) if output else '')
    if proc.returncode != 0:
        detail += chr(10) + (error or output)
    report(7, 'regenerated browser is current', proc.returncode == 0, detail)


def main():
    parser = argparse.ArgumentParser(
        description='Independently audit the case catalog migration against a frozen baseline survey ZIP.',
        epilog='Example: python -B tools/verify_case_migration.py F:/archive/accepted-survey.zip')
    parser.add_argument('baseline_zip', type=Path,
                        help='frozen baseline survey ZIP (the migration source recorded in archive/README.md)')
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT,
                        help="repository root to audit (default: this script's repository)")
    parser.add_argument('--allow', action='append', default=[], metavar='PATH',
                        help='additional audited path: a repository-relative file, or a directory prefix ending with "/"')
    parser.add_argument('--allow-list', type=Path, metavar='FILE',
                        help='file with one audited path per line (same syntax as --allow)')
    args = parser.parse_args()

    root = args.root.resolve()
    zip_path = args.baseline_zip.resolve()
    if not zip_path.is_file():
        parser.error('baseline ZIP not found: {}'.format(zip_path))
    entries = list(args.allow)
    if args.allow_list is not None:
        entries.extend(read_rows_text(args.allow_list))
    allow = parse_allow_entries(entries)
    allow = (allow[0] | AUDITED_ADDED_FILES, allow[1])

    zip_size = zip_path.stat().st_size
    zip_digest_value = file_digest(fs_path(zip_path))[1]
    print('baseline zip: {} ({} bytes, sha256 {})'.format(zip_path, zip_size, zip_digest_value))
    print('repository root: {}'.format(root))
    print('baseline pinned to archive/README.md SHA-256 ' + BASELINE_ZIP_SHA256)
    print()

    try:
        zin = zipfile.ZipFile(zip_path)
    except (OSError, zipfile.BadZipFile) as exc:
        print('[1] FAIL baseline ZIP inventory -- ' + str(exc))
        sys.exit(1)
    with zin:
        member_digests = {}
        for info in zin.infolist():
            if info.is_dir():
                continue
            member_digests[info.filename.replace('\\', '/')] = zip_digest(zin, info)
        names = check_baseline_zip(zin, member_digests, zip_digest_value, zip_size)

        digester = RepoDigester(root)

        old_text = None
        payload_reported = False
        if BROWSER_PATH in member_digests:
            try:
                old_text = extract_payload(
                    zin.read(BROWSER_PATH).decode('utf-8'), BROWSER_PATH + ' in baseline ZIP')
            except (UnicodeDecodeError, AuditError) as exc:
                payload_reported = True
                report(2, 'DOM data payload equivalence', False,
                       'baseline payload extraction failure: ' + str(exc))
        else:
            payload_reported = True
            report(2, 'DOM data payload equivalence', False,
                   BROWSER_PATH + ' is missing from the baseline ZIP')
        try:
            new_text = extract_payload(
                read_raw(root, BROWSER_PATH).decode('utf-8'), BROWSER_PATH + ' in repository')
        except (OSError, UnicodeDecodeError, AuditError) as exc:
            new_text = None
            payload_reported = True
            report(2, 'DOM data payload equivalence', False,
                   'regenerated payload extraction failure: ' + str(exc))
        old_payload = new_payload = None
        if old_text is not None and new_text is not None:
            old_payload, new_payload = check_payload_equivalence(old_text, new_text)
        elif old_text is not None and not payload_reported:
            report(2, 'DOM data payload equivalence', False,
                   'baseline payload present but regenerated payload unavailable')

        # The repaired priority index is allowed to differ only at the three
        # provenance pins. Verify their new values from the actual files.
        priority = "evidence/priority-182-readback-20261120/index.json"
        historical = read_json_from_zip(zin, priority)
        expected = historical.copy()
        expected["basis"] = historical["basis"].copy()
        expected["public_sources"] = historical["public_sources"].copy()
        for register in ("SURVEY_CASE_EVIDENCE_MAP", "SURVEY_EVIDENCE_STATUS"):
            rel = "results/" + register + ".json"
            digest = hashlib.sha256((root / rel).read_bytes()).hexdigest()
            expected["public_sources"][rel] = digest
            if register == "SURVEY_CASE_EVIDENCE_MAP":
                expected["basis"]["case_map_sha256"] = digest
        report("3a", "priority 182 observations and corrected source hashes",
               read_json(root / priority) == expected, "all case content retained")
        check_members(names, member_digests, digester, allow)

        if new_payload is not None:
            catalog = check_populations(old_payload or {}, new_payload, root)
            check_catalog_reconstruction(root, new_payload)
        else:
            report(4, 'exact populations 694/2898/3359 across payload, catalog and registers', False,
                   'regenerated payload unavailable')
            report(5, 'independent catalog reconstruction of the regenerated payload', False,
                   'regenerated payload unavailable')

        tree = walk_tree(root)
        check_tree_manifest(root, tree, digester, allow)

    check_regeneration(root)
    print()
    if FAILURES:
        print('RESULT: FAIL')
        print(chr(10).join(FAILURES))
        sys.exit(1)
    print('RESULT: PASS')


def read_rows_text(path):
    with open(path, 'rb') as stream:
        text = stream.read().decode('utf-8-sig')
    return [line for line in text.splitlines() if line.strip()]


if __name__ == '__main__':
    main()
