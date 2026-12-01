"""Replay both original CBGSETBUTTONSPRITE cases from the source archive."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


FIXTURE = 'tests/fixtures/survey-background-boundary'
CASES = ('UIQUERY236_cbgsetbuttonsprite-expr-direct', 'UIQUERY236_cbgsetbuttonsprite-method-direct')


def digest(raw):
    return sha256(raw).hexdigest()


def compare(archive, engine, cid, record):
    pins = {name: ref['sha256'] for name, ref in record['files'].items()}
    raw = {name: archive.read(f'{FIXTURE}/{cid}/{name}') for name in pins}
    assert {name: digest(data) for name, data in raw.items()} == pins
    native = raw['native.log'].decode('utf-16').splitlines()
    markers = ('BEGIN236 ', 'OBS236 ', 'DONE236')
    expected = [line for line in native if line.startswith(markers)]
    assert len(expected) == 3 and expected[1] == record['marker'] and expected[-1] == 'DONE236'
    with TemporaryDirectory(prefix='pyemuera-cbg-button-') as temp:
        game = Path(temp)
        (game / 'CSV').mkdir()
        (game / 'ERB').mkdir()
        for name in ('ERB/SEARCHBOUND01.ERB', 'emuera.config'):
            (game / name).write_bytes(raw[name])
        cmd = [sys.executable, '-B', '-I', '-X', 'utf8', str(engine)]
        check = subprocess.run(cmd + ['--check', '.'], cwd=game, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=40)
        run = subprocess.run(cmd + ['.'], cwd=game, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=40)
        produced = {p.relative_to(game).as_posix() for p in game.rglob('*') if p.is_file()} - raw.keys()
        numbered = {name for name in produced if name.startswith('.pyemuera/logs/output-') and name.endswith('.txt')}
        assert len(numbered) == 2 and produced == numbered | {
            '.pyemuera/logs/emuera.log', '.pyemuera/logs/outputlog-manifest.json',
        }
        assert all((game / path).read_bytes() == data for path, data in raw.items() if path != 'native.log')
    stdout, stderr = run.stdout.decode(), run.stderr.decode()
    assert check.returncode == run.returncode == 0, (cid, stderr)
    assert [line for line in stdout.splitlines() if line.startswith(markers)] == expected
    return {'input_files': {name: {'sha256': pin} for name, pin in pins.items()},
            'markers': expected, 'check_exit_code': check.returncode, 'exit_code': run.returncode,
            'new_game_files': len(produced), 'stdin_hex': '', 'arguments': ['.'],
            'stdout': stdout, 'stderr': stderr, 'stdout_sha256': digest(run.stdout),
            'stderr_sha256': digest(run.stderr)}


def replay(dist):
    engine = (dist / 'PyEmuera-3.1.0.dev1.pyz').resolve()
    engine_bytes = engine.read_bytes()
    with ZipFile(dist / 'PyEmuera-3.1.0.dev1-source.zip') as archive:
        assert archive.read('PyEmuera.pyz') == engine_bytes
        cases = json.loads(archive.read(f'{FIXTURE}/manifest.json'))['cases']
        observed = {cid: compare(archive, engine, cid, cases[cid]) for cid in CASES}
    return {'pyz_sha256': digest(engine_bytes), 'cases': observed}


if __name__ == '__main__':
    result = replay(Path(sys.argv[1]))
    sys.stdout.buffer.write((json.dumps(result, indent=2, ensure_ascii=False) + '\n').encode())
