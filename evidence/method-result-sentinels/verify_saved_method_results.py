"""Verify saved RESULT/RESULTS observations from an extracted survey."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


GROUP = 'evidence/method-result-sentinels'
REQUIREMENTS = 'reference/requirements_ja.jsonl'
MANIFEST = 'manifests/public-file-set.json'
ENGINES = {
    'native': '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964',
    '3.0.0': '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35',
    '3.1.0.dev1': '806a53a8ef6fccc469e13b481e044e48c2ad1e79a003ced07a7fd42d92aa469b',
}
KINDS = {'EXPR': 'expression_function', 'STMT': 'method_as_command'}
OBSERVATION = re.compile(r'V=(\S+) N=(-?\d+) S=(\S+) A=(\d+)')


def require(condition, context):
    if not condition:
        raise ValueError(context)


def replay_cli(engine, inputs):
    with TemporaryDirectory(prefix='emuera-method-results-') as directory:
        game = Path(directory)
        (game / 'ERB').mkdir()
        (game / 'CSV').mkdir()
        for name, raw in inputs.items():
            (game / name).write_bytes(raw)
        result = subprocess.run(
            [sys.executable, '-X', 'utf8', '-I', str(engine), '.', '--no-wait'],
            cwd=game, stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
        )
        require(all((game / name).read_bytes() == raw for name, raw in inputs.items()),
                'Replay modified the fixture')
        return result


def replay_native(root, executable, inputs, lock_dirs):
    require(sys.platform == 'win32', 'Native replay requires Windows')
    sys.path.insert(0, str(root / 'harness'))
    try:
        from harness import bounded_read, check_lock, shared_lock, wait_for_native_absence
        import native
    finally:
        sys.path.pop(0)
    with TemporaryDirectory(prefix='emuera-native-method-results-') as directory:
        game = Path(directory)
        (game / 'ERB').mkdir()
        (game / 'CSV').mkdir()
        for name, raw in inputs.items():
            (game / name).write_bytes(raw)
        image = game / 'Emuera1824+v24.exe'
        image.write_bytes(executable)
        with ExitStack() as locks:
            nonces = {folder: locks.enter_context(shared_lock(folder)) for folder in lock_dirs}
            require(not wait_for_native_absence(), 'An Emuera process is already running')
            for folder, nonce in nonces.items():
                check_lock(folder, nonce)
            receipt = native.run(image, game, timeout=5)
            require(not wait_for_native_absence(), 'Emuera process remained after replay')
        require(receipt['desktop_closed'] and not receipt['input_sent'], 'Native isolation receipt')
        require(all((game / name).read_bytes() == raw for name, raw in inputs.items()),
                'Native replay modified the fixture')
        return bounded_read(game / 'emuera.log'), receipt['outcome']


def verify(root, replay=None, native_exe=None, lock_dirs=()):
    native_bytes = None
    if native_exe is not None:
        native_bytes = native_exe.read_bytes()
        require(sha256(native_bytes).hexdigest() == ENGINES['native'], 'Unexpected Emuera exe SHA-256')
        require(bool(lock_dirs) and len(set(lock_dirs)) == len(lock_dirs), 'Provide distinct Native lock directories')
    if replay is not None:
        for version, engine in replay.items():
            require(sha256(engine.read_bytes()).hexdigest() == ENGINES[version],
                    f'{version}: unexpected pyz SHA-256')
    manifest = json.loads((root / MANIFEST).read_bytes())['files']
    entries = {entry['path']: entry for entry in manifest}
    require(len(entries) == len(manifest), 'Duplicate manifest paths')

    def read(path):
        file = (root / path).resolve(strict=True)
        require(file.is_relative_to(root), f'Path outside the survey: {path}')
        raw = file.read_bytes()
        entry = entries[path]
        require((len(raw), sha256(raw).hexdigest()) == (entry['size'], entry['sha256']), path)
        return raw

    def asset(record, expected_path):
        require(record['path'] == expected_path, expected_path)
        raw = read(expected_path)
        require((len(raw), sha256(raw).hexdigest()) == (record['size'], record['sha256']), expected_path)
        return raw

    index = json.loads(read(f'{GROUP}/index.json'))
    require(index['cli_arguments'] == ['-X', 'utf8', '-I', '<pyz>', '.', '--no-wait']
            and index['cli_stdin'] == 'closed', 'CLI launch conditions')
    raw = read(REQUIREMENTS)
    require(index['requirements_source'] == REQUIREMENTS
            and index['requirements_sha256'] == sha256(raw).hexdigest(), REQUIREMENTS)
    requirements = {}
    for line in raw.splitlines():
        row = json.loads(line)
        requirements[row['requirement_id']] = row['typed_key']
    require(len(requirements) == 3359, 'Requirement count')

    batches = {'basic': {}, 'extended': {}}
    for req, row in index['requirements'].items():
        name, mode = row['marker'].removeprefix('S_').rsplit('_', 1)
        require(row['marker'] == f'S_{name}_{mode}' and (row['name'], row['kind']) == (name, KINDS[mode]),
                req)
        require(requirements[req] == {'name': name, 'kind': KINDS[mode]}, req)
        match = OBSERVATION.fullmatch(row['observation'])
        require(match is not None, req)
        value, numeric, string, count = match.groups()
        if mode == 'EXPR':
            require((numeric, string) == ('917', 'keep'), req)
        else:
            require((numeric, string) in {(value, 'keep'), ('917', value)}, req)
        batch = batches[row['batch']]
        require(row['marker'] not in batch and int(count) in (1, 2), req)
        batch[row['marker']] = row['observation']

    require({key: len(rows) for key, rows in batches.items()} == {'basic': 8, 'extended': 28},
            'Batch observation counts')
    require(index['runs'].keys() == batches.keys(), 'Run batches')
    for batch, expected in batches.items():
        run = index['runs'][batch]
        prefix = f'{GROUP}/{batch}'
        inputs = {}
        for path in ('ERB/MAIN.ERB', 'emuera.config'):
            raw = asset(run['inputs'][path], f'{prefix}/inputs/{path}')
            inputs[path] = raw
            if path == 'ERB/MAIN.ERB':
                for marker in expected:
                    require(raw.count(f'PRINTFORML {marker} '.encode()) == 1, marker)
        require(run['engines'].keys() == ENGINES.keys(), batch)
        for version, pin in ENGINES.items():
            engine = run['engines'][version]
            require(engine['engine_sha256'] == pin, version)
            if version == 'native':
                output = 'emuera.log'
                encoding = 'utf-16'
                process = engine['process']
                require(process['desktop_closed'] and not process['input_sent'], batch)
            else:
                output = 'stdout.bin'
                encoding = 'utf-8'
                require(engine['returncode'] == 0, version)
                stderr = asset(engine['assets']['stderr.bin'], f'{prefix}/{version}/stderr.bin')
            raw = asset(engine['assets'][output], f'{prefix}/{version}/{output}')
            lines = raw.decode(encoding).splitlines()
            observed = [line for line in lines if line.startswith('S_')]
            require(len(observed) == len(expected) and dict(line.split(' ', 1) for line in observed) == expected,
                    f'{batch}/{version}: saved observations differ from the index')
            require(lines.count('DONE_SENTINELS') == 1, f'{batch}/{version}: missing completion marker')
            if native_bytes is not None and version == 'native':
                observed_raw, outcome = replay_native(root, native_bytes, inputs, lock_dirs)
                require(observed_raw == raw, f'{batch}: Native replay log differs from saved log')
                print(f'PASS: Native {batch}: identical log {sha256(observed_raw).hexdigest()} ({outcome})')
            if replay is not None and version in replay:
                result = replay_cli(replay[version], inputs)
                require(result.returncode == engine['returncode'], f'{batch}/{version}: replay exit code')
                require(result.stdout.decode('utf-8').splitlines() == lines,
                        f'{batch}/{version}: replay stdout')
                require(result.stderr.decode('utf-8').splitlines() == stderr.decode('utf-8').splitlines(),
                        f'{batch}/{version}: replay stderr')
    return sum(map(len, batches.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path.cwd())
    parser.add_argument('--replay', nargs=2, type=Path, metavar=('PYEMUERA_300', 'PYEMUERA_DEV1'),
                        help='Replay both batches using the two SHA-256-pinned pyz files.')
    parser.add_argument('--native', type=Path, help='Replay both batches with the pinned Emuera exe on Windows.')
    parser.add_argument('--lock-dir', action='append', type=Path, default=[],
                        help='Shared Native/measurement lock directory. Repeat for multiple directories.')
    args = parser.parse_args()
    try:
        replay = None if args.replay is None else {
            version: path.resolve(strict=True)
            for version, path in zip(('3.0.0', '3.1.0.dev1'), args.replay, strict=True)
        }
        lock_dirs = tuple(path.resolve(strict=True) for path in args.lock_dir)
        count = verify(args.root.resolve(strict=True), replay, args.native, lock_dirs)
    except (ImportError, KeyError, OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f'FAIL: {error}\n')
    print(f'PASS: {count} requirements, {count * len(ENGINES)} saved engine observations')
    if replay is not None:
        print(f'PASS: {count * len(replay)} replay observations in 4 launches; exit codes and both streams matched')


if __name__ == '__main__':
    main()
