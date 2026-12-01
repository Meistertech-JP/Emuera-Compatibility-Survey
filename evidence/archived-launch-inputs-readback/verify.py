"""Verify the archived input links and re-run the pinned release on Windows."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ENGINE = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'


def member(root, name):
    relative = PurePosixPath(name)
    if (relative.is_absolute() or '..' in relative.parts or '\\' in name or ':' in name):
        raise ValueError(f'Invalid relative path: {name}')
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f'Path escapes the input root: {name}')
    return path


def digest(raw):
    return sha256(raw).hexdigest()


def require(matches, message):
    if not matches:
        raise ValueError(message)


def checked(reference):
    raw = member(ROOT, reference['path']).read_bytes()
    require(digest(raw) == reference['sha256'] and len(raw) == reference['bytes'],
            f"Corrupt member: {reference['path']}")
    return raw


def inspect_batch(record, batch_cases):
    source = member(ROOT, record['source']).read_bytes()
    require(digest(source) == record['source_sha256'], 'Source index hash mismatch')
    batch_number = int(record['pointer'].rsplit('/', 1)[1])
    batch = json.loads(source)['batches'][batch_number]
    for case_id, row in batch_cases.items():
        expected_pointer = record['pointer'] + '/cases/'
        require(row['case_pointer'].startswith(expected_pointer), f'Case pointer mismatch: {case_id}')
        index = int(row['case_pointer'].removeprefix(expected_pointer))
        case = batch['cases'][index]
        require((case['case_id'], case['verdict']) == (case_id, row['historical_verdict']),
                f'Case identity or verdict mismatch: {case_id}')
        require(row['input_scope'] == ('shared_batch' if len(batch['cases']) > 1 else 'case_local'),
                f'Input scope mismatch: {case_id}')

    prefix = record['source'].rsplit('/', 1)[0]
    roles = {'fixture': 'ERB/SEARCHBOUND01.ERB', 'config': 'emuera.config'}
    for mode in batch['modes']:
        assets = {item['role']: item for item in mode['assets'] if item['status'] == 'included'}
        ref = mode['receipt_projection']
        if ref['source_kind'] == 'native_probe':
            require(ref['source_receipt_sha256'] in record['native_receipts'], 'Unknown Native receipt')
            history = assets['history']
            checked({'path': f"{prefix}/{history['path']}", 'sha256': history['sha256'],
                     'bytes': history['size']})
        for role, name in roles.items():
            asset = assets[role]
            pin = record['native_input_refs'][name]
            require(pin == {'path': f"{prefix}/{asset['path']}", 'sha256': asset['sha256'],
                            'bytes': asset['size']}, f'Mode input mismatch: {mode["mode"]} / {name}')
        if ref['source_kind'] == 'public_invocation':
            require(ref['input_identity'] == 'not_recorded_in_this_receipt',
                    'Historical invocation identity does not match the recorded scope')
            require(ref['returncode'] == record['fresh_public_replay']['expected_returncode'],
                    'Historical exit result changed')
            for name, pin in record['archived_public_outputs'].items():
                asset = assets[name]
                require(pin == {'path': f"{prefix}/{asset['path']}", 'sha256': asset['sha256'],
                                'bytes': asset['size']}, f'Historical stream mismatch: {name}')
    return ({name: checked(ref) for name, ref in record['native_input_refs'].items()},
            {name: checked(ref) for name, ref in record['archived_public_outputs'].items()})


def verify(engine=None, wanted=()):
    data = json.loads((HERE / 'index.json').read_bytes())
    cases = data['cases']
    require(not set(wanted) - cases.keys(), 'Unknown case ID')
    selected = {cid: row for cid, row in cases.items() if not wanted or cid in wanted}
    if engine:
        require(sys.platform == 'win32', 'Raw stream replay requires Windows; omit --pyz to verify saved evidence')
        engine = engine.resolve(strict=True)
        require(digest(engine.read_bytes()) == ENGINE == data['public_pyz_sha256'], 'Release pyz hash mismatch')
    results = {}
    for group in sorted({row['batch'] for row in selected.values()}):
        record = data['batches'][group]
        linked = {cid: row for cid, row in selected.items() if row['batch'] == group}
        inputs, streams = inspect_batch(record, linked)
        replayed = None
        if engine:
            with TemporaryDirectory(prefix='pyemuera-archived-launch-') as folder:
                directory = Path(folder)
                (directory / 'csv').mkdir()
                for name, raw in inputs.items():
                    path = member(directory, name)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(raw)
                process = subprocess.run(
                    [sys.executable, '-I', '-B', str(engine), '--debug', '.'], cwd=directory,
                    input=b'', capture_output=True, timeout=45,
                )
            previous = record['fresh_public_replay']
            require(process.returncode == previous['expected_returncode'], f'Exit status changed: {group}')
            replayed = {'exit_code': process.returncode}
            for name, archived in streams.items():
                observed = getattr(process, name)
                require(observed == archived, f'{name} bytes changed: {group}')
                replayed[name + '_sha256'] = digest(observed)
        results[group] = {'cases': list(linked), 'saved_evidence_verified': True,
                          'public_replay': replayed}
    return {'cases': len(selected), 'batches': len(results), 'runs': results}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pyz', type=Path, help='Official PyEmuera 3.0.0 pyz, for exact Windows replay')
    parser.add_argument('--case', action='append', default=[], help='Select one or more case IDs')
    args = parser.parse_args()
    print(json.dumps(verify(args.pyz, args.case), indent=2))
