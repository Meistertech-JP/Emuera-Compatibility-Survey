"""Replay the CLI side of the archived Phase 2 crop comparisons on Windows."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'evidence/phase2-crop-replay-inputs'
PUBLIC_SHA256 = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'


def read_pinned(root, name, expected):
    relative = PurePosixPath(name)
    if relative.is_absolute() or '..' in relative.parts or '\\' in name or ':' in name:
        raise ValueError(f'Invalid relative asset path: {name}')
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f'Asset outside the case bundle: {name}')
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'SHA-256 mismatch: {name}')
    return data


def replay(case_id, case, pyz):
    plan = case['pyemuera_replay']
    if plan['engine_sha256'] != PUBLIC_SHA256 or plan['arguments'] != ['--wait', '--inputs', 'input-tape.txt']:
        raise ValueError(f'Unexpected replay contract for {case_id}')
    archived = plan['expected_stdout']
    expected_stdout = read_pinned(ROOT, archived['path'], archived['sha256'])
    inputs = {}
    for item in case['inputs']:
        member = PurePosixPath(item['file']).relative_to(case_id)
        if member in inputs:
            raise ValueError(f'Duplicate fixture member in {case_id}: {member}')
        inputs[member] = read_pinned(BUNDLE, item['file'], item['sha256'])
    with tempfile.TemporaryDirectory(prefix='survey-phase2-') as temporary:
        game = Path(temporary)
        (game / 'csv').mkdir()
        for member, raw in inputs.items():
            path = game / member
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        result = subprocess.run(
            [sys.executable, '-B', str(pyz), '.', *plan['arguments']],
            cwd=game, stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
            env={**os.environ, 'PYTHONIOENCODING': 'cp932'},
        )
    stderr_sha = sha256(result.stderr).hexdigest()
    return {'exit': result.returncode, 'expected_exit': plan['expected_exit'],
            'stdout_sha256': sha256(result.stdout).hexdigest(), 'expected_stdout_sha256': archived['sha256'],
            'stderr_sha256': stderr_sha, 'expected_stderr_sha256': plan['expected_stderr_sha256'],
            'matches': (result.returncode == plan['expected_exit'] and result.stdout == expected_stdout
                        and stderr_sha == plan['expected_stderr_sha256'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pyz', type=Path, required=True, help='Pinned public PyEmuera 3.0.0 archive')
    parser.add_argument('--case', action='append', help='Select a case ID. Defaults to all cases.')
    args = parser.parse_args()
    pyz = args.pyz.resolve(strict=True)
    if sha256(pyz.read_bytes()).hexdigest() != PUBLIC_SHA256:
        parser.error('PyEmuera archive SHA-256 does not match public 3.0.0')
    cases = json.loads((BUNDLE / 'index.json').read_bytes())['cases']
    selected = args.case or sorted(cases)
    if unknown := set(selected) - cases.keys():
        parser.error(f'Unknown case ID(s): {", ".join(sorted(unknown))}')
    results = {cid: replay(cid, cases[cid], pyz) for cid in dict.fromkeys(selected)}
    report = {'engine_sha256': PUBLIC_SHA256, 'python': sys.version, 'platform': sys.platform,
              'scope': 'PyEmuera CLI replay against archived streams and exit codes. Native was not run.',
              'cases': results}
    print(json.dumps(report, indent=2))
    return 0 if all(result['matches'] for result in results.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
