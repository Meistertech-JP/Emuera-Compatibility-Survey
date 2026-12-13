"""Generate the offline bilingual case-history viewer compatibility/case-history.html.

The viewer is built from two required sources:
* tools/survey_browser/case_catalog.load(root) -- the canonical case catalog with
  all case IDs, historical verdicts, typed targets, archived evidence links,
  frozen observations, recovery records and historical scopes.
* tools/version_observations.iter_runs(root) -- per-version observed values,
  limits and evidence links. The module, its compatibility/runs.jsonl index and
  every recorded pointer must resolve, otherwise the build fails; this page is
  never produced without version observations.

Raw evidence streams are never embedded. Every stream is linked through its
repository-relative path and SHA-256, and long text values are capped so the
page stays bounded next to the full survey browser.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parent
TEMPLATE_PATH = 'compatibility/case-history-template.html'
OUTPUT_PATH = 'compatibility/case-history.html'
MAX_TEXT = 1024
TRUNCATION = ' …[truncated in case history]'

# Keys of one compatibility/runs.jsonl row, used when the module is imported.
RUN_ROW_KEYS = (
    'row_schema', 'row_id', 'case_id', 'collection', 'side',
    'recorded_as', 'engine', 'engine_kind', 'engine_sha256', 'engine_label',
    'evidence_path', 'source_pointer', 'original_paths', 'pointers',
    'scope', 'historical_verdict', 'details',
)


def read(path):
    return path.read_text(encoding='utf-8-sig')


def cap_text(value, limit):
    return value if len(value) <= limit else value[:limit] + TRUNCATION


def cap_value(value, limit):
    if isinstance(value, str):
        return cap_text(value, limit)
    if isinstance(value, list):
        return [cap_value(item, limit) for item in value]
    if isinstance(value, dict):
        return {key: cap_value(item, limit) for key, item in value.items()}
    return value


class Strings:
    """Intern repeated strings so the embedded payload stays bounded."""

    def __init__(self):
        self.table = []
        self.index = {}

    def __call__(self, value):
        if value is None:
            return -1
        if value not in self.index:
            self.index[value] = len(self.table)
            self.table.append(value)
        return self.index[value]


def import_version_observations():
    sys.path.insert(0, str(HERE))
    try:
        import version_observations
    except ImportError as exc:
        raise RuntimeError(
            'tools/version_observations.py is required to build the case history '
            'and could not be imported') from exc
    return version_observations


def normalize_run(row, position, keys, limit):
    """Project one iter_runs row verbatim; only long text is capped."""
    if not isinstance(row, dict):
        raise ValueError(f'iter_runs row {position} is not an object')
    missing = [key for key in keys if key not in row]
    if missing:
        raise ValueError(f'iter_runs row {position} lacks keys: {", ".join(missing)}')
    scope = row['scope']
    return {
        'row_id': row['row_id'],
        'collection': row['collection'],
        'side': row['side'],
        'recorded_as': row['recorded_as'],
        'engine': row['engine'],
        'engine_kind': row['engine_kind'],
        'engine_sha256': row['engine_sha256'],
        'engine_label': row['engine_label'],
        'evidence_path': row['evidence_path'],
        'source_pointer': row['source_pointer'],
        'scope': cap_text(scope, limit) if isinstance(scope, str) else scope,
        'historical_verdict': row['historical_verdict'],
        'details': cap_value(row['details'], limit),
        'links': [{
            'path': pointer['path'],
            'role': pointer.get('role', ''),
            'sha256': pointer.get('sha256', ''),
            'bytes': pointer.get('bytes'),
            'json_pointer': pointer.get('json_pointer', ''),
        } for pointer in row['pointers']],
    }


LINK_KEYS = ('path', 'sha256', 'role', 'source', 'availability', 'collection',
             'record_path', 'record_pointer')


def compact_link(link, strings, limit):
    if not isinstance(link, dict):
        raise ValueError('supplemental link is not an object')
    preview = link.get('preview')
    extra = {}
    for key, value in link.items():
        if key in LINK_KEYS or key == 'preview':
            continue
        extra[key] = cap_value(value, limit)
    preview_index = -1
    if isinstance(preview, str):
        preview_index = strings(cap_text(preview, limit))
    elif preview is not None:
        extra['preview'] = cap_value(preview, limit)
    return [strings(link.get(key) or None) for key in LINK_KEYS] + [preview_index, extra]


def build_payload(root, limit, verify_hashes):
    observations = import_version_observations()
    # Missing index, unknown engines, dangling pointers or JSON pointers that
    # do not resolve fail the build here, before any HTML is produced.
    observations.validate(root, verify_hashes=verify_hashes)
    engines_doc, _engine_table = observations.load_engines(root)
    row_keys = tuple(getattr(observations, 'ROW_KEYS', RUN_ROW_KEYS))
    runs_iter = observations.iter_runs(root)

    sys.path.insert(0, str(HERE / 'survey_browser'))
    from case_catalog import load
    catalog = load(root)
    strings = Strings()
    scenarios = catalog['scenarios']
    verdict_counts = {}
    for scenario in scenarios:
        verdict_counts[scenario['v']] = verdict_counts.get(scenario['v'], 0) + 1
    used = set()
    for scenario in scenarios:
        evidence = scenario['rawEvidence']
        for group in ('inputs', 'outputs'):
            for ids in evidence[group].values():
                used.update(ids)
    raw_assets = catalog['rawAssets']
    remap = {}
    assets = []
    for position in sorted(used):
        asset = raw_assets[position]
        remap[position] = len(assets)
        assets.append([strings(asset['path']), strings(asset['sha256']),
                       strings(asset.get('role', '')), strings(asset.get('assignment', '')),
                       strings(asset.get('source', ''))])
    cases = []
    for scenario in scenarios:
        evidence = scenario['rawEvidence']
        inputs = {role: [remap[asset] for asset in ids]
                  for role, ids in evidence['inputs'].items()}
        outputs = [[strings(engine), [remap[asset] for asset in ids]]
                   for engine, ids in evidence['outputs'].items()]
        links = [compact_link(link, strings, limit)
                 for link in evidence.get('supplemental_links', [])]
        readback = evidence.get('frozen_array_readback')
        cases.append([
            scenario['i'], strings(scenario['v']),
            [[strings(target['kind']), strings(target['name'])] for target in scenario['t']],
            inputs, outputs, links,
            cap_value(readback, limit) if readback is not None else None,
        ])
    case_ids = {scenario['i'] for scenario in scenarios}
    frozen = {}
    for record in catalog.get('frozenResults', {}).get('records', []):
        if record['id'] not in case_ids:
            continue
        frozen[record['id']] = {
            'v': record.get('verdict', ''),
            'observation': cap_value(record.get('observation', {}), limit),
            'registry': record.get('registry_sha256', ''),
            'limits': cap_value(record.get('limits', ''), limit),
            'excerpts': cap_value(record.get('excerpts', []), limit),
            'followup': cap_value(record.get('followup'), limit),
        }
    recovery = {}
    for record in catalog.get('recovery', []):
        recovery.setdefault(record['id'], []).append({
            'type': record.get('type', ''),
            'v': record.get('v', ''),
            'fields': cap_value(record.get('fields', {}), limit),
            'roles': cap_value(record.get('roles', []), limit),
            'limitations': cap_value(record.get('limitations', []), limit),
        })
    scopes = {case_id: text for case_id, text in
              catalog.get('historicalObservationScopes', {}).items() if case_id in case_ids}
    related = [{
        'source': group['source'],
        'sha256': group.get('source_sha256', ''),
        'cases': list(dict.fromkeys([owner, *(case_id for case_id in group.get('cases', []) if case_id in case_ids)])),
        'ja': cap_text(group.get('ja', ''), limit),
        'en': cap_text(group.get('en', ''), limit),
    } for owner, group in catalog.get('relatedCaseObservations', {}).items()]
    runs = {}
    collection_counts = {}
    engine_counts = {}
    recorded_counts = {}
    for position, row in enumerate(runs_iter):
        run = normalize_run(row, position, row_keys, limit)
        case_id = row['case_id']
        if case_id not in case_ids:
            raise ValueError(
                f'iter_runs row {run["row_id"]} references case {case_id!r} '
                'which is not in the case catalog')
        runs.setdefault(case_id, []).append(run)
        collection_counts[run['collection']] = collection_counts.get(run['collection'], 0) + 1
        engine_counts[run['engine']] = engine_counts.get(run['engine'], 0) + 1
        recorded_counts[run['recorded_as']] = recorded_counts.get(run['recorded_as'], 0) + 1
    engines = [{
        'engine': engine['engine'],
        'kind': engine.get('kind', ''),
        'builds': cap_value(engine.get('builds', []), limit),
    } for engine in engines_doc.get('engines', [])]
    payload = {
        'schema': 'case-history.v1',
        'meta': {
            'counts': {
                'cases': len(cases),
                'verdicts': verdict_counts,
                'frozen': len(frozen),
                'recovery': sum(len(items) for items in recovery.values()),
                'scopes': len(scopes),
                'related': len(related),
                'runs': {
                    'rows': sum(collection_counts.values()),
                    'cases': len(runs),
                    'collections': collection_counts,
                    'engines': engine_counts,
                    'recorded_as': recorded_counts,
                },
            },
            'caps': {'text': limit},
            'sources': {
                'catalog': 'tools/survey_browser/case_catalog.load',
                'version_observations': 'tools/version_observations.iter_runs',
            },
            'engines': engines,
            'engines_purpose': cap_text(engines_doc.get('purpose', ''), limit),
        },
        'str': strings.table,
        'assets': assets,
        'cases': cases,
        'scopes': scopes,
        'related': related,
        'frozen': frozen,
        'recovery': recovery,
        'runs': runs,
    }
    if 'registeredCases' in catalog:
        payload['registeredCases'] = catalog['registeredCases']
    payload['acceptedStopBoundaries'] = catalog.get('acceptedStopBoundaries', {})
    return payload


def build(root, limit, verify_hashes):
    from release_history import INVENTORY_INDEX

    template = read(root / TEMPLATE_PATH)
    index = json.loads((root / INVENTORY_INDEX).read_bytes()) if (root / INVENTORY_INDEX).is_file() else {}
    release_entry = ('<p><a href="release-history.html">Survey 1.3.0 · 製品の版別履歴 / Product release history</a></p>'
                     if index.get('release_histories') else '')
    template = template.replace('<!-- PRODUCT RELEASE HISTORY -->\n', release_entry + '\n' if release_entry else '', 1)
    payload = build_payload(root, limit, verify_hashes)
    encoded = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    renderer = (HERE / 'survey_browser/registered-observations.js').read_text(encoding='utf-8')
    return template.replace('/* REGISTERED_OBSERVATIONS */', renderer, 1).replace('__DATA__', encoded, 1).encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    parser.add_argument('--out', type=Path, default=None,
                        help='output path (default: ROOT/' + OUTPUT_PATH + ')')
    parser.add_argument('--check', action='store_true',
                        help='verify the existing output matches a fresh build')
    parser.add_argument('--max-text', type=int, default=MAX_TEXT,
                        help='character cap per embedded text value (default: %(default)s)')
    parser.add_argument('--verify-hashes', action='store_true',
                        help='also verify every recorded SHA-256 and byte count')
    args = parser.parse_args()
    root = args.root.resolve()
    out = (args.out or root / OUTPUT_PATH)
    try:
        result = build(root, args.max_text, args.verify_hashes)
    except Exception as exc:  # one clear line per build failure, no traceback
        parser.exit(2, f'case history build failed: {type(exc).__name__}: {exc}\n')
    if args.check:
        if out.read_bytes() != result:
            parser.exit(1, 'case history is out of date\n')
        print(f'{out.name}: matches ({len(result):,} bytes)')
        return
    staging = out.with_suffix('.html.tmp')
    staging.write_bytes(result)
    staging.replace(out)
    print(f'{out.name}: {len(result):,} bytes')


if __name__ == '__main__':
    main()
