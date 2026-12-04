"""Replay cases/syntax.jsonl in fresh CLI processes. See --help for the output contract."""
import argparse
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PLAYLIST = ROOT / 'cases/syntax.jsonl'
TIMEOUT = 20


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_rows(path, key):
    rows = {}
    for n, line in enumerate(path.read_bytes().splitlines(), 1):
        row = json.loads(line)
        name = row[key]
        if name in rows:
            raise ValueError(f'{path}:{n}: duplicate {name}')
        rows[name] = row
    return rows


def within(root, name):
    path = PurePosixPath(name)
    if not path.parts or path.is_absolute() or '..' in path.parts or any(c in name for c in ':\\'):
        raise ValueError(f'invalid relative path: {name!r}')
    result = root.joinpath(*path.parts)
    if not result.resolve().is_relative_to(root.resolve()):
        raise ValueError(f'path escapes {root}: {name!r}')
    return result


def decoded(data):
    for encoding in ('utf-8-sig', 'cp932'):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            pass
    return data.decode('utf-8', errors='backslashreplace')


def load_playlist(engines):
    rows = read_rows(PLAYLIST, 'id')
    objects, ledgers, archives = {}, {}, {}
    expected = {}
    with ExitStack() as stack:
        for cid, row in rows.items():
            if not re.fullmatch(r'[A-Za-z0-9_-]+', cid):
                raise ValueError(f'invalid case ID: {cid!r}')
            fixture = row['fixture']
            for directory in fixture['ensure_dirs']:
                within(ROOT, directory)
            for name, ref in fixture['files'].items():
                within(ROOT, name)
                path = within(ROOT, ref['path'])
                if not path.is_relative_to(ROOT/'harness/fixtures/syntax'):
                    raise ValueError(f'{cid}: fixture outside syntax input tree')
                if path not in objects:
                    data = path.read_bytes()
                    objects[path] = (digest(data), data)
                if objects[path][0] != ref['sha256']:
                    raise ValueError(f'{cid}: input SHA-256 mismatch: {path}')
            bytes.fromhex(fixture['stdin_hex'])
            observations = row['observations']
            ledger = within(ROOT, observations['records'])
            archive = within(ROOT, observations['archive'])
            if ledger not in ledgers:
                ledgers[ledger] = read_rows(ledger, 'case_id')
            if archive not in archives:
                archives[archive] = stack.enter_context(zipfile.ZipFile(archive))
            record = ledgers[ledger][observations['case_id']]
            if record['case_id'] != cid:
                raise ValueError(f'{cid}: observation refers to a different case')
            expected[cid] = {}
            for role, engine in engines.items():
                version = engine['registered_version'] or observations['expected_version']
                obs = record['observations'][version]
                channels = dict(exit_code=observations['exit_code'], diagnostic=observations['diagnostic'],
                                last_case_output=observations['last_case_output'], timeout=False)
                # Raw streams and every saved log stay in the immutable capture archive.
                refs = [obs['streams']['stdout'], obs['streams']['stderr'], *obs['outputlog_snapshots']]
                if obs['outputlog_latest'] is not None:
                    refs.append(obs['outputlog_latest'])
                for ref in refs:
                    data = archives[archive].read(ref['member'])
                    if len(data) != ref['size'] or digest(data) != ref['sha256']:
                        raise ValueError(f"{cid}: corrupt reference {ref['member']}")
                channels.update(stdout=obs['streams']['stdout']['sha256'], stderr=obs['streams']['stderr']['sha256'],
                                log_snapshots=[r['sha256'] for r in obs['outputlog_snapshots']],
                                latest_log=obs['outputlog_latest']['sha256'] if obs['outputlog_latest'] else None)
                expected[cid][role] = (version, channels)
    return rows, objects, expected


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def compare(reference, actual):
    return {key: {'expected': value, 'actual': actual[key]} for key,value in reference.items() if actual[key] != value}


@contextmanager
def scratch(folder, name):
    # Inherit the output directory's ACL so the child interpreter can open its game.
    path = within(folder, name)
    path.mkdir()
    try:
        yield path
    finally:
        if path.resolve().parent != folder.resolve():
            raise ValueError(f'unexpected scratch directory: {path}')
        shutil.rmtree(path)


def run_engine(output, row, role, engine, objects):
    """Keep the transcript; discard the private game copy after collecting its files."""
    cid, fixture = row['id'], row['fixture']
    folder = output/'captures'/cid/role
    folder.mkdir(parents=True)
    def capture(name, data):
        path = folder / name
        path.write_bytes(data)
        return {'path': path.relative_to(output).as_posix(), 'size': len(data), 'sha256': digest(data)}

    with scratch(folder, 'game') as game:
        for directory in fixture['ensure_dirs']:
            within(game, directory).mkdir(parents=True, exist_ok=True)
        for name, ref in fixture['files'].items():
            path = within(game, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(objects[within(ROOT, ref['path'])][1])
        with scratch(folder, 'temp') as temp:
            env = dict(os.environ, TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp), PYTHONDONTWRITEBYTECODE='1')
            command = [sys.executable, '-B', '-I', str(engine['path']), *fixture['args']]
            tape = bytes.fromhex(fixture['stdin_hex'])
            started = datetime.now(timezone.utc).isoformat()
            tick = time.perf_counter()
            with subprocess.Popen(command, cwd=game, env=env, stdin=subprocess.PIPE if tape else subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
                timed_out = False
                try:
                    stdout, stderr = proc.communicate(tape or None, timeout=TIMEOUT)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    proc.kill()
                    stdout, stderr = proc.communicate()
            elapsed = round(time.perf_counter()-tick, 6)
        streams = {'stdout': capture('stdout.bin', stdout), 'stderr': capture('stderr.bin', stderr)}
        log_dir = game/'.pyemuera/logs'
        snapshots = [capture(f'outputlog-{n}.bin', path.read_bytes())
                     for n,path in enumerate(sorted(log_dir.glob('output-*.txt')), 1)]
        latest = log_dir/'emuera.log'
        latest_ref = capture('emuera.log', latest.read_bytes()) if latest.is_file() else None
        m = re.search(r'^([^\r\n]+?):(\d+): (E_[A-Z_]+): ([^\r\n]+)', decoded(stderr), re.M)
        diagnostic = None
        if m:
            name, number, code, message = m.groups()
            line = int(number)
            ref = fixture['files'].get(name.replace('\\','/'))
            lines = decoded(objects[within(ROOT, ref['path'])][1]).splitlines() if ref else []
            diagnostic = dict(file=name, line=line, code=code, message=message,
                              source_line=lines[line-1] if 1 <= line <= len(lines) else None)
        text = [line for line in decoded(stdout).splitlines() if line and line != 'Now Loading...'
                and 'ログファイルをemuera.logに出力しました' not in line]
        signature = dict(exit_code=proc.returncode, timeout=timed_out, diagnostic=diagnostic,
                         last_case_output=text[-1] if text else None, stdout=streams['stdout']['sha256'],
                         stderr=streams['stderr']['sha256'], log_snapshots=[r['sha256'] for r in snapshots],
                         latest_log=latest_ref['sha256'] if latest_ref else None)
        result = dict(started_utc=started, elapsed_seconds=elapsed, command=['python', '-B', '-I', '{engine}', *fixture['args']],
                      streams=streams, outputlog_snapshots=snapshots, outputlog_latest=latest_ref,
                      exit_code=proc.returncode, timeout=timed_out, diagnostic=diagnostic,
                      last_case_output=signature['last_case_output'])
    return result, signature


def replay(args):
    reference_pins = json.loads((ROOT / 'evidence/version-comparison-3.2.0/syntax/summary.json').read_bytes())['engines']
    builds = json.loads((ROOT / 'cases/regression-inventories/index.json').read_bytes())['engines']
    engines = {}
    for role, path in [('engine',args.engine), ('baseline',args.baseline)]:
        if path is None:
            continue
        path = path.resolve(strict=True)
        h = digest(path.read_bytes())
        engines[role] = dict(path=str(path), sha256=h, registered_version=builds.get(h, {}).get('version'))
    rows, objects, expected = load_playlist(engines)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    summary = dict(schema='syntax-playlist-run-v1', status='running', cases=len(rows), completed=0, processes=0,
                   engines={role: {k:v for k,v in engine.items() if k != 'path'}
                            for role,engine in engines.items()}, playlist_sha256=digest(PLAYLIST.read_bytes()), different_case_ids=[],
                   expected_mismatches={role:0 for role in engines}, baseline_differences=0)
    save_json(output/'summary.json', summary)
    try:
        with (output/'results.jsonl').open('x',encoding='utf8') as log:
            for cid,row in rows.items():
                result = dict(id=cid, runs={})
                signatures = {}
                for role, engine in engines.items():
                    obs, signature = run_engine(output, row, role, engine, objects)
                    version, reference = expected[cid][role]
                    differences = compare(reference, signature)
                    obs.update(expected_version=version, expected_sha256=reference_pins[version], expected_differences=differences)
                    result['runs'][role] = obs
                    signatures[role] = signature
                    summary['processes'] += 1
                    summary['expected_mismatches'][role] += bool(differences)
                delta = compare(signatures['baseline'],signatures['engine']) if 'baseline' in engines else None
                result['baseline_differences'] = delta
                summary['baseline_differences'] += bool(delta)
                result['matched'] = not delta and not any(o['expected_differences'] for o in result['runs'].values())
                if not result['matched']:
                    summary['different_case_ids'].append(cid)
                log.write(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
                log.flush()
                summary['completed'] += 1
        summary['status'] = 'different' if summary['different_case_ids'] else 'matched'
    finally:
        if summary['status'] == 'running':
            summary['status'] = 'incomplete'
        summary['elapsed_seconds'] = round(time.perf_counter()-start,6)
        save_json(output/'summary.json', summary)
    print(f"{summary['completed']} cases, {summary['processes']} processes, {len(summary['different_case_ids'])} differences")
    return int(bool(summary['different_case_ids']))


def main():
    parser = argparse.ArgumentParser(description='Compare versions against PyEmuera syntax replay captures.')
    parser.add_argument('--version-comparison', action='store_true', required=True,
                        help='Explicitly choose a comparison with version-specific captures')
    parser.add_argument('--engine', required=True, type=Path, help='current or future PyEmuera pyz')
    parser.add_argument('--output', required=True, type=Path, help='new output directory for results.jsonl, summary.json and raw captures')
    parser.add_argument('--baseline', type=Path, help='also run this pyz and compare both processes for each case')
    args = parser.parse_args()
    try:
        return replay(args)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        parser.exit(2, f'{parser.prog}: {error}\n')

if __name__ == '__main__':
    sys.exit(main())
