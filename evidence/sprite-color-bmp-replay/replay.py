"""Compare original sprite color rows and the new bitmap controls from a source ZIP."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


LOOKUP = 'tests/fixtures/survey-sprite-lookup'
CONTROL = 'tests/fixtures/survey-sprite-color-bmp'
CASES = ('GQUERY230_sprite-expression-existing', 'GQUERY230_sprite-method-existing')


def digest(raw):
    return sha256(raw).hexdigest()


def compare(source, prefix, pins, engine, markers, count):
    files = {name: source.read(f'{prefix}/{name}') for name in pins}
    assert {name: digest(raw) for name, raw in files.items()} == pins
    expected = [line for line in files['native.log'].decode('utf-16').splitlines() if line.startswith(markers)]
    assert len(expected) == count and expected[-1] in ('DONE', 'DONE230')
    with TemporaryDirectory(prefix='pyemuera-bmp-color-') as temp:
        root = Path(temp)
        (root / 'CSV').mkdir()
        for name, raw in files.items():
            if name != 'native.log':
                target = root / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(raw)
        command = [sys.executable, '-B', '-I', '-X', 'utf8', str(engine)]
        check = subprocess.run(command + ['--check', '.'], cwd=root, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=40)
        run = subprocess.run(command + ['.'], cwd=root, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=40)
        logs = sorted((root / '.pyemuera/logs').glob('output-*.txt'))
        assert len(logs) == sum(line == 'OUTPUTLOG' for line in files['ERB/SEARCHBOUND01.ERB'].decode('utf-8-sig').splitlines())
        new_files = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()} - files.keys()
        assert new_files == {p.relative_to(root).as_posix() for p in logs} | {
            '.pyemuera/logs/emuera.log', '.pyemuera/logs/outputlog-manifest.json',
        }
    stdout, stderr = run.stdout.decode(), run.stderr.decode()
    assert run.returncode == check.returncode == 0, (stdout, stderr)
    assert [line for line in stdout.splitlines() if line.startswith(markers)] == expected
    return {'input_files': {name: {'sha256': pin} for name, pin in pins.items()},
            'markers': expected, 'exit_code': 0, 'check_exit_code': 0, 'new_game_files': len(new_files),
            'stdin_hex': '', 'arguments': ['.'], 'stdout': stdout, 'stderr': stderr,
            'stdout_sha256': digest(run.stdout), 'stderr_sha256': digest(run.stderr)}


def replay(dist):
    engine = (dist / 'PyEmuera-3.1.0.dev1.pyz').resolve()
    raw = engine.read_bytes()
    with ZipFile(dist / 'PyEmuera-3.1.0.dev1-source.zip') as source:
        assert raw == source.read('PyEmuera.pyz')
        original = json.loads(source.read(f'{LOOKUP}/manifest.json'))['cases']
        cases = {cid: compare(source, f'{LOOKUP}/{cid}',
                              {name: entry['sha256'] for name, entry in original[cid]['files'].items()},
                              engine, ('OBS230 ', 'DONE230'), 6) for cid in CASES}
        control = compare(source, CONTROL, json.loads(source.read(f'{CONTROL}/manifest.json'))['files'],
                          engine, ('BMP', 'CLIPPED ', 'OUTSIDE ', 'REMOVED ', 'MISSING ', 'DONE'), 9)
    return {'pyz_sha256': digest(raw), 'cases': cases, 'new_native_controls': control}


if __name__ == '__main__':
    result = replay(Path(sys.argv[1]))
    sys.stdout.buffer.write((json.dumps(result, indent=2, ensure_ascii=False) + '\n').encode())
