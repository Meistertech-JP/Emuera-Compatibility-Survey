"""Verify scoped operator follow-ups from the archived fixtures and logs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
NATIVE_SHA = '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
PUBLIC_SHA = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
RUNS = {'native-01': NATIVE_SHA, 'native-02': NATIVE_SHA, 'public-01': PUBLIC_SHA}


def load(path):
    return json.loads((ROOT / path).read_bytes())


def checked(path, expected):
    target = (ROOT / path).resolve()
    if not target.is_relative_to(ROOT):
        raise ValueError(f'Unsafe evidence path: {path}')
    raw = target.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'Changed evidence: {path}')
    return raw


def verify_fixture_change(original, corrected, changes):
    patched = original.splitlines(keepends=True)
    for change in changes:
        n = change['line'] - 1
        raw = patched[n]
        code = raw.rstrip(b'\r\n')
        before = change['before'].encode('utf-8')
        after = change['after'].encode('utf-8')
        if code != before or after != before.replace(b'STRLENU(', b'STRLENSU('):
            raise ValueError(f'Unexpected observer change at line {n + 1}')
        patched[n] = after + raw[len(code):]
    if b''.join(patched) != corrected:
        raise ValueError('Observer change list does not account for every byte')


def read_log(raw, native):
    return raw.decode('utf-16' if native else 'cp932').splitlines()


def continuous(verdicts):
    followup = load('evidence/opcont262-followup/index.json')
    folder = 'evidence/opcont268-historical'
    archive = load(f'{folder}/index.json')
    if set(archive['runs']) != set(RUNS):
        raise ValueError('Unexpected continuous runs')
    logs = {}
    for run, data in archive['runs'].items():
        if data['engine_sha256'] != RUNS[run]:
            raise ValueError(f'Engine mismatch: {run}')
        for name, pair in followup['inputs_by_run'][run].items():
            original = checked(pair['original_path'], pair['original_sha256'])
            corrected = checked(pair['followup_path'], pair['followup_sha256'])
            supplied = data['inputs'][name]
            if checked(f'{folder}/{supplied["file"]}', supplied['sha256']) != corrected:
                raise ValueError(f'Execution input mismatch: {run}/{name}')
            if name == 'ERB/REVIEW.ERB':
                verify_fixture_change(original, corrected, followup['observer_changes'])
            elif original != corrected:
                raise ValueError(f'Unexpected change: {run}/{name}')
        output = data['output']
        logs[run] = read_log(checked(f'{folder}/{output["file"]}', output['sha256']),
                             run.startswith('native-'))
    result = {}
    for original, pair in followup['cases'].items():
        cid = pair['case_id']
        row = archive['cases'][cid]
        observations = {}
        for run, lines in logs.items():
            start = row['first_line_1_based'][run] - 1
            chunk = lines[start:start + row['line_count'][run]]
            selected = [line for line in chunk if line.startswith('C262 ')]
            order = [line for line in chunk if line.startswith('EVENT ')]
            if selected != row['selected_lines'][run] or order != row['helper_order'][run]:
                raise ValueError(f'Continuous case extraction differs: {cid}/{run}')
            if not selected[0].endswith(' BEFORE') or not selected[-1].endswith(' DONE'):
                raise ValueError(f'Continuous case has incomplete markers: {cid}/{run}')
            observations[run] = (selected, order)
        result[original] = result_for(original, cid, observations, row['historical_verdict'],
                                      verdicts, 'reached')
    return result


def result_for(original, followup, observations, expected, verdicts, scope):
    a, b, p = (observations[run] for run in RUNS)
    if a != b:
        raise ValueError(f'Native repeats differ: {followup}')
    conclusion = 'matched_scoped' if a == p else 'different_scoped'
    if conclusion != expected or verdicts[followup] != conclusion:
        raise ValueError(f'Saved conclusion differs: {followup}')
    return {'original_verdict': verdicts[original], 'followup': followup,
            'followup_verdict': conclusion, 'observation_scope': scope}


def isolated(verdicts):
    archive = load('evidence/opretry267-historical/index.json')
    result = {}
    for cid, row in archive['cases'].items():
        original = row['original_case_id']
        for name, pair in row['inputs'].items():
            earlier = row['original_inputs'][name]
            a = checked(earlier['path'], earlier['sha256'])
            b = checked(pair['path'], pair['sha256'])
            if name == 'ERB/REVIEW.ERB':
                verify_fixture_change(a, b, row['observer_changes'])
            elif a != b:
                raise ValueError(f'Unexpected change: {cid}/{name}')
        observations = {}
        comparison = row['comparison']
        for run, pin in RUNS.items():
            entry = row['runs'][run]
            if entry['engine_sha256'] != pin:
                raise ValueError(f'Engine mismatch: {cid}/{run}')
            saved = {name: checked(ref['path'], ref['sha256'])
                     for name, ref in entry['outputs'].items()}
            native = run.startswith('native-')
            text = read_log(saved['emuera.log' if native else 'verified.stdout.bin'], native)
            markers = [line for line in text if line.startswith(('REVIEW ', 'EVENT '))]
            engine = 'native' if native else 'public'
            diagnostic = ('\n'.join(text) if native else
                          '\n'.join(read_log(saved['verified.stderr.bin'], False)))
            match = re.search(r'REVIEW\.ERBの(\d+)行目でエラー' if native else
                              r'REVIEW\.ERB:(\d+): (E_[A-Z_]+):', diagnostic)
            fault = int(match[1]) if match else None
            done = any(line.startswith('REVIEW DONE ') for line in markers)
            observed = 'OBSERVED_DONE' if done and not match else 'OBSERVED_TARGET_ERROR' if match and not done else None
            if (markers != comparison[f'{engine}_markers'] or fault != comparison[f'{engine}_first_fault_line']
                    or observed != comparison[f'{engine}_status'] or observed != entry['status']
                    or (not native and (match[2] if match else None) != comparison['public_error_code'])):
                raise ValueError(f'Isolated case observation differs: {cid}/{run}')
            observations[run] = (markers, fault)
        scope = 'uncalled_body_excluded' if cid.endswith('-uncalled') else 'reached'
        result[original] = result_for(original, cid, observations, row['historical_verdict'], verdicts, scope)
    return result


if __name__ == '__main__':
    verdicts = {row['case_id']: row['scenario_verdict'] for row in load('results/survey.json')['main_scenarios']}
    related = load('results/related-case-observations.json')
    shared_run, separate_runs = continuous(verdicts), isolated(verdicts)
    if len(shared_run) != 33 or len(separate_runs) != 10:
        raise ValueError('Unexpected case count for archived runs')
    cases = {**shared_run, **separate_runs}
    if len(cases) != 43 or sum(x['observation_scope'] == 'uncalled_body_excluded' for x in cases.values()) != 5:
        raise ValueError('Unexpected follow-up population')
    if any(related[original]['cases'] != [row['followup']] for original, row in cases.items()):
        raise ValueError('Archived follow-up differs from the related case reference')
    print(json.dumps({'counts': dict(Counter(x['followup_verdict'] for x in cases.values())),
                      'cases': cases}, indent=2))
