"""Replay the five archived Windows CLI launches behind 55 display cases."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

GROUP = 'evidence/verified-display-batches/'
LAUNCH = 'evidence/shared-run-readback-20261127/grouped-launch-index.json'
VERIFY = 'tools/verify_display_batches.py'
RUNNER = 'evidence/scoped-cli-current-103/replay.py'
PUBLIC = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
CANDIDATE = '653e83f0048b3732fb5012925dbc9a22132523ce77542a9da4c96af83b7a65d0'


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, description):
    if not condition:
        raise ValueError(description)


def print_character_stdout(read, original_pin, native_history):
    """Project four forced blank rows from the Native retained history to stdout."""
    original_path = f'evidence/multi-group-101-20261117/assets/{original_pin}.bin'
    updated = read(original_path, original_pin)
    lines = native_history.decode('utf-16').replace('\r\r\n', '\n').splitlines()
    verified = []
    for name in ('ABL', 'TALENT', 'MARK', 'EXP'):
        begin = f'BEGIN_PRINT_{name}_zero'
        end = f'END_PRINT_{name}_zero'
        require(lines.count(begin) == 1, f'Native marker count: {begin}')
        index = lines.index(begin)
        require(lines[index:index+3] == [begin, ' ', end], f'Native forced row: {begin}')
        previous = f'{begin}\r\n\r\n{end}'.encode('ascii')
        revised = f'{begin}\r\n \r\n{end}'.encode('ascii')
        require(updated.count(previous) == 1, f'Previous stdout marker count: {begin}')
        updated = updated.replace(previous, revised, 1)
        verified.append(name)
    return digest(updated), verified


def compare(args):
    require(sys.platform == 'win32', 'These stored stdout and stderr receipts use Windows.')
    survey = args.survey.resolve(strict=True)
    build = args.pyz.resolve(strict=True)
    engine = digest(build.read_bytes())
    require(engine in (PUBLIC, CANDIDATE), 'Unsupported engine SHA-256')
    require(digest(survey.read_bytes()) == args.survey_sha256.lower(), 'Unexpected survey ZIP SHA-256')
    if args.lock_dir is not None:
        require(args.lock_dir.is_dir(), 'Expected a shared lock directory')
        require(not any((args.lock_dir / name).exists() for name in ('NATIVE_LOCK.json', 'MEASURE_LOCK.json')),
                'A Native or measurement job is active')
    report = {'engine_sha256':engine, 'survey_sha256':args.survey_sha256.lower(),
              'python':sys.version, 'batches':{}, 'cases':{}}
    captures = {}
    with ZipFile(survey) as archive, TemporaryDirectory() as tmp:
        entries = {item['path']:(item['size'], item['sha256'])
                   for item in json.loads(archive.read('manifests/public-file-set.json'))['files']}

        def read(name, pin=None):
            raw = archive.read(name)
            actual = digest(raw)
            require(entries[name] == (len(raw), actual) and pin in (None, actual), f'Member mismatch: {name}')
            return raw

        def module(path):
            script = Path(tmp) / Path(path).name
            script.write_bytes(read(path))
            return runpy.run_path(str(script))

        verify = module(VERIFY)
        invoke = module(RUNNER)['replay']
        verified = verify['verify'](read)
        launches = json.loads(read(LAUNCH))
        development = {row['batch']:row for row in json.loads(read(GROUP+'replay.json'))['runs']
                       if row['engine'] == 'development'}
        cases = verified['cases']
        requested = args.case or sorted(cases)
        require(set(requested) <= cases.keys(), 'Unrecognized display case')
        selected_batches = sorted({cases[case]['batch'] for case in requested})
        for seq, key in enumerate(selected_batches, 1):
            batch = verified['batches'][key]
            launch = launches['batches'][key]
            mode = next(mode for mode in launch['modes'] if mode['engine_sha256'] == PUBLIC)
            require(mode['args_after_python'] == ['-I', '<PyEmuera-3.0.0.pyz>', '--debug', '.'],
                    f'Unknown invocation: {key}')
            require(mode['inputs'] == batch['original_run_inputs'], f'Fixture mismatch: {key}')
            fixture = {name:read(ref['path'], ref['sha256']) for name,ref in mode['inputs'].items()}
            exit_code, streams, _, began, ended = invoke(key, fixture, ('--debug', '.'), b'', build, False, tmp, True)
            history = streams.get('history', b'')
            observed = {stream:digest(raw) for stream, raw in streams.items()}
            expected_exit = mode['exit_code'] if engine == PUBLIC else development[key]['returncode']
            if engine == PUBLIC:
                expected = {name:ref['sha256'] for name,ref in batch['raw_outputs'][mode['mode']].items()
                            if name in ('stdout','stderr','history')}
            else:
                result = development[key]['observed']
                expected = {'stdout':result['stdout_sha256'], 'stderr':result['stderr_sha256'],
                            'history':result['engine_outputlog_sha256']}
            archived_stdout = expected['stdout']
            compared_as_blank_rows = []
            if engine == CANDIDATE and key == 'multi-group-101-20261117/58':
                native = batch['raw_outputs']['native-01']['history']
                expected['stdout'], compared_as_blank_rows = print_character_stdout(
                    read, archived_stdout, read(native['path'], native['sha256']))
            checks = {'exit':exit_code==expected_exit}
            checks.update({name:observed.get(name)==pin for name,pin in expected.items()})
            folder = f'batch-{seq:02}'
            captures.update({f'{folder}/{name}.bin':raw for name,raw in streams.items()})
            report['batches'][key] = {'exit':exit_code,'expected_exit':expected_exit,'checks':checks,
                                      'stream_sha256':observed,'expected_sha256':expected,
                                      'archived_stdout_sha256':archived_stdout,
                                      'native_ascii_space_rows':compared_as_blank_rows,
                                      'capture_folder':folder,'start_utc':began,'end_utc':ended}
            group_id = int(key.rsplit('/',1)[1])
            original = json.loads(read(launch['source'], launch['source_sha256']))['batches'][group_id]
            lines = history.decode('utf-16').splitlines()
            originals = {row['case_id']:row for row in original['cases']}
            for case in requested:
                claim = cases[case]
                if claim['batch'] != key:
                    continue
                actual = verify['selected'](originals[case], original['group'], lines)
                report['cases'][case] = {'batch':key,'observed_history':actual,
                                          'matches_saved_native':actual==claim['native_history'],
                                          'matches_saved_public':actual==claim['public_history']}
    return report,captures


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ('survey','pyz','output'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--survey-sha256',required=True)
    parser.add_argument('--case',action='append',default=[])
    parser.add_argument('--lock-dir',type=Path)
    args = parser.parse_args()
    report, captures = compare(args)
    with ZipFile(args.output,'x',ZIP_DEFLATED) as z:
        z.writestr('result.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        for path,raw in captures.items():
            z.writestr(path,raw)
    failed = [k for k,v in report['batches'].items() if not all(v['checks'].values())]
    print(json.dumps({'cases':len(report['cases']),'batches':len(report['batches']),'differing_batches':failed}))
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())