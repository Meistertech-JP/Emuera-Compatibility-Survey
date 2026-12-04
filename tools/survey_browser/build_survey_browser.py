"""Render the case catalog as a standalone offline browser."""
import argparse
from base64 import b64encode
import gzip
from io import BytesIO
import json
import sys
from pathlib import Path
from case_catalog import load

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[1]

def read(path):
    return path.read_text(encoding='utf-8-sig')

def build(root, frozen_review=None):
    # Keep the existing Python entry point for historical callers.
    if frozen_review is None:
        from playlist_browser import build as build_playlists
        if str(HERE.parent) not in sys.path:
            sys.path.insert(0, str(HERE.parent))
        from survey_suites import load_suites
        data = load(root)
        playlists = build_playlists(root, load_suites(root))
        playlist_json = json.dumps(playlists, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        buffer = BytesIO()
        # Fix the gzip timestamp and OS byte across Python's gzip backends.
        with gzip.GzipFile(fileobj=buffer, mode='wb', mtime=0, compresslevel=6) as packed:
            packed.write(playlist_json)
        data['playlists'] = {'encoding': 'gzip-base64', 'data': b64encode(buffer.getvalue()).decode('ascii')}
        boundary = json.loads(read(root / 'evidence/boundary-observations/index.json'))
        for target in data['targets']:
            for requirement in target['r']:
                source = boundary['requirements'].get(requirement['i'], {})
                if source:
                    if requirement['hash'] != source['original_text_sha256']:
                        raise ValueError('Boundary requirement identity mismatch')
                    requirement['boundaryObservation'] = source['scoped_witnesses']
                replay = source.get('supplemental_replay')
                if replay is None:
                    continue
                record = json.loads(read(root / replay['source_member']))
                requirement_ids = record.get('requirements', [record.get('requirement')])
                if requirement['i'] not in requirement_ids or record['run_id'] != replay['run_id']:
                    raise ValueError('Supplemental replay identity mismatch')
                requirement['boundaryReplay'] = {
                    **replay, 'scope': record['scope'],
                    'engines': {engine: {record.get('phase', 'space'): receipt['markers']} if 'markers' in receipt else
                                {phase: receipt[phase]['markers'] for phase in ('intact', 'corrupt')}
                                for engine, receipt in record['engines'].items()},
                    'archived': record.get('supplementary_character', {}).get(requirement['i']),
                }
                length_cases = record.get('length_conditions', {}).get(requirement['i'])
                if length_cases:
                    requirement['boundaryReplay']['length_conditions'] = length_cases
                    requirement['boundaryReplay']['source_semantics'] = record['source_semantics']
                if replay.get('header_corruption'):
                    extra = json.loads(read(root / replay['header_corruption']))
                    if extra['requirement'] != requirement['i']:
                        raise ValueError('Header corruption replay identity mismatch')
                    for engine, receipt in extra['engines'].items():
                        requirement['boundaryReplay']['engines'][engine]['header'] = receipt['header_corrupt']['markers']
    else:
        # Retain the explicit frozen-input API for legacy tools.
        from import_review_433e import collect_baseline
        data = collect_baseline(root, frozen_review)
    native_renderer = read(HERE / 'native-observation-viewer.js')

    # Escape the HTML parser's script delimiters without changing the JSON values.
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    script = read(HERE / 'integrated-viewer.js').replace('/* NATIVE_RENDERER */', native_renderer)
    script = script.replace('/* PLAYLIST_RENDERER */', read(HERE / 'playlist-viewer.js'))
    script = read(HERE / 'registered-observations.js') + '\n' + script
    template = read(HERE / 'integrated-template.html')
    if 'playlists' in data:
        template = template.replace('</style>', read(HERE / 'playlist.css') + '\n</style>', 1)
    return template.replace('__JS__', script, 1).replace('__DATA__', payload, 1).encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path = args.root / 'docs/survey-browser.html'
    result = build(args.root)
    if args.check:
        if path.read_bytes() != result:
            parser.exit(1, 'survey browser is out of date\n')
    else:
        staging = path.with_suffix('.html.tmp')
        staging.write_bytes(result)
        staging.replace(path)
    print(f'{path.name}: {len(result):,} bytes')


if __name__ == '__main__':
    main()
