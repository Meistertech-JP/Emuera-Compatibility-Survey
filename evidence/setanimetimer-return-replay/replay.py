"""Compare both complete SETANIMETIMER scripts with their saved Native histories."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


FIXTURES = 'tests/fixtures/survey-setanimetimer-valid'
MARKERS = ('B234 ', 'O234 ', 'V=', 'R=', 'S=', 'E=', 'ENDOBS234', 'DONE234')


def digest(raw):
    return sha256(raw).hexdigest()


def compare(archive, engine, case):
    form = case['form']
    paths = {'fixture': f'{form}/SEARCHBOUND01.ERB', 'config': 'emuera.config',
             'native_log': f'{form}/native.log'}
    files = {role: archive.read(f'{FIXTURES}/{path}') for role, path in paths.items()}
    assert {role: digest(raw) for role, raw in files.items()} == {
        role: case[role]['sha256'] for role in paths
    }
    rows = [line for line in files['native_log'].decode('utf-16').splitlines() if line.startswith(MARKERS)]
    assert len(rows) == 57 and rows[-1] == 'DONE234' and rows.count('ENDOBS234') == 8
    inputs = {'ERB/SEARCHBOUND01.ERB': files['fixture'], 'emuera.config': files['config']}
    with TemporaryDirectory(prefix='pyemuera-redraw-timer-') as directory:
        game = Path(directory)
        (game / 'CSV').mkdir()
        (game / 'ERB').mkdir()
        for name, raw in inputs.items():
            (game / name).write_bytes(raw)
        cmd = [sys.executable, '-B', '-I', '-X', 'utf8', str(engine)]
        check = subprocess.run(cmd + ['--check', '.'], cwd=game, capture_output=True,
                               stdin=subprocess.DEVNULL, timeout=40)
        run = subprocess.run(cmd + ['.'], cwd=game, capture_output=True,
                             stdin=subprocess.DEVNULL, timeout=40)
        assert check.returncode == run.returncode == 0, run.stderr.decode()
        output = {p.relative_to(game).as_posix() for p in game.rglob('*') if p.is_file()} - inputs.keys()
        numbered = {name for name in output if name.startswith('.pyemuera/logs/output-') and name.endswith('.txt')}
        assert len(numbered) == 18
        assert output == numbered | {'.pyemuera/logs/emuera.log', '.pyemuera/logs/outputlog-manifest.json'}
        assert all((game / name).read_bytes() == raw for name, raw in inputs.items())
    stdout = run.stdout.decode()
    assert [line for line in stdout.splitlines() if line.startswith(MARKERS)] == rows
    return {
        'input_files': {name: {'sha256': digest(raw)}
                        for name, raw in {**inputs, 'native.log': files['native_log']}.items()},
        'markers': rows, 'exit_code': run.returncode, 'check_exit_code': check.returncode,
        'new_game_files': len(output), 'stdin_hex': '', 'arguments': ['.'],
        'stdout': stdout, 'stderr': run.stderr.decode(),
        'stdout_sha256': digest(run.stdout), 'stderr_sha256': digest(run.stderr),
    }


def replay(dist):
    engine = (dist / 'PyEmuera-3.1.0.dev1.pyz').resolve()
    raw = engine.read_bytes()
    with ZipFile(dist / 'PyEmuera-3.1.0.dev1-source.zip') as source:
        assert source.read('PyEmuera.pyz') == raw
        cases = json.loads(source.read(f'{FIXTURES}/manifest.json'))['cases']
        assert set(cases) == {f'GRAPHICS234_setanimetimer-{form}-direct' for form in ('expression', 'method')}
        observations = {cid: compare(source, engine, case) for cid, case in cases.items()}
    return {'pyz_sha256': digest(raw), 'cases': observations}


if __name__ == '__main__':
    result = replay(Path(sys.argv[1]))
    sys.stdout.buffer.write((json.dumps(result, indent=2, ensure_ascii=False) + '\n').encode())
