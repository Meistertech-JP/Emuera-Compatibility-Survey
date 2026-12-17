"""Run the two measured Linux CLI witnesses against the exact frozen fixture bytes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
pins = json.loads((root / 'run-conditions.json').read_text(encoding='utf-8'))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--survey', type=Path, required=True)
parser.add_argument('--rust', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
opts = parser.parse_args()
survey, engine, out = (x.resolve() for x in (opts.survey, opts.rust, opts.out))
digest = lambda data: hashlib.sha256(data).hexdigest()
if digest(engine.read_bytes()) != pins['candidate_linux_cli_sha256']:
    parser.error('candidate SHA-256 differs from the measured release')
for name, sha in pins['replay_inputs']['main']['comparator_sha256'].items():
    if digest((survey / 'harness/playlists' / name).read_bytes()) != sha:
        parser.error('different Survey comparator: ' + name)
if digest((survey / 'cases/native-expectations/main.jsonl').read_bytes()) != pins['replay_inputs']['main']['expectations_sha256']:
    parser.error('different Native expectations')
sys.path.insert(0, str(survey / 'harness/playlists'))
from native_replay import plan, stage

cases, recipes = plan('main')
out.mkdir(parents=True)
for row in json.loads((root / 'examples.json').read_text(encoding='utf-8')):
    key = row['condition_key']
    if key not in cases[row['id']]:
        raise ValueError(f'Condition mismatch for {row["id"]}')
    recipe = recipes[key]
    if {path:digest(data) for path,data in recipe['files'].items()} != row['files']:
        raise ValueError(f'Fixture mismatch for {row["id"]}')
    if digest(bytes.fromhex(recipe['stdin_hex'])) != row['original_tape_sha256']:
        raise ValueError(f'Tape mismatch for {row["id"]}')
    with tempfile.TemporaryDirectory(prefix='survey-rs-example-') as d:
        game = Path(d) / 'game'
        stage(game, recipe)
        env = {k:os.environ[k] for k in ('PATH','LANG','LC_ALL') if k in os.environ}
        env.update(HOME=d, USERPROFILE=d, TZ='Asia/Tokyo')
        # Explicit inputs for the second witness are taken from the Native event receipt.
        p = subprocess.run([str(engine), *row['candidate_cli']], cwd=game, env=env,
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=12)
        (out / f'{row["id"]}.json').write_bytes(p.stdout)
        (out / f'{row["id"]}.stderr').write_bytes(p.stderr)
        obs = json.loads(p.stdout)
        if p.returncode != 1 or obs['outcome'] != 'Error' or obs['lines'] != row['candidate'] or obs['error'] != row['error']:
            raise ValueError(f'Different scoped candidate observation: {row["id"]}')
        sha = digest(p.stdout)
        print(row['id'], 'scoped CLI observation reproduced', sha,
              '(byte-identical)' if sha == row['candidate_stdout_sha256'] else '(JSON bytes differ)')
