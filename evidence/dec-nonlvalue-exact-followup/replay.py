"""Check the saved CASE289 follow-up and optionally replay its fixed inputs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
INDEX = 'evidence/paired-launch-replays-20261127/index.json'
CASE = 'CASE289_ABORT_DEC_NONLVALUE_RAW_TEXT_SERIALIZATION'
VM_PROBE = ROOT / 'evidence/case289-exact-replays-188/replay.py'
STOP = 'C=--(A+1)'
LINE = 20
VALUES = {'A:0': '0', 'B:0': '0', 'C:0': '701', 'ZZREVD:0': '6', 'ZZREVD:1': '99'}
ENGINES = {
    'native': '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964',
    '3.0.0': '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35',
    '3.1.0.dev1': '806a53a8ef6fccc469e13b481e044e48c2ad1e79a003ced07a7fd42d92aa469b',
}


def saved_reader():
    manifest = json.loads((ROOT / 'manifests/public-file-set.json').read_bytes())['files']
    members = {entry['path']: entry for entry in manifest}

    def read(name, ref=None):
        path = (ROOT / name).resolve(strict=True)
        assert path.is_relative_to(ROOT) and path.is_file(), name
        raw = path.read_bytes()
        entry = members[name]
        assert (len(raw), sha256(raw).hexdigest()) == (entry['size'], entry['sha256']), name
        if ref:
            assert (entry['size'], entry['sha256']) == (ref['size'], ref['sha256']), name
        return raw

    return read


def parse_query(line):
    return dict(part.split('=', 1) for part in line.split('|'))


def check_saved():
    read = saved_reader()
    data = json.loads(read(INDEX))['cases'][CASE]
    assert data['historical_verdict'] == 'blocked'
    record = data['comparison']
    summary = record['summary']
    assert summary['engine_sha256'] == ENGINES
    assert summary['target_statement'] == STOP and summary['target_line'] == LINE
    fixtures = {}
    for name, ref in record['inputs'].items():
        assert ref['path'] == 'evidence/dec-nonlvalue-exact-followup/inputs/' + name
        fixtures[name] = read(ref['path'], ref)
        assert sha256(fixtures[name]).hexdigest() == summary['inputs_sha256'][name]
    fixture = fixtures['ERB/REVIEW.ERB'].decode('utf-8-sig').splitlines()
    assert fixture[LINE - 2:LINE] == ['WAIT', STOP]
    assert set(record['native_runs']) == {'native-1', 'native-2'}
    for native in record['native_runs'].values():
        assert native['desktop_closed'] and native['outcome'] == 'forced_termination'
        logs = {name: read(ref['path'], ref) for name, ref in native['outputs'].items()}
        before = logs['wait-checkpoint.log'].decode('utf-16')
        assert 'CASE289 PREFATAL_READY' in before and STOP not in before
        assert dict(re.findall(r'^CASE289 BEFORE (\S+)=\[([^\]]+)\]', before, re.M)) == VALUES
        after = logs['game/emuera.log'].decode('utf-16')
        assert f'REVIEW.ERBの{LINE}行目' in after and f'\n{STOP}\r\n' in after
        assert f"エラー内容：{summary['native_diagnostic_body']}" in after
        assert 'REVIEW DONE' not in after
        for i, letter in enumerate('AB', 1):
            captured = logs[f'debugger-query-{i}.txt'].decode('utf-8-sig')
            values, = re.findall(rf'^OBS31{letter} N=(.*)$', captured, re.M)
            assert parse_query(values.rstrip('\r')) == VALUES
    for version, run in record['pyemuera_runs'].items():
        ref = run['observation']
        captured = json.loads(read(ref['path'], ref))
        assert captured['diagnostic'] == run['diagnostic'] and captured['diagnostic']['line'] == LINE
        assert captured['selected_post_error_values'] == VALUES
        assert 'CASE289 PREFATAL_READY' in captured['console'] and 'REVIEW DONE' not in captured['console']
    print(json.dumps({'historical_case': CASE, 'historical_verdict': 'blocked',
                      'saved_native_runs': 2, 'saved_debugger_reads': 4, 'saved_pyz_runs': 2,
                      'stop_line': LINE, 'values': VALUES}))
    return fixtures, record


def checked_engine(path, label):
    assert sha256(path.read_bytes()).hexdigest() == ENGINES[label], label
    return path.resolve(strict=True)


def write_fixture(root, fixtures):
    root.mkdir()
    (root / 'CSV').mkdir()
    for name, raw in fixtures.items():
        dest = root / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)


def replay_native(exe, fixtures, dest, lock_dir):
    assert sys.platform == 'win32'
    sys.path[:0] = [str(ROOT / 'evidence/case289-native-postfatal-followup'), str(ROOT / 'harness')]
    import harness
    import owned_debugger

    game = dest / 'game'
    dest.mkdir()
    write_fixture(game, fixtures)
    copy = game / exe.name
    copy.write_bytes(exe.read_bytes())
    form = '|'.join(f'{name}={{{name}}}' for name in VALUES)
    commands = tuple(f'DEBUGPRINTFORML OBS31{letter} N={form}' for letter in 'AB')
    with harness.shared_lock(lock_dir) as lock:
        assert not harness.wait_for_native_absence()
        harness.check_lock(lock_dir, lock)
        receipt = owned_debugger.native_debug_runner()(
            copy, game, timeout=.2, observe=lambda *args: owned_debugger.observe(
                *args, out=dest, commands=commands, diagnostic=(f'REVIEW.ERBの{LINE}行目', STOP),
                fatal_line=LINE, result_field='values_after_error', parse=parse_query))
        harness.check_lock(lock_dir, lock)
        assert not harness.wait_for_native_absence()
    assert receipt['desktop_closed'] and receipt['input_sent']
    assert receipt['observation']['values_after_error'] == [VALUES, VALUES]
    assert all((game / name).read_bytes() == raw for name, raw in fixtures.items())
    (dest / 'receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('out', 'native', 'public', 'candidate', 'lock-dir'):
        parser.add_argument('--' + option, type=Path)
    args = parser.parse_args()
    if bool(args.out) != bool(args.native or args.public or args.candidate):
        parser.error('--out is required with an engine; omit --out for the saved-only check')
    if args.native and not args.lock_dir:
        parser.error('--native requires --lock-dir')
    if not __debug__:
        parser.error('Run without -O')
    fixtures, record = check_saved()
    if not args.out:
        return
    native = checked_engine(args.native, 'native') if args.native else None
    pyz = {label: checked_engine(path, label) for label, path in
           (('3.0.0', args.public), ('3.1.0.dev1', args.candidate)) if path}
    out = args.out.resolve()
    out.mkdir()
    if native:
        for attempt in (1, 2):
            replay_native(native, fixtures, out / f'native-{attempt}', args.lock_dir.resolve())
    if pyz:
        game = out / 'fixture'
        write_fixture(game, fixtures)
        for label, engine in pyz.items():
            captured = subprocess.run([sys.executable, '-I', '-B', str(VM_PROBE), str(engine),
                                       str(game), json.dumps(VALUES)], capture_output=True, timeout=20, check=True)
            result = json.loads(captured.stdout)
            assert result['diagnostic'] == record['pyemuera_runs'][label]['diagnostic']
            assert result['selected_post_error_values'] == VALUES and result['matches_supported_native_values']
            (out / f'pyemuera-{label}.json').write_bytes(captured.stdout)


if __name__ == '__main__':
    main()
