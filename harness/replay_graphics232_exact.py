"""Replay the case-pinned Native graphics fixtures on isolated desktops."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

CASE_IDS = {
    'GRAPHICS232_gsave-expression-positive': 'save',
    'GRAPHICS232_gload-expression-positive': 'load',
}


def digest(raw):
    return sha256(raw).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def read_inputs(source, original):
    inputs = {}
    prefix = Path(original['fixture']['path']).parts[:4]
    assert prefix[2:] == ('original', 'inputs')
    for row in [original['fixture'], original['config'], *original['assets']]:
        member = Path(row['path'])
        assert member.parts[:4] == prefix
        raw = (source / member).read_bytes()
        assert len(raw) == row['size'] and digest(raw) == row['sha256']
        relative = Path(*member.parts[4:])
        assert relative.parts and not relative.is_absolute() and '..' not in relative.parts
        inputs[relative] = raw
    fixture = Path(*Path(original['fixture']['path']).parts[4:])
    assert fixture.parts[0] == 'ERB' and fixture.suffix.upper() == '.ERB'
    assert fixture in inputs and Path('emuera.config') in inputs
    return inputs


def run_case(game, original, inputs, exe_path, exe):
    import native

    game.mkdir(parents=True)
    (game / 'CSV').mkdir()
    executable = game / exe_path.name
    for path, raw in {**{game / name: raw for name, raw in inputs.items()}, executable: exe}.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    log = game / 'emuera.log'
    started = now()
    receipt = native.run(executable, game, timeout=5)
    ended = now()
    current = log.read_bytes() if log.is_file() else b''
    return {
        'started_utc': started,
        'ended_utc': ended,
        'receipt': receipt,
        'native_engine_sha256': digest(exe),
        'native_log_sha256': digest(current) if current else None,
        'matches_historical_native_repeats': bool(current) and all(
            digest(current) == row['sha256'] for row in original['native_raw']
        ),
        'inputs': {name.as_posix(): digest(raw) for name, raw in inputs.items()},
        'untouched_inputs': all((game / name).read_bytes() == raw for name, raw in inputs.items()),
        'additional_objects': {
            path.relative_to(game).as_posix(): {'sha256': digest(path.read_bytes()), 'size': path.stat().st_size}
            for path in game.rglob('*') if path.is_file()
            and path not in (executable, log) and path.relative_to(game) not in inputs
        },
    }


def main(survey, exe_path, lock, out, case_ids=(), all_cases=False, repeats=2):
    sys.path.insert(0, str(survey / 'harness'))
    from harness import shared_lock, wait_for_native_absence, check_lock

    source = survey / 'evidence/graphics-38-cases-20261117'
    registry = json.loads((source / 'cases.json').read_bytes())
    cases = {case['case_id']: case['original'] for case in registry['cases']}
    if len(cases) != 38:
        raise ValueError('Graphics case registry must contain 38 unique cases')
    selected = list(cases) if all_cases else list(case_ids or CASE_IDS)
    if not set(selected) <= cases.keys() or len(set(selected)) != len(selected):
        raise ValueError('Case IDs must be known and unique')
    if exe_path.name.lower() != 'emuera1824+v24.exe':
        raise ValueError('Use the pinned Emuera1824+v24.exe filename')
    exe = exe_path.read_bytes()
    if any(digest(exe) != cases[case_id]['native_executable_sha256'] for case_id in selected):
        raise ValueError('Native executable does not match all selected case pins')
    out.mkdir()
    records = {}
    with shared_lock(lock) as nonce:
        if wait_for_native_absence():
            raise RuntimeError('Existing Emuera process before run')
        for case_id in selected:
            original = cases[case_id]
            inputs = read_inputs(source, original)
            records[case_id] = []
            for iteration in range(1, repeats + 1):
                check_lock(lock, nonce)
                result = run_case(out / CASE_IDS.get(case_id, case_id) / str(iteration),
                                  original, inputs, exe_path, exe)
                records[case_id].append(result)
                print(case_id, iteration, result['matches_historical_native_repeats'],
                      result['receipt']['outcome'], flush=True)
                if wait_for_native_absence():
                    raise RuntimeError('Existing Emuera process after run')
                (out / 'report.json').write_text(json.dumps(records, indent=2) + chr(10), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('native', type=Path)
    parser.add_argument('lock_dir', type=Path)
    parser.add_argument('out', type=Path)
    cases = parser.add_mutually_exclusive_group()
    cases.add_argument('--case', action='append', default=[])
    cases.add_argument('--all', action='store_true')
    parser.add_argument('--repeat', type=int, choices=(1, 2), default=2)
    args = parser.parse_args()
    main(*(path.resolve() for path in (args.survey, args.native, args.lock_dir, args.out)),
         case_ids=args.case, all_cases=args.all, repeats=args.repeat)
