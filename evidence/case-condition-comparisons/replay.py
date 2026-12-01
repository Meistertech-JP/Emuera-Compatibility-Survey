"""Replay a supported archived case and compare every recorded CLI channel."""
import argparse
from hashlib import sha256
import json
import os
import re
from pathlib import Path, PurePosixPath
import subprocess
import sys


def read_relative(root, name):
    rel = PurePosixPath(name)
    if rel.is_absolute() or not rel.parts or '..' in rel.parts or ':' in name or '\\' in name:
        raise ValueError(f'Invalid relative path: {name}')
    path = root.joinpath(*rel.parts).resolve(strict=True)
    if not path.is_relative_to(root):
        raise ValueError(f'Path leaves the package: {name}')
    return path.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', required=True)
    parser.add_argument('--condition', help='Named condition for a case with multiple fixtures')
    parser.add_argument('--pyz', type=Path, required=True)
    parser.add_argument('--engine', choices=('public', 'candidate'), default='public')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()

    group = Path(__file__).resolve().parent
    root = group.parents[1]
    out = args.out.resolve()
    if out.is_relative_to(root):
        parser.error('Use a new output directory outside the extracted package')
    supported = json.loads((group/'replayable-cases.json').read_bytes())
    if args.case not in supported:
        parser.error('This case has no replay recipe in replayable-cases.json')
    index = json.loads((group/'index.json').read_bytes())['cases']
    panel = index[args.case]
    case_ref = panel['files'][0]
    detail_raw = read_relative(root, case_ref['path'])
    if sha256(detail_raw).hexdigest() != case_ref['sha256']:
        parser.error('Case detail SHA-256 does not match the index')
    detail = json.loads(detail_raw)
    if detail['case_id'] != args.case:
        parser.error('Case identity differs from the index')
    pyz = args.pyz.resolve(strict=True)
    pyz_pin = sha256(pyz.read_bytes()).hexdigest()
    if pyz_pin != detail['engines'][args.engine]:
        parser.error('PyEmuera executable SHA-256 differs from the recorded engine')
    row = detail['observations']
    scope = row['scope']
    conditions = row.get('conditions')
    condition = args.condition
    if conditions is not None:
        if condition is None and len(conditions) == 1:
            condition = next(iter(conditions))
        if condition not in conditions:
            parser.error('Select a recorded --condition: ' + ', '.join(conditions))
        row = conditions[condition]
    elif condition is not None:
        parser.error('This case has no named conditions')
    if 'replay_inputs_by_engine' in row:
        by_engine = row['replay_inputs_by_engine']
        if set(by_engine) != set(detail['engines']):
            parser.error('Engine-specific replay recipes must cover both recorded engines')
        setup = by_engine[args.engine]
    else:
        setup = row.get('replay_inputs', {
            'paths': sorted(row['archived_inputs']), 'python_flags': [],
            'arguments': row.get('options'), 'stdin_hex': row.get('stdin_hex'),
        })
    fixtures = {}
    for name in setup['paths']:
        ref = row['archived_inputs'][name]
        raw = read_relative(root, ref['path'])
        if sha256(raw).hexdigest() != ref['sha256']:
            parser.error(f'Fixture SHA-256 differs: {name}')
        rel = PurePosixPath(name)
        if rel.is_absolute() or not rel.parts or '..' in rel.parts or ':' in name or '\\' in name:
            parser.error(f'Invalid fixture path: {name}')
        fixtures[name] = raw
    # Validate the expected stream bytes before starting the executable.
    expected = row['runs'][args.engine]
    generated = row.get('generated_files', {})
    initial_directories = setup.get('initial_empty_directories', [])
    slot_state = expected.get('slot_state_after')
    slot = row.get('original_setup', {}).get('engine_relative_slot_path')
    slot_pattern = r"[.]pyemuera/saves/[0-9]+[.]json"
    if initial_directories or slot_state is not None:
        if not isinstance(slot, str) or re.fullmatch(slot_pattern, slot) is None:
            parser.error('Invalid save-slot path')
        if slot_state not in ('missing', 'empty_directory'):
            parser.error('Invalid expected save-slot state')
        expected_directory = slot if slot_state == 'empty_directory' else '.pyemuera/saves'
        if initial_directories != [expected_directory]:
            parser.error('Invalid initial save directory for the recorded fault')
    for label in generated:
        if (label not in expected['streams'] or label in ('stdout.bin', 'stderr.bin', 'pyemuera-emuera.log')
                or PurePosixPath(label).name != label or ':' in label or '\\' in label
                or label in ('', '.', '..', 'replay-result.json', 'game')):
            parser.error(f'Invalid generated-file label: {label}')
    for ref in expected['streams'].values():
        raw = read_relative(root, ref['path'])
        if sha256(raw).hexdigest() != ref['sha256'] or len(raw) != ref['size']:
            parser.error('Recorded replay stream differs from its SHA-256 or size')

    out.mkdir()
    game = out/'game'
    (game/'CSV').mkdir(parents=True)
    for name in initial_directories:
        (game/name).mkdir(parents=True)
    for name, raw in fixtures.items():
        destination = game/name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
    env = {key:value for key,value in os.environ.items()
           if key not in {'PYTHONPATH','PYTHONHOME','PYTHONUTF8','PYTHONIOENCODING'}}
    command = [sys.executable, '-I', '-B', *setup['python_flags'], str(pyz), *setup['arguments']]
    proc = subprocess.run(command, cwd=game, input=bytes.fromhex(setup['stdin_hex']),
                          capture_output=True, timeout=35, env=env, check=False)
    streams = {'stdout.bin':proc.stdout,'stderr.bin':proc.stderr}
    history = game/'.pyemuera/logs/emuera.log'
    if history.is_file():
        streams['pyemuera-emuera.log'] = history.read_bytes()
    for label, relative in generated.items():
        try:
            streams[label] = read_relative(game, relative)
        except FileNotFoundError:
            # The missing label makes the exact channel-set comparison fail.
            continue
    records = {}
    for name, raw in streams.items():
        (out/name).write_bytes(raw)
        digest = sha256(raw).hexdigest()
        ref = expected['streams'].get(name)
        records[name] = {'sha256':digest,'size':len(raw),
                         'archived_match':ref is not None and (digest,len(raw))==(ref['sha256'],ref['size'])}
    ok = (proc.returncode == expected['exit_code'] and set(records) == set(expected['streams'])
          and all(ref['archived_match'] for ref in records.values()))
    if slot_state is not None:
        slot_path = game/slot
        if not slot_path.exists() and not slot_path.is_symlink():
            observed_slot = 'missing'
        elif not slot_path.is_symlink() and slot_path.is_dir() and not any(slot_path.iterdir()):
            observed_slot = 'empty_directory'
        else:
            observed_slot = 'other'
        ok = ok and observed_slot == slot_state
    result = {'case_id':args.case,'condition':condition,'engine':args.engine,'pyz_sha256':pyz_pin,'scope':scope,
              'exit_code':proc.returncode,'expected_exit_code':expected['exit_code'],
              'streams':records,'matches_recorded_cli':ok}
    if slot_state is not None:
        result['save_slot'] = {'path':slot, 'after':observed_slot, 'expected_after':slot_state}
    (out/'replay-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result,ensure_ascii=False))
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
