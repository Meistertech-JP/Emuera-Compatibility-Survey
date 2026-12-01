"""Verify saved PRINT_PALAM observations and optionally replay one or both cases."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = {'public':'public', 'previous':'previous', 'current':'current'}


def validate(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'SHA-256 mismatch: {path.name}')
    return raw


def reference(ref):
    path = (ROOT/ref['path']).resolve(strict=True)
    if not path.is_relative_to(ROOT):
        raise ValueError('Evidence path escapes the archive root')
    raw = validate(path,ref['sha256'])
    if len(raw) != ref['size']:
        raise ValueError(f'Size mismatch: {ref["path"]}')
    return raw


def metrics(raw, encoding):
    decoded = raw.decode(encoding,errors='replace').splitlines()
    rows = [line for line in decoded if line.startswith('PL121 ')]
    if len(rows) != 10 or decoded.count('AFTER_PALAM') != 1:
        raise ValueError('Incomplete PRINT_PALAM observation')
    return rows


def compare(actual, expected, key):
    if actual != expected:
        raise ValueError(f'Unexpected readback metrics: {key}')


def verify(case):
    output = {}
    for ref in case['files']:
        raw = reference(ref)
        name = Path(ref['path']).name
        if name == 'emuera.log':
            output['native'] = metrics(raw,'utf-16')
        elif name.endswith('.stdout.bin'):
            output[name.split('.')[0]] = metrics(raw,'ascii')
    assert set(output) == set(case['observations'])
    for key, rows in output.items():
        compare(rows,case['observations'][key]['markers'],key)
    return output


def stage(work, refs):
    for name, ref in refs.items():
        relative = PurePosixPath(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Invalid replay input path')
        target = work.joinpath(*relative.parts)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(reference(ref))


def replay_cli(work, pyz, expectation):
    job = subprocess.run([sys.executable,str(pyz),str(work),'--no-wait','--renderer','stream','--layout','raw'],
                         stdin=subprocess.DEVNULL,cwd=work,capture_output=True,timeout=30)
    if job.returncode != 0:
        raise RuntimeError(f'CLI exited with {job.returncode}')
    compare(metrics(job.stdout,'ascii'),expectation,'CLI')
    return {'status':'matched_measured_markers','exit_code':job.returncode,
            'stdout_sha256':sha256(job.stdout).hexdigest(),'stderr_sha256':sha256(job.stderr).hexdigest()}


def replay_native(work, exe, lock_dir, expected):
    sys.path.insert(0, str(ROOT/'harness'))
    import native
    from harness import check_lock, shared_lock, wait_for_native_absence

    staged = work/exe.name
    shutil.copyfile(exe,staged)
    with shared_lock(lock_dir) as nonce:
        if wait_for_native_absence():
            raise RuntimeError('An Emuera process already exists')
        check_lock(lock_dir,nonce)
        receipt = native.run(staged,work,timeout=5)
        if wait_for_native_absence():
            raise RuntimeError('The owned Emuera process was left running')
    if not receipt['desktop_closed'] or receipt['input_sent']:
        raise RuntimeError('The isolated process receipt is incomplete')
    raw = (work/'emuera.log').read_bytes()
    compare(metrics(raw,'utf-16'),expected,'native')
    return {'status':'matched_measured_markers','natural_exit_observed': receipt.get('exit_code') is not None,
            'log_sha256':sha256(raw).hexdigest()}


def main():
    records = json.loads((HERE/'index.json').read_bytes())['cases']
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',choices=sorted(records))
    parser.add_argument('--pyz',type=Path,help='PyEmuera archive matching the chosen --build SHA-256')
    parser.add_argument('--build',choices=sorted(NAMES),default='current')
    parser.add_argument('--native-exe',type=Path,help='Pinned Windows Emuera1824+v24 executable')
    parser.add_argument('--lock-dir',type=Path,help='Existing shared measurement lock directory for Native replay')
    args = parser.parse_args()
    if bool(args.native_exe) != bool(args.lock_dir) or (args.native_exe and sys.platform != 'win32'):
        parser.error('Native replay requires Windows, --native-exe and --lock-dir')
    pyz = args.pyz.resolve(strict=True) if args.pyz else None
    exe = args.native_exe.resolve(strict=True) if args.native_exe else None
    if exe and not args.lock_dir.is_dir():
        parser.error('--lock-dir must be an existing shared lock directory')
    ids = [args.case] if args.case else sorted(records)
    results = {}
    for cid in ids:
        case = records[cid]
        observed = verify(case)
        result = {'saved_markers_verified': sorted(observed)}
        with TemporaryDirectory(prefix='palam-readback-') as temporary:
            parent = Path(temporary)
            if pyz:
                entry = case['observations'][args.build]
                validate(pyz,entry['engine_sha256'])
                stage(parent/'cli',case['inputs'])
                result['cli'] = replay_cli(parent/'cli',pyz,entry['markers'])
            if exe:
                entry = case['observations']['native']
                validate(exe,entry['engine_sha256'])
                stage(parent/'native',case['inputs'])
                result['native'] = replay_native(parent/'native',exe,args.lock_dir.resolve(),entry['markers'])
        results[cid] = result
    print(json.dumps(results,indent=2))


if __name__ == '__main__':
    main()
