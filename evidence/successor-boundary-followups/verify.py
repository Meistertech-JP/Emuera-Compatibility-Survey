"""Check recorded inputs, raw streams, historical verdicts and observed markers."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(__file__).with_name('index.json')
doc = json.loads(DATA.read_bytes())
rows = json.loads((ROOT/'results/survey.json').read_bytes())['main_scenarios']
verdict = {r['case_id']:r['scenario_verdict'] for r in rows}
assert len(verdict)==len(rows)==2898

def checked(ref):
    path = (ROOT/ref['path']).resolve()
    assert path.is_relative_to(ROOT)
    data = path.read_bytes()
    if len(data)!=ref['bytes'] or hashlib.sha256(data).hexdigest()!=ref['sha256']:
        raise ValueError(ref['path'])
    return data

for case, row in doc['cases'].items():
    for ref in row['inputs'].values():
        checked(ref)
    logs = [(ref['label'],checked(ref).decode(ref['encoding'])) for ref in row['streams']]
    native = [text for label,text in logs if label.startswith('Emuera')]
    public = [text for label,text in logs if label.startswith('PyEmuera 3.0.0')]
    current = [text for label,text in logs if label.startswith('PyEmuera 3.1.0.dev1')]
    assert native and public and len(current)==2
    if case.startswith('CONVERT'):
        assert 'ARG2 COUNT=1 ORDER=2' in native[0] and 'ARG2 COUNT=1 ORDER=2' in current[0]
        assert any('ARG2 COUNT=2 ORDER=12' in text for text in public)
        assert 'SLICE_RADIX.ERB:9: E_ARGUMENT' in current[1] and row['current_exit_code']==1
    elif case.startswith('UNICODE'):
        marks = ('PATTERN=', 'CTRL_', 'SUBSTRING', 'DONE_UNICODE_OBSERVER')
        trace = lambda text: [line for line in text.splitlines() if line.startswith(marks)]
        assert trace(native[0])==trace(native[1])==trace(public[0])==trace(current[0])
        assert trace(current[0])[-1]=='DONE_UNICODE_OBSERVER' and row['current_exit_code']==0
    else:
        op = case.removeprefix('VARSAVE207_').removesuffix('_STOP')
        assert '15行目でエラー' in native[0] and '現バージョンでは使えません' in native[0]
        assert f'SEARCHBOUND01.ERB:15: E_SOURCE_UNIMPLEMENTED: {op}' in current[1] and row['current_exit_code']==1
for parent, cases in doc['historical_parents'].items():
    assert verdict[parent]==('unverified' if parent.startswith('VARSAVE') else 'blocked')
    assert doc['by_case'][parent]['cases']==cases
    assert ('0 / 20' if parent.startswith('VARSAVE') else 'separate successor') in doc['by_case'][parent]['preview']

current = json.loads(DATA.with_name('f034-readback.json').read_bytes())
assert current['engine_sha256'] == 'f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5'
expected_cases = {cases[0] for parent, cases in doc['historical_parents'].items()
                  if parent.startswith(('CONVERT', 'UNICODE'))}
assert set(current['cases']) == expected_cases
assert current['python_flags'] == ['-I', '-B', '-X', 'utf8']
for case, run in current['cases'].items():
    row = doc['cases'][case]
    assert run['inputs'] == row['inputs'] and run['exit_code'] == row['current_exit_code']
    assert run['arguments'] == [*row['current_flags'], '.'] and run['stdin_hex'] == ''
    assert set(run['streams']) == {'stdout', 'stderr'}
    for channel, stream in run['streams'].items():
        [previous] = [ref for ref in row['streams'] if ref['label'] == 'PyEmuera 3.1.0.dev1 ' + channel]
        assert stream['archived_member'] == previous['path']
        assert stream['sha256'] == previous['sha256'] and stream['bytes'] == previous['bytes']
        checked(previous)
print(f'PASS {len(current["cases"])} successor runs on f034, both output streams identical')
print(f'PASS {len(doc["cases"])} reached cases; {len(doc["by_case"])} case panels; VARSAVE post-command 0/20')


original_group = 'evidence/blocked-historical-inputs-20261127/'
original_inputs = json.loads((ROOT / original_group / 'index.json').read_bytes())['cases']
original = json.loads((ROOT / original_group / 'original-observer-stops.json').read_bytes())
assert set(original['cases']) == {case for case in doc['historical_parents']
                                 if case.startswith(('CONVERT', 'UNICODE'))}
completed = 0
for case, evidence in original['cases'].items():
    assert verdict[case] == evidence['historical_verdict'] == 'blocked'
    assert evidence['original_runs'].keys() == original_inputs[case]['runs'].keys()
    for mode, run in evidence['original_runs'].items():
        if not run.get('packaged_streams'):
            assert case.startswith('CONVERT') and mode == 'native-02'
            assert run['completed_receipt_in_frozen_archive'] is False
            continue
        inputs = original_inputs[case]['runs'][mode]
        assert run['inputs_sha256'] == {name: item['sha256'] for name, item in inputs.items()}
        for item in inputs.values():
            checked(dict(item, path=original_group + item['file']))
        logs = {}
        for name, stream in run['packaged_streams'].items():
            archived = run['receipts_and_streams'][name]
            assert stream['sha256'] == archived['sha256'] and stream['bytes'] == archived['size']
            logs[name] = checked(stream).decode(stream['encoding']).splitlines()
        native = mode.startswith('native')
        expected_engine = ('14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964' if native
                           else '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35')
        assert run['engine_sha256'] == expected_engine
        stdout = logs['emuera.log' if native else 'stdout.bin']
        convert = case.startswith('CONVERT')
        prefixes = ('ARG1 ', 'ARG2 ') if convert else ('CTRL_A=', 'CTRL_B=')
        assert [line for line in stdout if line.startswith(prefixes)] == run['observations']
        assert run['diagnostic'] in logs['emuera.log' if native else 'stderr.bin']
        stop = run['stop_line']
        if native:
            assert any(f'の{stop}行目でエラー' in line for line in stdout)
        else:
            assert f':{stop}:' in run['diagnostic']
        assert stop == ((25 if native else 18) if convert else 12)
        completed += 1
assert completed == 5
print(f'PASS {completed} original stopped runs; historical and successor observations checked separately')
