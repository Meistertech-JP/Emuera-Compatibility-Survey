"""Reproduce the two published HTML-buffer CLI comparisons on Windows."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


CASES = ('HTMLBUFFER219_METHOD_HTML_GETPRINTEDSTR', 'HTMLBUFFER219_METHOD_HTML_POPPRINTINGSTR')
PUBLIC = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
CANDIDATE = 'c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff'


def digest(raw):
    return sha256(raw).hexdigest()


def compare(archive, public, candidate, selected):
    for engine, pin in ((public, PUBLIC), (candidate, CANDIDATE)):
        if digest(engine.read_bytes()) != pin:
            raise ValueError(f'Unexpected engine SHA-256; expected {pin}')
    env = {name: value for name, value in os.environ.items()
           if name not in {'PYTHONIOENCODING', 'PYTHONUTF8', 'PYTHONPATH', 'PYTHONHOME'}}
    with ZipFile(archive) as survey:
        manifest = {r['path']: (r['size'], r['sha256'])
                    for r in json.loads(survey.read('manifests/public-file-set.json'))['files']}

        def read(path, expected=None):
            raw = survey.read(path)
            pin = digest(raw)
            if manifest[path] != (len(raw), pin) or expected not in (None, pin):
                raise ValueError(f'Evidence SHA-256 or size mismatch: {path}')
            return raw

        result = {}
        for case in selected:
            panel = json.loads(read(f'evidence/case-condition-comparisons/cases/{case}.json'))
            assert panel['case_id'] == case and panel['engines'] == {'public': PUBLIC, 'candidate': CANDIDATE}
            obs = panel['observations']
            checks = {}
            # Each engine starts from a fresh copy of the exact fixture.
            for label, engine in (('public', public), ('candidate', candidate)):
                with TemporaryDirectory(prefix='survey-htmlbuffer-') as directory:
                    game = Path(directory)
                    (game / 'CSV').mkdir()
                    for ref in obs['inputs']:
                        name = ref['destination']
                        path = PurePosixPath(name)
                        if path.is_absolute() or '..' in path.parts or ':' in name or '\\' in name:
                            raise ValueError(f'Unsafe fixture destination: {name}')
                        dest = game / path
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(read(ref['path'], ref['sha256']))
                    proc = subprocess.run([sys.executable, *obs['flags'], str(engine), *obs['options']],
                                          cwd=game, env=env, input=bytes.fromhex(obs['stdin_hex']),
                                          capture_output=True, timeout=25)
                saved = obs['runs'][label]
                if proc.returncode != saved['exit_code']:
                    raise ValueError((case, label, 'exit', proc.returncode, saved['exit_code']))
                for stream in ('stdout', 'stderr'):
                    ref = saved['streams'][stream + '.bin']
                    if getattr(proc, stream) != read(ref['path'], ref['sha256']):
                        raise ValueError((case, label, stream, 'bytes differ'))
                checks[label] = {'exit': proc.returncode, 'stdout_sha256': digest(proc.stdout),
                                 'stderr_sha256': digest(proc.stderr)}
            result[case] = checks
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('survey', 'public', 'candidate'):
        p.add_argument(name, type=lambda value: Path(value).resolve(strict=True))
    p.add_argument('--case', action='append', choices=CASES)
    args = p.parse_args()
    if sys.platform != 'win32':
        p.error('The stored stream bytes use Windows.')
    if not __debug__:
        p.error('Run without -O.')
    print(json.dumps({'cases': compare(args.survey, args.public, args.candidate, args.case or CASES),
                      'scope': 'Exact CLI streams and exit status. Native comparisons use the saved logs.'}, indent=2))


if __name__ == '__main__':
    main()
