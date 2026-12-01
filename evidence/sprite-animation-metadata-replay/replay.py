"""Run both original animation metadata fixtures with the packaged engine."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


FIX = 'tests/fixtures/survey-sprite-boundary'
CASES = (
    'GRAPHICS234_spriteanimecreate-expression-direct',
    'GRAPHICS234_spriteanimecreate-method-direct',
)
OBSERVATION = ('B234 ', 'O234 ', 'V=', 'R=', 'S=', 'E=', 'ENDOBS234', 'DONE234')


def replay(dist):
    engine = (dist / 'PyEmuera-3.1.0.dev1.pyz').resolve()
    engine_sha = sha256(engine.read_bytes()).hexdigest()
    cases = {}
    with ZipFile(dist / 'PyEmuera-3.1.0.dev1-source.zip') as package:
        assert engine.read_bytes() == package.read('PyEmuera.pyz')
        manifest = json.loads(package.read(f'{FIX}/manifest.json'))['cases']
        for cid in CASES:
            case = manifest[cid]
            directory = case['condition']
            pins = {}
            members = {'native_log': f'{directory}/native.log',
                       'fixture': f'{directory}/SEARCHBOUND01.ERB', 'config': 'emuera.config'}
            material = {}
            for key, member in members.items():
                data = package.read(f'{FIX}/{member}')
                pins[key] = sha256(data).hexdigest()
                assert pins[key] == case[key]['sha256']
                material[key] = data
            expected = [line for line in material['native_log'].decode('utf-16').splitlines()
                        if line.startswith(OBSERVATION)]
            assert expected[-1] == 'DONE234' and expected.count('ENDOBS234') == 5
            with TemporaryDirectory(prefix='pyemuera-sprite-animation-') as folder:
                game = Path(folder)
                (game / 'ERB').mkdir()
                (game / 'CSV').mkdir()
                (game / 'ERB/SEARCHBOUND01.ERB').write_bytes(material['fixture'])
                (game / 'emuera.config').write_bytes(material['config'])
                command = [sys.executable, '-I', '-B', '-X', 'utf8', str(engine)]
                check = subprocess.run(command + ['--check', '.'], cwd=game, stdin=subprocess.DEVNULL,
                                       capture_output=True, timeout=30)
                run = subprocess.run(command + ['.'], cwd=game, stdin=subprocess.DEVNULL,
                                     capture_output=True, timeout=30)
                logs = sorted((game / '.pyemuera/logs').glob('output-*.txt'))
                assert len(logs) == sum(line == 'OUTPUTLOG' for line in material['fixture'].decode('utf-8-sig').splitlines())
                assert (game / '.pyemuera/logs/emuera.log').is_file()
                assert (game / '.pyemuera/logs/outputlog-manifest.json').is_file()
                generated = {p.relative_to(game).as_posix() for p in game.rglob('*') if p.is_file()}
                assert generated == {p.relative_to(game).as_posix() for p in logs} | {
                    'ERB/SEARCHBOUND01.ERB', 'emuera.config',
                    '.pyemuera/logs/emuera.log', '.pyemuera/logs/outputlog-manifest.json',
                }
            assert check.returncode == run.returncode == 0
            lines = [line for line in run.stdout.decode().splitlines() if line.startswith(OBSERVATION)]
            assert lines == expected, (cid, lines, expected)
            cases[cid] = {'pins': pins, 'markers': lines, 'exit_code': run.returncode,
                          'input_files': {name: {'sha256': pins[key]} for name, key in (
                              ('ERB/SEARCHBOUND01.ERB', 'fixture'), ('emuera.config', 'config'),
                              ('native.log', 'native_log'))},
                          'stdin_hex': '', 'arguments': ['.'], 'new_game_files': len(generated) - 2,
                          'stdout': run.stdout.decode(), 'stderr': run.stderr.decode(),
                          'check_exit_code': check.returncode, 'stdout_sha256': sha256(run.stdout).hexdigest(),
                          'stderr_sha256': sha256(run.stderr).hexdigest()}
    return {'pyz_sha256': engine_sha, 'cases': cases}


if __name__ == '__main__':
    sys.stdout.buffer.write((json.dumps(replay(Path(sys.argv[1])), indent=2, ensure_ascii=False) + '\n').encode())
