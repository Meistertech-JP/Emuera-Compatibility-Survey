"""Recheck the archived divide-by-zero diagnostic against two standalone CLI builds."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


CASE = 'UIQUERY239_evaluation-error'
ORIGINAL = f'evidence/input-font-shape-originals-20261113-15/{CASE}'
PINS = {
    'fixture/ERB/SEARCHBOUND01.ERB': '11683b77df3c84b5ce483b076ae041b9dd17505008db72d29b26b147b87eb9e4',
    'fixture/emuera.config': 'f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc',
    'native.log': '89bea4c413ac6d6f9f47f2513169f5e7261b4dfc778fa0be324ac0ba31cd2cf4',
    'public.stdout.bin': '64b277fe72758c36aee707b3ffcde1438cc2165a8fc73ec143dbd6feb06735d2',
    'public.stderr.bin': 'a37ec99a616c66d89705e156485f2b228629b315f4c01764000b62ff1750ad1e',
}
ENGINE = '88418994f7d23cfd623df25239d116fa563d475f34f180bebb14c6961f84e8f6'
BEGIN = 'BEGIN239 evaluation-error'
ERROR = '0による除算が行なわれました'


def digest(raw):
    return sha256(raw).hexdigest()


def replay(survey, released, candidate):
    with ZipFile(survey) as archive:
        originals = {name: archive.read(f'{ORIGINAL}/{name}') for name in PINS}
    assert {name: digest(data) for name, data in originals.items()} == PINS
    native = originals['native.log'].decode('utf-16').splitlines()
    assert BEGIN in native and f'エラー内容：{ERROR}' in native
    assert 'SEARCHBOUND01.ERBの12行目でエラーが発生しました:Emuera1824+v24' in native
    assert 'INPUTMOUSEKEY 1/(A-A)' in native
    assert not {'OBS239', 'DONE239'}.intersection(native)

    def launch(engine, root, flags, args):
        return subprocess.run([sys.executable, '-B', '-I', *flags, str(engine.resolve()), *args],
                              cwd=root, stdin=subprocess.DEVNULL, capture_output=True, timeout=40)

    with TemporaryDirectory(prefix='pyemuera-input239-evaluation-') as temp:
        root = Path(temp)
        (root / 'CSV').mkdir()
        for name, data in originals.items():
            if name.startswith('fixture/'):
                target = root / name.removeprefix('fixture/')
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(data)
        assert digest(candidate.read_bytes()) == ENGINE
        prior = launch(released, root, [], ['.'])
        assert prior.returncode == 1 and b':12: E_LOAD:' in prior.stderr
        assert prior.stdout == originals['public.stdout.bin'] and prior.stderr == originals['public.stderr.bin']
        assert BEGIN.encode() not in prior.stdout
        check = launch(candidate, root, ['-X', 'utf8'], ['--check', '.'])
        before = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
        assert before == {'ERB/SEARCHBOUND01.ERB', 'emuera.config'}
        result = launch(candidate, root, ['-X', 'utf8'], ['.'])
        outputs = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()} - before
        assert '.pyemuera/logs/emuera.log' in outputs and '.pyemuera/logs/outputlog-manifest.json' in outputs
        timed_log, = outputs - {'.pyemuera/logs/emuera.log', '.pyemuera/logs/outputlog-manifest.json'}
        assert re.fullmatch(r'\.pyemuera/logs/output-\d{8}-\d{6}-\d{6}\.txt', timed_log)
    assert check.returncode == 0 and result.returncode == 1
    stdout, stderr = result.stdout.decode(), result.stderr.decode()
    assert BEGIN in stdout.splitlines() and 'emuera.log' in stdout
    assert f'ERB/SEARCHBOUND01.ERB:12: E_ARITH: {ERROR}' in stderr.splitlines()
    assert not {'OBS239', 'DONE239'}.intersection(stdout.splitlines())
    return {
        'pyz_sha256': ENGINE,
        'cases': {CASE: {
            'input_files': {name.removeprefix('fixture/'): {'sha256': pin} for name, pin in PINS.items()},
            'check_exit_code': check.returncode, 'exit_code': result.returncode,
            'new_game_files': len(outputs), 'markers': [BEGIN], 'stdin_hex': '', 'arguments': ['.'],
            'stdout': stdout, 'stderr': stderr,
            'stdout_sha256': digest(result.stdout), 'stderr_sha256': digest(result.stderr),
            'python_options': ['-B', '-I', '-X', 'utf8'], 'historical_cli_sha256': digest(released.read_bytes()),
            'historical_cli_streams_identical': True, 'historical_cli_phase': 'load',
            'current_expected_phase': 'argument_evaluation', 'stop_line': 12,
            'not_reached': ['OBS239', 'DONE239'], 'native_comparison': 'saved_observation',
            'observable_match': ['begin', 'divide_by_zero_diagnostic', 'stop_line', 'no_continuation'],
            'outputlog_files': ['emuera.log', 'outputlog-manifest.json', 'output-<timestamp>.txt'],
        }},
    }


if __name__ == '__main__':
    if sys.platform != 'win32':
        raise SystemExit('The archived 3.0.0 stream comparison uses Windows encoding.')
    result = replay(*map(Path, sys.argv[1:]))
    sys.stdout.buffer.write((json.dumps(result, indent=2, ensure_ascii=False) + '\n').encode())
