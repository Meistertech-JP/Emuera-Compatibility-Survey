"""Recheck selected historical observations from bundled input and raw output bytes."""
import argparse
import ast
from base64 import b64decode
from datetime import datetime
from functools import cache
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import runpy

ROOT = Path(__file__).resolve().parents[1]
COLLECTION_INDEX = json.loads((ROOT / 'harness/historical-observation-collections.json').read_bytes())
COLLECTIONS = COLLECTION_INDEX['collections']
BATCH_COLLECTIONS = COLLECTION_INDEX['batch_collections']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_asset(root, asset):
    name = PurePosixPath(asset['file'])
    require(not name.is_absolute() and '..' not in name.parts and '\\' not in asset['file'],
            'Invalid asset path')
    file = (root / name).resolve(strict=True)
    require(file.is_relative_to(root.resolve()), 'Asset leaves evidence directory')
    raw = file.read_bytes()
    require(sha256(raw).hexdigest() == asset['sha256'], f'Asset hash mismatch: {name}')
    return raw


def check_clock(observation, logs):
    samples = observation['samples_by_run']
    require(set(samples) == {'native-01', 'native-02', 'public-01'}, 'Invalid run collection')
    for mode, log in zip(('native-01', 'native-02', 'public-01'), logs, strict=True):
        lines = log.splitlines()
        require(lines[-1:] == ['CASE199_DONE'], 'Clock run did not reach end marker')
        for key, sample in samples[mode].items():
            value = sample['raw_value']
            require(lines.count(f'{key}={value}') == 1, f'Missing or duplicated clock sample: {key}')
            bounds = sample['constraint_check']
            if key.startswith(('MS', 'SEC')):
                require(value.isascii() and value.isdecimal(), 'Invalid integer clock sample')
                valid = bounds['exact_integer_host_lower'] <= int(value) <= bounds['exact_integer_host_upper']
            else:
                times = key.startswith('TIMES')
                fmt = '%Y/%m/%d %H:%M:%S' if times else '%Y%m%d%H%M%S%f'
                pattern = r'\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}' if times else r'\d{17}'
                require(re.fullmatch(pattern, value, re.ASCII) is not None, 'Invalid clock sample format')
                time = datetime.strptime(value, fmt)
                valid = (datetime.fromisoformat(bounds['quantized_host_lower']) <= time
                         <= datetime.fromisoformat(bounds['quantized_host_upper']))
            require(valid, f'Clock sample outside its recorded run bracket: {mode}/{key}')
    return 'live-clock format and per-run bracket'


def check_conversion(observation, logs):
    require(len(logs) == 3 and logs[0] == logs[1] == logs[2], 'Conversion log mismatch')
    markers = observation['conditions']
    require(len(markers) == 2 and logs[0].splitlines()[-1:] == ['DONE'], 'Incomplete conversion observations')
    for row in markers:
        line = row['observed_line']
        require(line.startswith(row['marker'] + ' COUNT=1 RESULT=') and logs[0].splitlines().count(line) == 1,
                'Conversion marker or helper count mismatch')
    return 'two conversion markers, helper count, RESULT and RESULTS'


def check_html(case, logs):
    def selected(lines, fields):
        result = {}
        for index, line in enumerate(lines):
            match = re.match(r'OBS224 ([A-Z_]+)=\[(.*)', line)
            if not match or match[1] not in fields:
                continue
            key, value = match.groups()
            require(key not in result, f'Duplicate HTML readback field: {key}')
            if fields[key].startswith('<'):
                # These selected fields are HTML serializer output. The original
                # observer joins only those fields at the exporter's visual wraps.
                for continuation in lines[index + 1:]:
                    if value.endswith(']') or continuation.startswith(('OBS224 ', 'DONE224')):
                        break
                    value += continuation
            require(value.endswith(']'), f'Unterminated HTML readback field: {key}')
            result[key] = value[:-1]
        return result

    observations = case['observations']['observations']
    require(len(logs) == 3 and logs[0] == logs[1], 'Native HTML repeat differs')
    for mode, log in zip(('native-01', 'native-02', 'public'), logs, strict=True):
        lines = log.splitlines()
        recorded = observations[mode]
        require(any(line.startswith('DONE224') for line in lines), 'HTML completion marker missing')
        require(selected(lines, recorded['fields']) == recorded['fields'], 'HTML readback field mismatch')
        require([line for line in lines if line.startswith(('OBS224 STATE ', 'OBS224 EVAL '))] == recorded['state_eval_lines'],
                'HTML evaluation state mismatch')
        require(all(line in lines for line in recorded['payload_physical_rows']), 'HTML payload row missing')
    require(observations['native-01'] == observations['public'], 'Selected HTML observations differ')
    return 'HTML readback fields, payload rows and evaluation state'


def check_tooltip(case, native, logs, cli):
    observation = case['observations']
    require(len(native) == 2 and native[0] == native[1], 'Native tooltip repeat differs')
    lines = native[0].splitlines()
    if 'result_markers' in observation:
        require(logs == [native[0]] and lines[-1:] == ['DONE227'], 'Tooltip success observation mismatch')
        require([line for line in lines if re.match(r'^O[01] ', line)] == observation['result_markers'],
                'Tooltip setter markers mismatch')
        return 'tooltip setter evaluation and result markers'

    line, body = observation['stop_line'], observation['error_body']
    require(not logs and 'DONE227' not in lines, 'Unexpected completion of tooltip diagnostic case')
    require(f'SEARCHBOUND01.ERBの{line}行目でエラーが発生しました:Emuera1824+v24' in lines,
            'Native tooltip stop line mismatch')
    require(f'エラー内容：{body}' in lines, 'Native tooltip error mismatch')
    expected = f"ERB/SEARCHBOUND01.ERB:{line}: {observation['cli_error_code']}: {body}"
    require(cli['stderr'].splitlines()[:1] == [expected], 'PyEmuera tooltip diagnostic mismatch')
    return 'tooltip stop line and error body'


def check_sprite(case, native, cli):
    require(len(native) == 2 and native[0] == native[1], 'Native sprite repeat differs')
    require('DONE221' in native[0] and 'DONE221' not in cli['stdout'], 'Sprite completion boundary mismatch')
    for row in case['native_observations']:
        marker = re.escape(row['marker'])
        match = re.search(rf'^{marker} (.+?)(?=\r?\n(?:※|O0|DONE))', native[0], re.M | re.S)
        require(match is not None, 'Native sprite marker missing')
        fields = re.sub(r'\r?\n', '', match[1])
        values = {key: int(value) for key, value in re.findall(r'([A-Z_]+)=(-?\d+)', fields)}
        require(values == row['state'] and f"RS=[{row['RESULTS']}]" in fields, 'Native sprite state mismatch')
    diagnostic = case['pyemuera_observation']['diagnostic_code']
    require(diagnostic in {'E_LOAD', 'E_FUNCTION'} and f': {diagnostic}: ' in cli['stderr'].splitlines()[0],
            'PyEmuera sprite diagnostic mismatch')
    return 'sprite state, argument order and PyEmuera stop diagnostic'


def check_unicode(case, native, public):
    require(len(public) in (1, 2) and len(native) == len(public) * 2, 'Invalid Unicode run count')
    grouped = [public[position].splitlines() for position in range(len(public))]
    for position, lines in enumerate(grouped):
        require(native[position * 2:position * 2 + 2] == [public[position]] * 2,
                'Unicode output differs across repeat or engine')
        require(lines[-1:] == ['DONE'], 'Unicode completion marker missing')
    for row in case['case_markers']:
        position = 1 if row['scope'] == 'actual FORM evaluation' else 0
        require(position < len(grouped) and grouped[position].count(row['selected_line']) == 1,
                'Unicode output marker missing or duplicated')
    return 'Unicode values and helper effects by invocation form'


def check_bit(case, native, public):
    require(len(native) == 2 and native[0] == native[1] and len(public) == 1, 'Invalid bit-operation runs')
    left, right = native[0].splitlines(), public[0].splitlines()
    require(left[-1:] == right[-1:] == ['DONE'], 'Bit-operation completion marker missing')
    require(len(case['case_markers']) == 4, 'Incomplete bit-operation marker set')
    for row in case['case_markers']:
        require(left.count(row['native']) == right.count(row['py']) == 1, 'Bit-operation marker mismatch')
        require(row['native'].partition(' COUNT=')[0] == row['py'].partition(' COUNT=')[0],
                'Bit-operation result values differ')
        require((row['native'] == row['py']) == row['equal'] == (case['historical_verdict'] == 'matched_scoped'),
                'Bit-operation evaluation comparison differs from the case verdict')
    return 'bit/POWER/SWAP results and evaluation count and order'


def matching_log_lines(native, public):
    require(len(native) == 2 and len(public) == 1, 'Expected two Native logs and one PyEmuera log')
    values = [log.splitlines() for log in (*native, *public)]
    require(values[0] == values[1] == values[2], 'Selected run logs differ')
    return values[0]


def require_markers(lines, markers):
    positions = []
    for marker in markers:
        require(lines.count(marker) == 1, 'Expected exactly one marker: ' + marker)
        positions.append(lines.index(marker))
    require(positions and positions == sorted(set(positions)), 'Expected ordered, distinct markers')


def check_shared_case(case_id, case, native, public):
    lines = matching_log_lines(native, public)
    if case_id.startswith('PUTFORM217_'):
        state = case['state_snapshot']
        marker = (f"{state['phase']}=[{state['savedata_text']}] R={state['RESULT']} "
                  f"RS=[{state['RESULTS']}] C={state['helper_count']} T={state['helper_trace']}")
        require(marker == case['observed_line'], 'PUTFORM checkpoint does not match indexed state')
        require_markers(lines, [marker])
        return 'PUTFORM text, RESULT/RESULTS and helper trace'
    if case_id.startswith('INTCMP_'):
        markers = case['case_markers']
        require(len(markers) == 6, 'Expected six integer comparisons')
        require_markers(lines, [row['observed_line'] for row in markers])
        return 'six integer comparison results and operand effects'
    if case_id.startswith('SAVELOADDELETE203_'):
        require_markers(lines, case['observation']['observed_lines'])
        require(lines[-1:] == ['DONE'], 'Save/load/delete completion marker missing')
        return 'save/load/delete markers, restored values and callbacks in the recorded scope'
    markers = []
    for row in case['observation']['case_markers']:
        fields = row['expected']
        markers.append(f"{row['marker']}|VALUE=[{fields['value']}]|COUNT={fields['count']}"
                       f"|ORDER={fields['order']}|RESULT={fields['result']}")
    require_markers(lines, markers)
    require(lines[-1:] == ['C187_DONE'], 'String-form completion marker missing')
    return 'STRJOIN/STRFORM values, helper order and RESULT'


def check_random_roundtrip(case, native, public):
    seeds = case['observation']['seed_runs']
    require(len(seeds) == len(public) == 5 and len(native) == len(seeds)*2, 'Expected five seed runs')
    for position, run in enumerate(seeds.values()):
        lines = matching_log_lines(native[position*2:position*2+2], [public[position]])
        require(lines[-1:] == ['DONE'] and 'RG SIZE=625' in lines, 'Incomplete RNG run')
        for table, prefix in (('initial_randdata', 'RS'), ('final_randdata', 'RT')):
            values = {}
            for line in lines:
                if line.startswith(prefix+' '):
                    matched = re.fullmatch(rf'{prefix} I=(\d+) V=(-?\d+)', line)
                    require(matched is not None and int(matched[1]) == len(values), 'Invalid RNG slot rows')
                    values[matched[1]] = int(matched[2])
            require(len(values) == 625, 'Incomplete RNG slot table')
            raw = (json.dumps(values, separators=(',', ':')) + '\n').encode('utf8')
            require(sha256(raw).hexdigest() == run[table+'_sha256'], 'RNG state differs from the recorded digest')
        require(len(run['draws']) == 8, 'Incomplete RNG draw records')
        markers = []
        for draw in run['draws']:
            require(draw['before'] == draw['restored'], 'Restored draw differs')
            markers.append(f"RR I={draw['i']} BEFORE={draw['before']} RESTORED={draw['restored']}")
        require_markers(lines, markers)
    return 'five seed runs, RNG state tables and draws before and after restore'


def verify_search(case_id, observations, logs):
    marker = re.search(r'N4_.+_R[0-3]$', case_id)[0]
    states = {}
    for mode, text in logs.items():
        selected = {}
        for tag in ('INIT', 'BEFORE', 'ARG', 'AFTER', 'ARRAY', 'EVAL', 'FOLLOW'):
            selected[tag] = [line for line in text.splitlines()
                             if re.match(rf'^{tag} {re.escape(marker)}(?: |$)', line)]
        require(selected == observations[mode], f'{case_id}: {mode} observation markers differ')
        states[mode] = {
            'helper_order': [int(re.search(r'SLOT=(\d+)', line)[1]) for line in selected['ARG']],
            'continued': bool(selected['FOLLOW']),
        }
    require(states['native-01'] == states['native-02'], 'Native search repeats differ')
    require(states['native-01'] != states['public-01'], 'Recorded search difference absent')
    return "numeric search state, helper order and continuation"


def verify_string(observations, logs):
    for mode, text in logs.items():
        saved = observations[mode]
        for phase in ('before', 'trace', 'after'):
            for block in saved[phase]:
                require(text[block['char_start']:block['char_end']] == block['raw_block'],
                        f'{mode}: recorded {phase} block differs')
        observed_order = [int(re.search(r'ARG=(\d+)', block['raw_block'].replace('\r\n', ''))[1])
                          for block in saved['trace']]
        require(observed_order == saved['helper_argument_order'], f'{mode}: helper order differs')
        if saved['stop'] and saved['stop']['stream'] == 'native_log':
            require(saved['stop']['first_diagnostic'] in text, f'{mode}: Native diagnostic differs')
    return "string method state, helper order and available Native diagnostics"


def verify_unicode_units(case_id, case, logs):
    marker = case_id.removeprefix('UCUNIT_20261116_')
    pattern = re.compile(rf'^(BEFORE|AFTER|ARG|UNITS|RAW) {re.escape(marker)}(?: |$)')
    raw_render = {}
    for mode, text in logs.items():
        lines = text.splitlines()
        selected = [line for line in lines if pattern.match(line)]
        require(selected == case['markers'][mode], f'{mode}: Unicode unit markers differ')
        require(f'BEFORE {marker}' in selected and any(line.startswith(f'AFTER {marker} ') for line in selected),
                f'{mode}: target boundaries missing')
        require(sum(line.startswith('DONE ') for line in lines) == 1, f'{mode}: completion marker missing')
        raw_render[mode] = [line for line in selected if line.startswith('RAW ')]
        require(len(raw_render[mode]) == 1, f'{mode}: raw rendering marker missing')
    require(logs['native-01'] == logs['native-02'], 'Native Unicode unit repeats differ')
    require((raw_render['native-01'] != raw_render['public-01']) ==
            case['comparison']['direct_render_difference'], 'Recorded direct rendering difference disagrees')
    return 'Unicode unit markers, direct rendering and continuation'


def check_shared_markers(case_id, case, native, public):
    require(len(native) == 2 and len(public) == 1 and native[0] == native[1] == public[0],
            'Saved OUTPUTLOG streams differ')
    lines = native[0].splitlines()
    recorded = case['observations']
    if case_id.startswith('STYLEBOUND_'):
        require(len(recorded) == 3 and lines[-1:] == ['DONE'], 'Incomplete string style observation')
        for row in recorded:
            require(row['native_result'] == row['py_result'], 'Recorded string style results differ')
            require(lines.count(f"{row['marker']}={row['native_result']}") == 1, 'String style marker differs')
        return 'case or width conversion results'
    if case_id.startswith('DECLMOD171_'):
        require(lines[-1:] == ['DM171_DONE'] and recorded, 'Incomplete declaration observation')
        require(all(lines.count(value) == 1 for value in recorded), 'Declaration state marker differs')
        return 'constant or global declaration state'
    require(lines[-1:] == ['DONE'] and lines.count(recorded['observed_line']) == 1,
            'GROUPMATCH result, order or completion marker differs')
    require(any(line.startswith(recorded['continuation_seen']) for line in lines), 'GROUPMATCH did not continue')
    return 'GROUPMATCH result, argument order and continuation'


def check_invocation_markers(case_id, case, native, public):
    require(len(native) == 2 and len(public) == 1 and native[0] == native[1],
            'Missing or unequal Native repeats')
    native_lines = native[0].splitlines()
    public_lines = public[0].splitlines()
    require(native_lines[-1:] == public_lines[-1:] == ['DONE'], 'Invocation run did not reach DONE')
    family, suffix = case_id.split('_', 1)
    context = None
    if family.endswith('INVOKE'):
        context = 'EXPR' if suffix.endswith('EXPR') else 'CMD'
        require(suffix.endswith(context), 'Invalid invocation context')
        suffix = suffix.removesuffix(context)
    seen = set()
    all_equal = True
    for entry in case['case_markers']:
        condition = entry['condition']
        marker = condition['marker']
        require(marker not in seen and condition['function'] == suffix and condition.get('context') == context,
                'Marker is duplicated or bound to the wrong target or invocation form')
        seen.add(marker)
        n_rows = [line for line in native_lines if line.startswith(marker + ' ')]
        p_rows = [line for line in public_lines if line.startswith(marker + ' ')]
        require(n_rows == [entry['Native']] and p_rows == [entry['PyEmuera']], f'{marker}: result trace differs')
        equal = n_rows == p_rows
        require(equal == entry['equal'], f'{marker}: recorded equality disagrees')
        if family == 'CHARLOOKUPINVOKE':
            require(n_rows[0].partition(' COUNT=')[0] == p_rows[0].partition(' COUNT=')[0],
                    f'{marker}: result prefix differs')
        all_equal = all_equal and equal
    require(seen and case['historical_verdict'] == ('matched_scoped' if all_equal else 'different_scoped'),
            'Invocation verdict does not follow from the selected observations')
    return 'selected results, helper evaluation traces and continuation'


def check_text_encoding_markers(case_id, case, native, public, cli):
    require(len(native) == 2 and len(public) == 1 and native[0] == native[1],
            'Missing or unequal Native repeats')
    native_lines, public_lines = native[0].splitlines(), public[0].splitlines()
    require(native_lines[-1:] == ['DONE'], 'Native comparator did not reach DONE')
    markers = case['compared_markers']
    if case_id.startswith('METHODTEXT_'):
        require(native[0] == public[0] and case['historical_verdict'] == 'matched_scoped',
                'Saved method log or verdict differs')
        require(markers, 'No selected method markers')
        for row in markers:
            text = b64decode(row['marker_utf8_base64'], validate=True).decode('utf-8')
            require(row['function'] == case_id.removeprefix('METHODTEXT_')
                    and text.startswith(row['marker_id'] + ' ') and native_lines.count(text) == 1,
                    'Method marker bound to wrong result or function')
        return 'command-form result, destinations, helper order and continuation'

    output = {'native-01': native_lines, 'native-02': native[1].splitlines(), 'py': public_lines}
    stops = {}
    diagnostic_seen = False
    for row in markers:
        route = row['route']
        if route == 'py-stderr':
            require(not diagnostic_seen and cli['stderr'].strip() == row['diagnostic'].strip()
                    and 'E_ARITH:' in cli['stderr'], 'Saved arithmetic stop diagnostic differs')
            diagnostic_seen = True
        else:
            matches = [line for line in output[route] if line.startswith('AFTER ')]
            if row['reachable']:
                expected = b64decode(row['marker_utf8_base64'], validate=True).decode('utf-8')
                require(matches == [expected] and output[route][-1:] == ['DONE'],
                        f'{route}: result trace or continuation differs')
            else:
                require(not matches and 'DONE' not in output[route] and 'BEFORE' in output[route],
                        f'{route}: failed-before-result boundary differs')
            require(route not in stops, f'{route}: duplicate result record')
            stops[route] = matches
    require(stops.keys() == output.keys(), 'Missing route in encoding comparison')
    require(diagnostic_seen == (not stops['py']), 'Missing or unexpected arithmetic stop diagnostic')
    verdict = 'matched_scoped' if stops['native-01'] == stops['py'] else 'different_scoped'
    require(case['historical_verdict'] == verdict, 'Encoding verdict does not follow from the selected output')
    return 'encoding result, evaluation order and arithmetic stop boundary'


@cache
def auto_expression_replay():
    path = 'evidence/auto-expression29-replay/run.json'
    manifest = json.loads((ROOT / 'manifests/public-file-set.json').read_bytes())
    entries = {row['path']: row for row in manifest['files'] if row['root'] == 'repo'}
    record = json.loads(batch_asset(ROOT, entries[path]))
    require(record['cli_invocation'] == ['-I', '-X', 'utf8', '<pyz>', '--debug', '.']
            and record['cli_stdin_hex'] == '', 'Unexpected expression-batch replay invocation')
    live_native = batch_asset(ROOT, record['native_replay'])
    require(record['native_outcome'] == 'forced_termination'
            and sha256(live_native).hexdigest() == record['shared_outputlog_sha256'],
            'Unexpected Native expression-batch completion or log')
    require(all(batch_asset(ROOT, ref) == live_native for ref in record['saved_native']),
            'Native expression-batch replay differs from the saved log')
    for ref in record['saved_public']:
        batch_asset(ROOT, ref)
    streams = [live_native.decode('utf-16').splitlines()]
    for run in record['cli_replays'].values():
        require(run['exit'] == 0, 'Expression-batch CLI replay did not complete')
        streams.append(batch_asset(ROOT, run['stdout']).decode('utf-8-sig').splitlines())
        batch_asset(ROOT, run['stderr'])
    require(len(streams) == 3, 'Expected Native and two CLI replays')
    return record, streams


def check_auto_expression(group, case_id, case):
    record, streams = auto_expression_replay()
    original = {asset['file']: asset['sha256'] for asset in case['inputs']}
    for ref in record['inputs'].values():
        batch_asset(ROOT, ref)
        relative = Path(ref['path']).relative_to(group.relative_to(ROOT)).as_posix()
        require(original[relative] == ref['sha256'], 'Original and replay inputs disagree')
    for refs in case['outputs'].values():
        for ref in refs:
            raw = read_asset(group, ref)
            if ref['file'].endswith('/emuera.log'):
                require(sha256(raw).hexdigest() == record['shared_outputlog_sha256'],
                        'Original expression-batch log differs from replay')
    expected = case['observations']['native_01']
    require(expected == case['observations']['native_02'] == case['observations']['pyemuera'],
            'Original expression-batch observations differ')
    prefix = f'ZZBATCH_{case_id}_'
    fields = ('value', 'result0', 'result1', 'results')
    wanted = [prefix + 'BEGIN', *(f'{prefix}OBS_{field}=[{expected[field]}]' for field in fields),
              prefix + 'END']
    require(wanted == case['observed_markers'], 'Expression-batch marker registry differs')
    for stream in streams:
        rows = [line for line in stream if line.startswith(prefix)]
        require(rows == wanted, f'Expression-batch replay observations differ for {case_id}')
    return 'Archived fixture, Native and CLI replay markers, value, RESULT and RESULTS'


def verify_case(group, codecs, case_id, case):
    for asset in case['inputs']:
        read_asset(group, asset)
    if case_id.startswith('AUTO_V2_EXPR_'):
        return check_auto_expression(group, case_id, case)
    if case_id.startswith(('FIND_NUMERIC_SIZE4_20261116_N4_', 'STRING_METHOD_NEXT_', 'UCUNIT_20261116_')):
        logs = {}
        for engine in ('Emuera', 'PyEmuera'):
            for asset in case['outputs'][engine]:
                path = asset['file']
                mode = PurePosixPath(path).parent.name
                if path.endswith('/stderr.bin'):
                    read_asset(group, asset)
                    continue
                require(mode not in logs, f'Duplicate saved log for {mode}')
                logs[mode] = read_asset(group, asset).decode(codecs[f'evidence/{group.name}/{path}'])
        require(set(logs) == set(case['markers']), 'Saved log modes differ from the recorded observation modes')
        if case_id.startswith('FIND_NUMERIC_SIZE4_'):
            return verify_search(case_id, case['markers'], logs)
        if case_id.startswith('UCUNIT_20261116_'):
            return verify_unicode_units(case_id, case, logs)
        return verify_string(case['markers'], logs)
    native, public, cli = [], [], {}
    for engine, destination in (('Emuera', native), ('PyEmuera', public)):
        for asset in case['outputs'][engine]:
            path = asset['file']
            text = read_asset(group, asset).decode(codecs[f'evidence/{group.name}/{path}'])
            if path.endswith('/emuera.log'):
                destination.append(text)
            else:
                stream = path.rsplit('.', 2)[-2]
                cli[stream] = text
    if case_id.startswith('CLOCKLIVE199_'):
        return check_clock(case['observation'], native + public)
    if case_id.startswith('METHODCONVERT_'):
        return check_conversion(case['observation'], native + public)
    if case_id.startswith('HTMLPRINT224_'):
        return check_html(case, native + public)
    if case_id.startswith('TOOLTIP227_'):
        return check_tooltip(case, native, public, cli)
    if case_id.startswith('SPRITEPOS221_'):
        return check_sprite(case, native, cli)
    if case_id.startswith('UNICODETEXT189_'):
        return check_unicode(case, native, public)
    if case_id.startswith('BITPOWERSWAP184_'):
        return check_bit(case, native, public)
    if case_id.startswith(('PUTFORM217_', 'INTCMP_', 'SAVELOADDELETE203_', 'STRINGFORM187_')):
        return check_shared_case(case_id, case, native, public)
    if case_id.startswith('RANDROUNDTRIP197_'):
        return check_random_roundtrip(case, native, public)
    if case_id.startswith(('STYLEBOUND_', 'DECLMOD171_', 'GROUPMATCH266_')):
        return check_shared_markers(case_id, case, native, public)
    if case_id.startswith(('CONFIGINVOKE_', 'CHARLOOKUPINVOKE_', 'LEVELINVOKE_', 'METHODGROUP_', 'METHODCOLORFORMAT_')):
        return check_invocation_markers(case_id, case, native, public)
    if case_id.startswith(('METHODTEXT_', 'ENCODEUNIORDER190_')):
        return check_text_encoding_markers(case_id, case, native, public, cli)
    raise ValueError(f'Unsupported case: {case_id}')


def batch_asset(group, reference):
    raw = read_asset(group, {'file': reference['path'], 'sha256': reference['sha256']})
    require(len(raw) == reference['size'], f"Saved asset size differs: {reference['path']}")
    return raw


def verify_printdata_case(group, batch, case):
    case_id = case['case_id']
    require(batch['case_ids'] == [case_id], 'Unexpected PRINTDATA case-to-batch binding')
    comparison = case['observation_points_and_comparison']['condition_comparison']
    fixture = batch['fixture_id']
    require(fixture == comparison['condition'], 'Unexpected PRINTDATA condition')
    modes = {mode['mode']: mode for mode in batch['modes']}
    require(len(batch['modes']) == 3 and set(modes) == {'native-01', 'native-02', 'public-01'},
            'Missing or repeated PRINTDATA execution modes')
    histories = {}
    input_pins = None
    for name, mode in modes.items():
        native = name.startswith('native')
        receipt = json.loads(batch_asset(group, mode['receipt_after']))
        require(receipt['mode'] == name and receipt['fixture'] == mode['fixture_id'] == fixture,
                f'{name}: receipt fixture or mode differs')
        pins = {item['relative_name']: sha256(batch_asset(group, item)).hexdigest() for item in mode['inputs']}
        require(pins == receipt['inputs_before'] == receipt['inputs_after'], f'{name}: saved inputs differ')
        if input_pins is None:
            input_pins = pins
        require(pins == input_pins, 'Inputs differ between saved runs')
        raw = batch_asset(group, mode['raw'])
        histories[name] = raw
        stream = 'emuera.log' if native else 'stdout.bin'
        require(sha256(raw).hexdigest() == receipt['outputs'][stream], f'{name}: output differs from the receipt')
        text = raw.decode('utf-16' if native else 'cp932')
        phase = {marker: re.search(rf'TARGET_{marker} {re.escape(fixture)}(?:\s|$)', text) is not None
                 for marker in ('BEFORE', 'AFTER')}
        side = 'native' if native else 'public'
        require(phase == comparison[side + '_phase'], f'{name}: target reach or continuation differs')
        diagnostic = text
        if not native:
            error = batch_asset(group, mode['stderr'])
            require(sha256(error).hexdigest() == receipt['outputs']['stderr.bin'],
                    'stderr differs from the receipt')
            diagnostic = error.decode('cp932')
        pattern = (r'MAIN\.ERB\u306e(\d+)\u884c\u76ee[^\r\n]*:Emuera' if native
                   else r'ERB/MAIN\.ERB:(\d+): E_')
        stop = re.search(pattern, diagnostic)
        line = int(stop[1]) if stop else None
        require(line == comparison[side + '_stopline'], f'{name}: stop line differs')
    require((histories['native-01'] == histories['native-02']) == comparison['native2_raw_equal'],
            'Native repeated output comparison differs')
    return 'PRINTDATA fixture and receipt binding, target reach, continuation and stop line'


def verify_slice_case(group, batch, case):
    case_id = case['case_id']
    require(batch['case_ids'] == [case_id] and batch['fixture_id'] == case_id, 'Unexpected slice case-to-batch binding')
    observation = case['saved_semantic_readback']
    require(observation['verdict'] == case['record']['scenario_verdict'], 'Slice verdict references disagree')
    by_mode = {row['mode']: row for row in observation['readbacks']}
    require(len(batch['modes']) == 3 and {m['mode'] for m in batch['modes']} ==
            set(by_mode) == {'native-01', 'native-02', 'public-01'}, 'Missing or repeated slice execution modes')
    input_pins = None
    for mode in batch['modes']:
        name = mode['mode']
        native = name.startswith('native')
        saved = by_mode[name]
        receipt = json.loads(batch_asset(group, mode['receipt']))
        require(receipt['fixture_id'] == mode['fixture_id'] == case_id and receipt['mode'] == name,
                f'{name}: slice receipt identity differs')
        pins = {item['relative_name']: sha256(batch_asset(group, item)).hexdigest() for item in mode['inputs']}
        require(pins == receipt['inputs_before'] == receipt['inputs_after'], f'{name}: slice inputs differ')
        if input_pins is None:
            input_pins = pins
        require(pins == input_pins, 'Inputs differ between saved slice runs')
        raw = batch_asset(group, mode['raw'])
        require(sha256(raw).hexdigest() == receipt['selected_raw']['sha256'],
                f'{name}: slice output differs from receipt')
        text = raw.decode('utf-16' if native else 'cp932')
        lines = text.splitlines()
        require(lines.count(f'BEFORE {case_id}') == 1, f'{name}: missing or repeated entry marker')
        helper_trace = [list(map(int, hit.groups()))
                        for hit in re.finditer(r'^ARG(\d+) COUNT=(\d+) ORDER=(\d+)', text, re.M)]
        require(helper_trace == saved['helper_observations'], f'{name}: slice helper order differs')
        after = any(line.startswith(f'AFTER {case_id} ') for line in lines)
        if saved.get('after_absent'):
            require(not after, f'{name}: unexpectedly continued after slice helper fault')
            if native:
                match = re.search(r'SLICE_RADIX\.ERB\u306e(\d+)\u884c\u76ee[^\r\n]*:Emuera', text)
                require(match is not None and int(match[1]) == saved['stop_erb_line'],
                        f'{name}: Native slice stop line differs')
            else:
                require(receipt['recorded_returncode'] != 0, 'Saved PyEmuera slice error status differs')
        else:
            parts = saved['selected_raw_segments']
            require(after and parts, f'{name}: missing slice result marker')
            for part in parts:
                require(text[part['start_char']:part['end_char']] == part['raw_segment'],
                        f'{name}: saved slice result segment differs')
    return 'slice helper order, result segments or Native stop line and PyEmuera failure receipt'


def verify_unicode_batch_case(group, batch, case):
    case_id = case['case_id']
    comparison = case['saved_semantic_readback']
    condition = comparison['condition']
    marker = condition['id']
    fixture = condition['fixture']
    require(case_id == 'UCUNIT_20261116_' + marker and case_id in batch['case_ids']
            and batch['fixture_id'] == fixture, 'Unicode case, fixture or batch binding differs')
    require(case['record']['scenario_verdict'] == comparison['scenario_verdict'], 'Unicode verdict references disagree')
    by_mode = {row['mode']: row for row in comparison['runs']}
    require(len(batch['modes']) == 3 and {m['mode'] for m in batch['modes']} ==
            set(by_mode) == {'native-01', 'native-02', 'public-01'}, 'Missing or repeated Unicode modes')
    input_pins = None
    selected = {}
    stopped = {}
    for mode in batch['modes']:
        name = mode['mode']
        native = name.startswith('native')
        saved = by_mode[name]
        receipt = json.loads(batch_asset(group, mode['receipt']))
        require(receipt['fixture_id'] == mode['fixture_id'] == fixture and receipt['mode'] == name,
                f'{name}: Unicode receipt identity differs')
        pins = {item['relative_name']: sha256(batch_asset(group, item)).hexdigest() for item in mode['inputs']}
        require(pins == receipt['inputs_before'] == receipt['inputs_after'], f'{name}: Unicode input pins differ')
        if input_pins is None:
            input_pins = pins
        require(pins == input_pins, 'Inputs differ between saved Unicode runs')
        raw = batch_asset(group, mode['raw'])
        digest = sha256(raw).hexdigest()
        require(digest == receipt['selected_raw']['sha256'], f'{name}: Unicode raw output differs from receipt')
        require(saved['returncode'] == receipt['recorded_returncode'], f'{name}: saved return status differs')
        text = raw.decode('utf-16' if native else 'cp932')
        lines = text.splitlines()
        require(lines.count(f'BEFORE {marker}') == 1, f'{name}: Unicode entry marker differs')
        after = any(line.startswith(f'AFTER {marker} ') for line in lines)
        require(after == saved['AFTER'] and (f'DONE {fixture}' in lines) == saved['DONE'],
                f'{name}: Unicode continuation differs')
        if after:
            markers = []
            for key in ('after', 'units'):
                block = saved[key]
                physical = block['physical_lines']
                require(block['raw']['sha256'] == digest and physical
                        and all(lines[item['line'] - 1] == item['text'] for item in physical),
                        f'{name}: Unicode {key} physical marker differs')
                value = ''.join(item['text'] for item in physical)
                require(value == block['normalized_numeric_marker'], f'{name}: Unicode {key} numeric fields differ')
                markers.append(value)
            render = [line for line in lines if line.startswith(f'RAW {marker} ')]
            require(render == [saved['raw_direct_render_line']], f'{name}: Unicode direct rendering differs')
            selected[name] = (markers, render)
        else:
            actual_helpers = [line for line in lines if line.startswith(f'ARG {marker} ')]
            require(saved['raw']['sha256'] == digest and actual_helpers == saved['helper_trace'],
                    f'{name}: Unicode helper trace differs')
            stopped[name] = actual_helpers
            require(saved['post_fatal_state'] == 'unobserved', 'No post-fatal Unicode state is available')
            if native:
                require(text == saved['raw_error_text'], f'{name}: Native Unicode diagnostic differs')
            else:
                require(receipt['recorded_returncode'] != 0, 'Saved PyEmuera Unicode failure status differs')
    if selected:
        require(set(selected) == set(by_mode) and selected['native-01'] == selected['native-02'],
                'Unicode observations differ between Native repeats')
        native, public = selected['native-01'], selected['public-01']
        require(native[0] == public[0], 'Recorded numeric Unicode agreement differs')
        require((native[1] != public[1]) == comparison['direct_render_difference'],
                'Recorded Unicode render difference disagrees with the saved logs')
    else:
        require(stopped['native-01'] == stopped['native-02'] == stopped['public-01'],
                'Unicode pre-stop traces differ between the saved runs')
    return 'Unicode input binding, numeric fields, direct rendering or helper trace and stop evidence'


def verify_priority_case(group, batch, case):
    case_id = case['case_id']
    require(batch['case_ids'] == [case_id], 'Unexpected priority case-to-batch binding')
    require(case['record']['case_id'] == case_id and case['record']['scenario_verdict'] == 'matched_scoped',
            'Unexpected priority case identity or scoped verdict')
    modes = {item['mode']: item for item in batch['modes']}
    require(len(batch['modes']) == 3 and set(modes) == {'native-01', 'native-02', 'public-01'},
            'Missing or repeated priority modes')
    pins = None
    observations = {}
    call = case['group'] == 'call-jump-event-comparison'
    require(call or case['group'] == 'print-d-style-comparison', 'Unknown priority case family')
    for name, mode in modes.items():
        native = name.startswith('native')
        receipt = json.loads(batch_asset(group, mode['receipt']))
        require(receipt['case_id'] == case_id and receipt['source_declared_mode'] == receipt['mode'] == name,
                f'{name}: priority receipt identity differs')
        files = {item['relative_name']: sha256(batch_asset(group, item)).hexdigest() for item in mode['inputs']}
        require(files == receipt['inputs_before'] == receipt['inputs_after'], f'{name}: priority inputs differ')
        if pins is None:
            pins = files
        require(files == pins, 'Inputs differ between saved priority runs')
        raw = batch_asset(group, mode['raw'])
        require(sha256(raw).hexdigest() == receipt['selected_raw']['sha256'], f'{name}: priority output differs')
        lines = raw.decode('utf-16' if native else 'cp932').splitlines()
        if call:
            prefixes = ('ARG ', 'AFTER ', 'BODY ', 'BODY_ENTER ', 'METHOD ')
            marks = [line for line in lines if line in ('BEFORE', 'NAME', 'DONE') or line.startswith(prefixes)]
            require(marks[:1] == ['BEFORE'] and marks.count('BEFORE') == 1, f'{name}: missing call boundary')
            continued = any(line.startswith('AFTER ') for line in marks)
            require(marks.count('DONE') == int(continued), f'{name}: call continuation markers disagree')
            if not native:
                require((receipt['recorded_returncode'] == 0) == continued, 'Call exit status and continuation disagree')
        else:
            command = case_id.removeprefix('PRINT_D_CURRENT_').removesuffix('_20261116')
            require(all(lines.count(prefix + command) == 1 for prefix in ('BEGIN_', 'DONE_', 'HTML_TARGET_')),
                    f'{name}: PRINTD control or completion marker differs')
            marks = [line for line in lines if line.startswith((f'NORMAL_{command} ', f'SKIP_{command} '))]
            require(len(marks) == 2 and marks[0].startswith(f'NORMAL_{command} ')
                    and marks[1].startswith(f'SKIP_{command} '), f'{name}: PRINTD observation order differs')
        observations[name] = marks
    require(observations['native-01'] == observations['native-02'] == observations['public-01'],
            'Selected priority output markers differ between saved engines')
    if call:
        return 'call argument and body markers, continuation and saved PyEmuera exit status'
    return 'PRINTD control, normal and skip state markers and continuation'


def check_tryform(case_id, fixture, native, public, stderr):
    prefixes = ('NAME', 'ARG', 'BODY', 'AFTER', 'CATCH', 'LOCAL_', 'MISSING_', 'OUTER_', 'INNER_', 'BAD_')
    def trace(log):
        return [line for line in log.splitlines() if line in {'BEFORE', 'DONE'} or line.startswith(prefixes)]

    selected = trace(native)
    require(bool(fixture) and selected == trace(public) and selected[:1] == ['BEFORE']
            and selected.count('BEFORE') == 1 and not any(line.startswith('BAD_') for line in selected),
            'TRYFORM saved trace differs, or reaches an unexpected marker')
    if '_FAULT_' not in case_id:
        require(selected[-1:] == ['DONE'] and selected.count('DONE') == 1
                and any(line.startswith('AFTER N=') for line in selected),
                'Missing TRYFORM continuation or final values')
        return 'TRYFORM saved argument, transfer, catch and continuation markers'
    native_lines = re.findall(r'(?m)^CASE\.ERBの(\d+)行目でエラーが発生しました', native)
    public_lines = re.findall(r'(?m)^ERB/CASE\.ERB:(\d+): E_ARITH:', stderr)
    require(native_lines == public_lines and len(native_lines) == 1 and 'DONE' not in selected
            and not any(line.startswith('AFTER N=') for line in selected),
            'TRYFORM stop position or continuation differs')
    line = fixture.splitlines()[int(native_lines[0]) - 1]
    require('/' in line and (('ARGUMENT_FAULT' in case_id and line.startswith('TRYCALLFORM '))
                             or ('CALLEE_FAULT' in case_id and line.startswith('A = '))),
            'TRYFORM recorded stop fails to identify the expected argument or body expression')
    return 'TRYFORM pre-stop trace and matching fixture line for the arithmetic error'


def check_custom_level(case_id, fixture, native, public):
    as_command = '_CMD_CUSTOM_' in case_id
    unordered = '_E143E_' in case_id
    if unordered:
        labels = [('MONO', 25, 2), ('NONMONO', 25, 1)]
    else:
        labels = [(f'V{value}', value, result) for value, result in ((9, 0), (10, 1), (19, 1), (20, 2), (21, 2))]
    fixture_lines = fixture.splitlines()
    for label, value, _ in labels:
        if as_command:
            require(f'GETEXPLV {value},5' in fixture_lines and f'GETPALAMLV {value},5' in fixture_lines,
                    'Missing GETEXPLV or GETPALAMLV instruction')
        else:
            require(f'PRINTFORML {label}={{GETEXPLV({value},5)}},{{GETPALAMLV({value},5)}}' in fixture_lines,
                    'Missing GETEXPLV or GETPALAMLV expression')
    for engine, log in (('Emuera', native), ('PyEmuera', public)):
        expected = ['Now Loading...']
        for label, _, result in labels:
            if unordered and label == 'NONMONO' and engine == 'PyEmuera':
                result = 3
            if as_command:
                expected.extend((
                    f'CMD_EXP_{label} INT={result} STR=[SENTINEL]',
                    f'CMD_PALAM_{label} INT={result} STR=[SENTINEL]',
                ))
            expected.append(f'{label}={result},{result}')
            if unordered and label == 'MONO':
                expected.extend(('TABLE=0,10,30,20,40,50', 'PTABLE=0,10,30,20,40,50'))
        require(log.splitlines() == [*expected, 'DONE'], f'{engine}: saved custom level output differs')
    return 'custom level table result, completion and command RESULTS preservation where observed'


def check_replay_observation(case_id, case, fixture, native, public, read_text):
    comparison = json.loads(read_asset(ROOT, case['comparison']))['cases'][case_id]
    collision = case['kind'] == 'OUTPUTLOG_REPLAY'
    native_sha = (comparison['observation']['native_exe_sha256'] if collision
                  else comparison['native_executable_sha256'])
    require(native_sha == '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964',
            'Unexpected Native replay executable')
    roles = ('fixture', 'config', 'sentinel') if collision else ('fixture', 'config')
    for role, record in zip(roles, comparison['original_inputs'], strict=True):
        require(case[role]['file'] == record['path'] and case[role]['sha256'] == record['sha256'],
                f'{role}: replay input does not match the archived input')
        read_asset(ROOT, case[role])
    archived_stdout = read_text('archived_stdout')
    archived_error = read_text('archived_diagnostic')
    replay_error = read_text('diagnostic')
    if case['kind'] == 'NEXT_REPLAY':
        require(fixture.splitlines()[4] == 'NEXT', 'The archived fixture has no NEXT at line 5')
        markers = ['BEFORE_NEST', 'INSIDE_REPEAT']
        for title, text in (('Native', native), ('development PyEmuera', public)):
            require([line for line in text.splitlines() if line in markers] == markers
                    and 'AFTER_NEXT' not in text and 'AFTER_REND' not in text,
                    f'{title}: markers before unmatched NEXT differ')
        require(native.count('FORNEST20261114.ERBの5行目') == 1
                and 'ERB/FORNEST20261114.ERB:5: E_SYNTAX:' in replay_error,
                'Replay stop does not identify the same NEXT line')
        require(archived_stdout.splitlines() == ['Now Loading...']
                and archived_error.splitlines() == ['ERB/SEARCHBOUND01.ERB:5: E_SYNTAX: Unmatched NEXT'],
                'Historical PyEmuera no longer shows the earlier stop')
        recorded = json.loads(read_text('archived_native_transcription'))
        require(recorded['case_id'] == case_id
                and recorded['input_fixture_sha256'] == case['fixture']['sha256']
                and recorded['config_sha256'] == case['config']['sha256']
                and recorded['native_exe_sha256'] == native_sha
                and recorded['archived_image_available'] is False
                and recorded['visible_lines'] == [
                    'warning unmatched NEXT/FOR at line 5', *markers, 'runtime error at line 5'],
                'Historical Native screen transcription differs from the case inputs or observation')
        return 'historical Native screen shows runtime stop at NEXT; archived PyEmuera rejected at load'
    require(case['kind'] == 'OUTPUTLOG_REPLAY', 'Unknown supplemental replay')
    crop = read_asset(ROOT, case['crop'])
    require(crop.startswith(b'BM') and case['crop']['sha256'] == comparison['observation']['native_crop_sha256'],
            'Native display crop differs from the observation receipt')
    markers = ['OUTPUTLOG_COLLISION_BEGIN', 'OUTPUTLOG_COLLISION_AFTER', 'OUTPUTLOG_COLLISION_END']
    require(fixture.splitlines().count('OUTPUTLOG') == 2
            and [line for line in native.splitlines() if line in markers] == markers
            and archived_stdout.splitlines() == public.splitlines() == ['Now Loading...', *markers],
            'Output-log fixture or continuation markers differ')
    failure = 'ログの出力に失敗しました'
    require(native.splitlines().count(failure) == 2
            and archived_error.splitlines() == replay_error.splitlines() == [f'[PyEmuera warning] {failure}'],
            'Native dialogs or PyEmuera warning differ')
    require(comparison['observation']['native_file_preserved'] is True, 'Missing Native sentinel preservation receipt')
    return 'archived PyEmuera and supplemental Native collision continuation and recorded diagnostics'


def check_printwait_replay(case_id, case, fixture, native, public, diagnostic):
    comparison = json.loads(read_asset(ROOT, case['comparison']))
    record, = (row for row in comparison['records'] if row['case_id'] == case_id)
    require(record['fixture_sha256'] == case['fixture']['sha256'] and record['py_returncode'] == 1,
            'PRINT wait record differs from the saved fixture or return code')
    read_asset(ROOT, case['config'])
    before, after = (read_asset(ROOT, case[name]) for name in ('before', 'after'))
    require(before.startswith(b'BM') and after.startswith(b'BM') and before != after,
            'PRINT wait cropped screen records are missing or identical')
    command = case_id.removesuffix('C15')
    statements = fixture.splitlines()
    require(statements[3] == f'{command} EMPTYV()' and statements[6] == f'{command} TOUCH(),1/ZEROVAL()',
            'PRINT wait or later fault statement differs')
    for text in (native, public):
        selected = [line.removeprefix('> ') for line in text.splitlines()]
        require([line for line in selected if line in record['markers']] == record['markers']
                and f'AFTER_FAULT_{command}' not in selected,
                'PRINT wait continuation or pre-fault side effect differs')
    failure = '0による除算が行なわれました'
    require(f'{case_id}.ERBの7行目でエラーが発生しました' in native and failure in native
            and f'ERB/{case_id}.ERB:7: E_ARITH: {failure}' in diagnostic,
            'PRINT wait replay diagnostics do not identify the same fault')
    return 'original-fixture follow-up: Enter continuation, first argument side effect and line 7 fault'


def check_swapchara_batch(case):
    commands = {
        'self-swap': 'SWAPCHARA 0,0',
        'role-pointers': 'SWAPCHARA 0,2',
        'helper-order': 'SWAPCHARA ZZ_SWAP_FIRST(), ZZ_SWAP_LAST()',
        'negative': 'SWAPCHARA -1,0',
        'charanum': 'SWAPCHARA 0,CHARANUM',
    }
    observed = {
        'self-swap': ['BEFORE', 'AFTER N=3|NO0=0|NO1=10|NO2=20|T=0:0|M=0:0|A=0:0', 'DONE'],
        'role-pointers': ['BEFORE N=3|T=1:10|M=0:0|A=2:20', 'AFTER N=3|T=1:10|M=0:20|A=2:0|N0=20|N1=10|N2=0', 'DONE'],
        'helper-order': ['BEFORE=3|0', 'AFTER=3|12|20|10|0', 'DONE'],
    }
    require(set(case['conditions']) == set(commands), 'SWAPCHARA condition coverage changed')
    require(set(case['shared_inputs']) == {'emuera.config', 'csv/CHARA0.CSV', 'csv/CHARA10.CSV', 'csv/CHARA20.CSV'},
            'SWAPCHARA roster or configuration incomplete')
    for asset in case['shared_inputs'].values():
        read_asset(ROOT, asset)
    for name, condition in case['conditions'].items():
        fixture, native, public, diagnostic = (
            read_asset(ROOT, condition[role]).decode(condition[role]['encoding'])
            for role in ('fixture', 'native', 'public', 'diagnostic')
        )
        expected = observed.get(name, ['BEFORE'])
        require(commands[name] in fixture.splitlines() and 'ADDCHARA 0,10,20' in fixture.splitlines(),
                f'{name}: incorrect SWAPCHARA fixture')
        for engine, raw in (('Native', native), ('PyEmuera', public)):
            marks = [line for line in raw.splitlines() if line.startswith(('BEFORE', 'AFTER', 'DONE'))]
            require(marks == expected, f'{name}: {engine} state or continuation differs')
        if name in observed:
            require(condition['returncode'] == 0, f'{name}: PyEmuera did not complete')
        else:
            require(condition['returncode'] == 1 and fixture.splitlines()[3] == commands[name]
                    and 'SEARCHBOUND01.ERBの4行目でエラーが発生しました' in native
                    and 'ERB/SEARCHBOUND01.ERB:4: E_CHARACTER: Invalid character index' in diagnostic,
                    f'{name}: invalid index did not stop at the expected line')
    return 'five SWAPCHARA conditions: roster pointers, helper order and both invalid-index stops'


def check_chara_lookup_normal(case_id, case, fixture, native, public):
    enabled = case_id.endswith('_ON_20261115')
    require(enabled or case_id.endswith('_OFF_20261115'), 'Unknown character lookup setting')
    expected_csv = (
        {'csv/CHARA10S0.CSV', 'csv/CHARA10S1.CSV', 'csv/CHARA20S0.CSV', 'csv/CHARA30S1.CSV'}
        if enabled else {'csv/CHARA10.CSV', 'csv/CHARA20.CSV'}
    )
    assets = case['shared_inputs']
    require(set(assets) == expected_csv | {'emuera.config'}, 'Character lookup input set differs')
    for asset in assets.values():
        read_asset(ROOT, asset)
    lookup = {'GETCHARA': {10: 0, 30: 3, 99: -1}, 'GETSPCHARA': {10: 1, 30: 3, 99: -1}} if enabled else {
        'GETCHARA': {10: 0, 99: -1}
    }
    fixture_lines = fixture.splitlines()
    calls = []
    for target, values in lookup.items():
        args = 'CL_ID(),CL_FLAG()' if target == 'GETCHARA' else 'CL_ID()'
        for number in values:
            for form, call in (('expr', f'FLAG:7={target}({args})'), ('cmd', f'{target} {args}')):
                marker = f'PRINTFORML CL_{target}_{form}_{number}'
                positions = [i for i, line in enumerate(fixture_lines) if line.startswith(f'{marker}_BEFORE ')]
                require(len(positions) == 1, f'Fixture lacks a unique boundary for {marker}')
                i = positions[0]
                require(0 < i < len(fixture_lines) - 3 and fixture_lines[i - 1] == f'FLAG:6={number}'
                        and fixture_lines[i + 1:i + 3] == ['OUTPUTLOG', call]
                        and fixture_lines[i + 3].startswith(f'{marker}_AFTER '),
                        f'Fixture call differs at {marker}')
                calls.append(i + 2)
    require(calls == [i for i, line in enumerate(fixture_lines)
                      if line.startswith(('FLAG:7=GETCHARA(', 'GETCHARA ', 'FLAG:7=GETSPCHARA(', 'GETSPCHARA '))],
            'Fixture character lookup calls or order differ')
    count = 5 if enabled else 3
    for engine, text in (('Native', native), ('PyEmuera', public)):
        expected = [f'CL_SETUP ID=0 OPT=0 R=0 S=[] V=0 N={count}']
        for target, values in lookup.items():
            optional = int(target == 'GETCHARA' and (enabled or engine == 'PyEmuera'))
            for number, found in values.items():
                for form, numeric, value in (('expr', 777, found), ('cmd', found, -888)):
                    marker = f'CL_{target}_{form}_{number}'
                    expected.extend((
                        f'{marker}_BEFORE ID=0 OPT=0 R=777 S=[SENTINEL] V=-888 N={count}',
                        f'CL_ID_ENTER ID=1 OPT=0 R=777 S=[SENTINEL] V=-888 N={count}',
                    ))
                    if optional:
                        expected.append(f'CL_FLAG_ENTER ID=1 OPT=1 R=777 S=[SENTINEL] V=-888 N={count}')
                    expected.append(f'{marker}_AFTER ID=1 OPT={optional} R={numeric} S=[SENTINEL] V={value} N={count}')
        require([line for line in text.splitlines() if line.startswith('CL_')] == [*expected, 'CL_DONE'],
                f'{engine}: saved character lookup values, helper order or completion differ')
    return f'original ERB, settings, character CSVs and saved results for {len(calls)} calls; helper order and continuation'


def check_wait_sequence(case_id, case, fixture, tape, native, public):
    read_asset(ROOT, case['config'])
    statements = fixture.splitlines()
    if case_id == 'WAITTWAITSKIP01':
        require(statements[2:6] == ['SKIPDISP 1', 'WAIT', 'TWAIT 0,0', 'SKIPDISP 0'] and tape == '42\n',
                'WAIT/TWAIT skip block or final INPUT tape differs')
        markers = ['BEFORE_WAIT_TWAIT_SKIP', 'AFTER_WAIT_TWAIT_SKIP']
    else:
        require(case_id == 'WAITANYKEYSEQ01' and statements[2] == statements[4] == 'WAITANYKEY'
                and tape == '\nA\n42\n', 'WAITANYKEY statements or three-stage tape differ')
        markers = ['BEFORE_ENTER_WAIT', 'AFTER_ENTER_WAIT', 'AFTER_NONENTER_WAIT']
    require(statements[-4:] == ['INPUT', 'PRINTL AFTER_TRAILING_INPUT', 'OUTPUTLOG', 'QUIT'],
            'Missing final input or completion in WAIT fixture')
    selected = [*markers, '42', 'AFTER_TRAILING_INPUT']
    for engine, log in (('Native', native), ('PyEmuera', public)):
        lines = [line.removeprefix('> ') for line in log.splitlines()]
        require([line for line in lines if line in selected] == selected,
                f'{engine}: saved wait progression or final input differs')
    return 'original wait fixture and replay tape, saved continuation markers and final INPUT value'


def check_csv_absent(case_id, case, fixture, native, public, diagnostic):
    function, form, boundary, date = case_id.removeprefix('CSVSTR_CURRENT_').split('_')
    require(function in {'CSVNAME', 'CSVCALLNAME', 'CSVNICKNAME', 'CSVMASTERNAME'}
            and form in {'EXPR', 'CMD'} and boundary == 'ABSENT99' and date == '20261115',
            'Unknown CSV template case')
    require(set(case['inputs']) == {'emuera.config', 'csv/CHARA10.CSV', 'csv/CHARA20.CSV'},
            'CSV template case inputs differ')
    for name, asset in case['inputs'].items():
        raw = read_asset(ROOT, asset)
        if name.startswith('csv/'):
            require(b'NO,99' not in raw, 'The missing template is present')
    target = (f"{function} CS_ID(),CS_FLAG()" if form == 'CMD'
              else f"STR:0 '= {function}(CS_ID(),CS_FLAG())")
    lines = fixture.splitlines()
    require(lines[10] == target and 'RETURNF 99' in lines and 'FLAG:4=0' in lines,
            'Fixture no longer invokes the absent ordinary template at line 11')
    trace = [
        'CS_BE Q0 I=0 F=0 R=777 S=[SENTINEL]',
        'CS_ID I=1 F=0 R=777 S=[SENTINEL]',
        'CS_FLAG I=1 F=1 R=777 S=[SENTINEL]',
    ]
    for label, text in (('Native', native), ('PyEmuera', public)):
        require([line for line in text.splitlines() if line.startswith('CS_')] == trace,
                f'{label}: prior state, argument order or stopping behavior differs')
    require('SEARCHBOUND01.ERBの11行目でエラーが発生しました' in native
            and target in native.splitlines()
            and '定義していないキャラクタを参照しようとしました' in native,
            'Native diagnostic does not identify the expected missing template')
    require('ERB/SEARCHBOUND01.ERB:11: E_CSV: No Chara CSV for ID 99 (SP=0)' in diagnostic,
            'PyEmuera diagnostic does not identify the expected missing template')
    return 'ordinary CSV template 99 absent: left-to-right argument evaluation and both stops at line 11'


def check_shape_output(case_id, case, fixture, native, public, diagnostic):
    condition = case_id.removeprefix('SHAPEIMG229_')
    original = json.loads(read_asset(ROOT, case['comparison']))
    record, = (row for row in original['rows'] if row['condition']['id'] == condition)
    require(record['native_log_sha256'] == case['native']['sha256']
            and record['public_stderr_sha256'] == case['diagnostic']['sha256'],
            'Shape comparison and output hashes disagree')
    read_asset(ROOT, case['config'])
    if condition == 'skip_all':
        lines = fixture.splitlines()
        start = lines.index('SKIPDISP 1')
        require(lines[start:start + len(record['condition']['ops'])] == record['condition']['ops'],
                'Shape SKIPDISP sequence differs')
        expected = ['Now Loading...', 'BEGIN229_skip_all', record['payload'],
                    f"H229=[{record['native_HTML']}]", record['selected_state'], 'DONE229']
        require(native.splitlines() == expected and public.splitlines()[:-1] == expected,
                'Shape skip markers, text or state differ')
        return 'SKIPDISP skips shape arguments and preserves the selected text, HTML and state'
    require(condition in {'space_negative', 'space_high', 'rect_first_invalid', 'minimal-order'},
            'Unknown shape error case')
    native_line, public_line = {'minimal-order': (4, 4), 'rect_first_invalid': (8, 30)}.get(condition, (8, 8))
    target = fixture.splitlines()[native_line - 1]
    require(target in native.splitlines() and f'SEARCHBOUND01.ERBの{native_line}行目' in native
            and 'DONE229' not in native and 'DONE229' not in public
            and 'AFTER_RECT_MIN229' not in native and 'AFTER_RECT_MIN229' not in public,
            'Shape fixture or Native stop no longer matches')
    native_error, = [line.removeprefix('エラー内容：') for line in native.splitlines() if line.startswith('エラー内容：')]
    code = 'E_ARITH' if condition in {'minimal-order', 'rect_first_invalid'} else 'E_ARGUMENT'
    prefix = f'ERB/SEARCHBOUND01.ERB:{public_line}: {code}: '
    public_error, = [line.removeprefix(prefix) for line in diagnostic.splitlines() if line.startswith(prefix)]
    require((native_error == public_error) is record.get('error_body_equal', False),
            'Shape diagnostic body comparison differs')
    return 'Native and PyEmuera stop positions and captured diagnostic-body comparison'


def check_arrayshift_effect(case_id, case, fixture, native, public, diagnostic):
    read_asset(ROOT, case['config'])
    read_asset(ROOT, case['header'])
    require(any(line.startswith('ARRAYSHIFT ') for line in fixture.splitlines()), 'Missing ARRAYSHIFT fixture statement')
    condition = case_id.removeprefix('ARRAYSHIFTEFFECT181_')
    expected_native = {
        'fill_after_start': 'AFTER DATA=[9,1,2,3,4] C=9 COUNT=5 ORDER=12453',
        'zero_count_bad_fill': 'AFTER DATA=[1,2,3,4,5] C=9 COUNT=4 ORDER=1245',
        'zero_shift_bad_fill': 'AFTER DATA=[1,2,3,4,5] C=0 COUNT=2 ORDER=12',
    }
    native_trace = [line for line in native.splitlines() if line.startswith(('BEFORE', 'AFTER '))]
    public_trace = [line for line in public.splitlines() if line.startswith(('BEFORE', 'AFTER '))]
    require(native_trace == ['BEFORE', expected_native[condition]], 'Native ARRAYSHIFT state or helper count differs')
    if condition == 'fill_after_start':
        require(public_trace == ['BEFORE', 'AFTER DATA=[0,1,2,3,4] C=9 COUNT=5 ORDER=12345'],
                'PyEmuera ARRAYSHIFT state or evaluation order differs')
    else:
        require(public_trace == ['BEFORE'] and 'ERB/SEARCHBOUND01.ERB:30: E_ARITH:' in diagnostic,
                'PyEmuera does not stop in the evaluated fill helper')
    return 'ARRAYSHIFT selected helper order, result array and fill-helper stop where observed'


def check_malformed_textio(case_id, case, fixture, native, public):
    match = re.fullmatch(r'TEXTIO_PARENT_MALFORMED_(CMD|EXPR)_(E[01])_20261116', case_id)
    require(match is not None, 'Malformed LOADTEXT case ID')
    invocation, encoding_flag = match.groups()
    skip = 'C=-999 INT=777'
    loaded = ('STR=[A] OUT=[OUT_SENTINEL]' if invocation == 'CMD'
              else 'STR=[SENTINEL] OUT=[A]')
    source = ('LOADTEXT ZZH0X1(),ZZH5X2(),ZZH10X3()' if invocation == 'CMD'
              else "ZZOUT '= LOADTEXT(ZZH0X1(),ZZH5X2(),ZZH10X3())")
    require(fixture.splitlines()[13] == source, 'LOADTEXT invocation changed')
    native_input = read_asset(ROOT, case['native_input'])
    public_input = read_asset(ROOT, case['public_input'])
    fallback_input = read_asset(ROOT, case['public_fallback'])
    require(len(native_input) == 2 and public_input == native_input and fallback_input != public_input,
            'Malformed or fallback fixture bytes changed')
    scope = f'{invocation}_{encoding_flag}'
    boundary = f'MALFORMED_{scope}_V2'
    markers = [f'BEGIN {boundary}', f'BEFORE LOADTEXT_{scope}',
               f'AFTER LOADTEXT_{scope} {skip} {loaded} COUNT=3 ORDER=123', f'DONE {boundary}']
    for output, expected in (
        (native, markers),
        (public, [line.replace('[A]', '[]') for line in markers]),
    ):
        observed = [line for line in output.splitlines()
                    if line.startswith(('BEGIN ', 'BEFORE ', 'AFTER ', 'DONE '))]
        require(observed == expected, 'LOADTEXT value, helper order or continuation changed')
    return 'incomplete encoding, separate fallback fixture, returned text, three helper calls and continuation'


def check_parser_timing(case_id, fixture, native, public, diagnostic):
    statement, line, warning, py_error = {
        'P38B': ('IF 1', 3, 'IFに対応するENDIFが見つかりません', 'E_SYNTAX: Unclosed IF'),
        'P38CALL01': ('IF 1', 9, 'IFに対応するENDIFが見つかりません', 'E_SYNTAX: Unclosed IF'),
        'SIFEDGE02': ('SIF 0', 3, 'SIF文の次の行がありません', 'E_SYNTAX: SIF without statement'),
        'PARFORCE01': ('FORCEKANA -1', 3, None, 'E_ARGUMENT: FORCEKANA requires 0..3'),
    }[case_id]
    filename = f'{case_id}.ERB'
    script = fixture.splitlines()
    require(script[line - 1] == statement, 'The historical diagnostic statement has changed')
    native_lines = native.splitlines()
    stop = f'{filename}の{line}行目でエラーが発生しました:Emuera1824+v24'
    require(native_lines.count('BEFORE') == 1 and native_lines.count(stop) == 1
            and native_lines.index('BEFORE') < native_lines.index(stop)
            and 'AFTER' not in native_lines and 'BODY' not in native_lines,
            'Native reach, ordering or stop position changed')
    require(f'ERB/{filename}:{line}: {py_error}' in diagnostic.splitlines(),
            'PyEmuera diagnostic location or content changed')
    if warning is None:
        require(public.splitlines() == ['Now Loading...', 'BEFORE'],
                'PyEmuera runtime boundary changed')
        return 'both engines reached BEFORE and then stopped at FORCEKANA line 3'
    warning_line = f'警告Lv2:{filename}:{line}行目:{warning}'
    require(native_lines.index(warning_line) < native_lines.index('BEFORE')
            and public.splitlines() == ['Now Loading...'],
            'parser warning, load-time rejection or runtime boundary changed')
    if case_id == 'P38CALL01':
        require('CALL UNUSED_EDGE' in script
                and '↑P38CALL01.ERBの3行目（関数@SYSTEM_TITLE内）' in native_lines,
                'Native callsite or fixture call has changed')
    return 'Native load warning precedes BEFORE and a runtime stop; PyEmuera stops during loading'


def check_abs_stopped(case_id, fixture, native, public):
    observed = json.loads(public)
    require(observed['source']['case_id'] == case_id, 'ABS readback case identity changed')
    expected = {
        'ABS_STOPPED_20261116_CONTROL': (None, [7, 861116, 'ABS_KEEP']),
        'ABS_STOPPED_20261116_ORIGINAL_ERROR': (4, [0, 0, '']),
        'ABS_STOPPED_20261116_SENTINEL_ERROR': (7, [761116, 861116, 'ABS_KEEP']),
    }
    line, values = expected[case_id]
    native_reads = observed['native']['selected_values']
    native_last = observed['native']['inspected_uia_markers'][-1][-1]
    require(native_reads[-1] == [int(native_last[0]), int(native_last[1]), native_last[2]] == values,
            'Native debugger result slots changed')
    public_reads = observed['public']['selected_values']
    raw_reads = observed['public']['raw_read_excerpts']
    require(len(public_reads) == len(raw_reads) == 2, 'Missing repeated PyEmuera debugger read')
    for read, response in zip(public_reads, raw_reads, strict=True):
        expression, prompt = response.split('\r\n')
        parsed = ast.parse(expression, mode='eval').body
        require(prompt == '(Pdb) ' and isinstance(parsed, ast.Tuple) and len(parsed.elts) == 9,
                'Unexpected PyEmuera debugger result shape')
        integers = ast.literal_eval(parsed.elts[4])
        strings = ast.literal_eval(parsed.elts[7])
        require(read == [integers.get((0,), 0), integers.get((1,), 0), strings.get((0,), '')] == values,
                'PyEmuera debugger result slots changed')
    error = observed['public']['error']
    if line is None:
        require(error is None and 'ABS_CONTROL_AFTER R0=7 R1=861116 RS=[ABS_KEEP]' in native.splitlines(),
                'ABS control continuation or values changed')
        return 'successful ABS control and preserved result slots'
    require(fixture.splitlines()[line - 1] == 'ABS ZZ200MIN()'
            and f'SEARCHBOUND01.ERBの{line}行目でエラーが発生しました:Emuera1824+v24' in native.splitlines()
            and error['code'] == 'E_ARITH' and error['line'] == line,
            'ABS arithmetic stop line changed')
    return 'ABS arithmetic stop and preserved debugger result slots'


def check_timed_historical(case_id, fixture, native, public):
    command, before, after, native_value, public_value, helper, native_echo_difference = {
        'TINPUTSDEFAULTSIDEFX01': ('TINPUTS', 'BEFORE_TINPUTS_TIMEOUT', 'AFTER_TINPUTS_TIMEOUT_SIDEFX',
                                 'RESULTS=[DEFAULT]', 'RESULTS=[DEFAULT]', 'DEFAULT_CALLS=1', None),
        'TINPUTSEMPTY01': ('TINPUTS', 'READY_TINPUTS_EMPTY', 'AFTER_TINPUTS_EMPTY',
                          'RESULTS=[]', 'RESULTS=[DEFAULT]', None, None),
        'TONEINPUTSDEFAULTSIDEFX01': ('TONEINPUTS', 'BEFORE_TONEINPUTS_TIMEOUT', 'AFTER_TONEINPUTS_TIMEOUT_SIDEFX',
                                    'RESULTS=[D]', 'RESULTS=[D]', 'DEFAULT_CALLS=1', None),
        'TONEINPUTSEMPTY01': ('TONEINPUTS', 'READY_TONEINPUTS_EMPTY', 'AFTER_TONEINPUTS_EMPTY',
                             'RESULTS=[]', 'RESULTS=[D]', None, None),
        'TONEINPUTDEFAULTSIDEFX01': ('TONEINPUT', 'BEFORE_TONEINPUT_TIMEOUT', 'AFTER_TONEINPUT_TIMEOUT_SIDEFX',
                                    'RESULT=1; DEFAULT_EVALS=58', 'RESULT=1; DEFAULT_EVALS=58', None, '1'),
        'TONEINPUTEMPTY01': ('TONEINPUT', 'READY_TONEINPUT_EMPTY', 'AFTER_TONEINPUT_EMPTY',
                            'RESULT=7', 'RESULT=1', None, None),
        'TONEINPUTINVALIDRETRY01': ('TONEINPUT', 'READY_TONEINPUT_INVALID_RETRY', 'AFTER_TONEINPUT_INVALID_RETRY',
                                   'RESULT=7', 'RESULT=1', None, None),
    }[case_id]
    require(sum(line.strip().startswith(command + ' ') for line in fixture.splitlines()) == 1,
            'Timed command fixture has changed')
    for log, value in ((native, native_value), (public, public_value)):
        expected = [before, value]
        if helper:
            expected.append(helper)
        expected.append(after)
        lines = log.splitlines()
        require([line for line in lines if line.startswith(('BEFORE_', 'READY_', 'RESULT', 'DEFAULT_CALLS', 'AFTER_'))]
                == expected, 'Timed input result, helper count or continuation changed')
    if native_echo_difference:
        require(native.splitlines().count(native_echo_difference) == 1
                and native_echo_difference not in public.splitlines(),
                'The Native default echo difference has changed')
    if case_id == 'TONEINPUTINVALIDRETRY01':
        require('整数を入力してください。' in public.splitlines(), 'The PyEmuera retry diagnostic is missing')
    return 'saved input boundary, returned value, recorded helper count and continuation'


def check_print16_fault(case_id, fixture, native, public, diagnostic):
    name = case_id.removeprefix('P16_').removesuffix('_FAULT')
    prefix = f'P16_{name}'
    statement = fixture.splitlines()[7]
    require(statement.startswith(name + ' '), 'PRINT fixture no longer invokes the named target')
    if name in {'PRINTSINGLEV', 'PRINTVK', 'PRINTSINGLEVK'}:
        suffixes = ('FIRST', 'ZERO')
    elif 'FORMS' in name:
        suffixes = ('TEXT',)
    elif 'FORM' in name:
        suffixes = ('FIRST', 'BAD')
    else:
        suffixes = ()
    expected = [prefix + '_BEFORE'] + [f'{prefix}_{tag} A=1 R=777 S=[P16_KEEP]' for tag in suffixes]
    for text in (native, public):
        observed = [value for value in text.splitlines() if value.startswith(prefix + '_')]
        require(observed == expected, 'PRINT helper trace or stopping boundary changed')
    line = 22 if 'BAD' in suffixes else 8
    stop = f'MAIN.ERBの{line}行目でエラーが発生しました:Emuera1824+v24'
    native_lines = native.splitlines()
    require(native_lines.count(stop) == 1
            and native_lines[native_lines.index(stop) + 1] == fixture.splitlines()[line - 1]
            and native_lines.index(expected[-1]) < native_lines.index(stop),
            'Native PRINT stop location or its order changed')
    causes = [value.removeprefix('エラー内容：') for value in native_lines if value.startswith('エラー内容：')]
    require(len(causes) == 1 and any(value.startswith(f'ERB/MAIN.ERB:{line}: E_') and value.endswith(causes[0])
                                    for value in diagnostic.splitlines()),
            'Native and PyEmuera PRINT diagnostics no longer agree for the observed condition')
    return 'prefault helper sequence, stop line and cause, and no AFTER marker'


def check_compound_248(case_id, fixture, native, public, diagnostic):
    name = case_id.removeprefix('COMPOUND248_')
    operator, source, rhs = name.split('-')
    comparisons = {
        'add': ('+=', 8), 'sub': ('-=', 4), 'mul': ('*=', 12), 'div': ('/=', 3),
        'mod': ('%=', 0), 'shl': ('<<=', 24), 'shr': ('>>=', 1), 'or': ('|=', 6),
        'and': ('&=', 2), 'xor': ('^=', 4),
    }
    token, result = comparisons[operator]
    helper = source == 'helper'
    operand = 'ZZ248RHS()' if helper else rhs
    require(fixture.splitlines()[10] == f'ZZ248D:ZZ248IDX() {token} {operand}',
            'Compound assignment statement changed')
    marker = f'C248 {name}'
    expected = [marker + ' BEGIN']
    if rhs == '0':
        require(operator in {'div', 'mod'}, 'Unexpected zero-divisor condition')
        if helper:
            expected.append(marker + ' EVENT ZZ248RHS CALL=1 RETURN=0 ORDER=2')
        reason = '0による除算が行なわれました'
        stop = 'SEARCHBOUND01.ERBの11行目でエラーが発生しました:Emuera1824+v24'
        require(stop in native.splitlines() and 'エラー内容：' + reason in native.splitlines()
                and 'ERB/SEARCHBOUND01.ERB:11: E_ARITH: ' + reason in diagnostic.splitlines(),
                'Zero-divisor error location or diagnosis changed')
    else:
        shortcut = not helper and operator in {'add','sub'}
        order = ('1' if shortcut else '11') if not helper else ('211' if operator in {'div','mod'} else '121')
        index_calls = 0
        for i, digit in enumerate(order, 1):
            if digit == '2':
                expected.append(f'{marker} EVENT ZZ248RHS CALL=1 RETURN=2 ORDER={order[:i]}')
            else:
                index_calls += 1
                expected.append(f'{marker} EVENT ZZ248IDX CALL={index_calls} RETURN={index_calls - 1} ORDER={order[:i]}')
        d0, d1 = (result, 99) if shortcut else (6, result)
        expected.extend([f'{marker} AFTER D0={d0} D1={d1} IDXCOUNT={index_calls} RHSCOUNT={int(helper)} ORDER={order}',
                         'C248 DONE'])
    for output in (native, public):
        require([line for line in output.splitlines() if line.startswith('C248 ')] == expected,
                'Compound-assignment order, selected destination state or continuation changed')
    if rhs == '0':
        return 'right operand and zero check precede any index read; no post-fault state claim'
    return 'operand and index evaluation order, destination cells and continuation'


def check_varsize_dimensions(case_id, fixture, header, native, public, diagnostic):
    condition = case_id.removeprefix('VARSIZE_EXPR_DIM_20261116_')
    dimensions = {
        'D2_LAST': (1, 3), 'D3_LAST': (2, 4), 'D2_DIM0': (0, 2),
        'D3_DIM0': (0, 2), 'D3_DIM1': (1, 3), 'D2_PAST': (2, None),
        'D3_PAST': (3, None), 'D2_NEG': (-1, None), 'D3_NEG': (-1, None),
        'UNKNOWN_NAME': (1, None),
    }
    dimension, result = dimensions[condition]
    unknown = condition == 'UNKNOWN_NAME'
    statements = fixture.splitlines()
    require(statements[14] == 'D:0=VARSIZE(ZZVSNAME(),ZZVSDIM())'
            and statements[-1] == f'RETURNF {dimension}'
            and statements[25] == ('RETURNF "ZZVS_MISSING_"+TOSTR(A)' if unknown
                                    else f'RETURNF "ZZVS{condition[1]}"')
            and header.splitlines() == ['#DIM ZZVS2,2,3', '#DIM ZZVS3,2,3,4'],
            'VARSIZE input or declarations differ')
    setup = (f'PRE {condition} CELL2=232 CELL3=234 R=761116 R1=861116 '
             'S=[VS_RESULT_STRING] N=0 M=0 O=0')
    state = (f'STATE {condition} V={result} GUARD=881116 R=761116 R1=861116 '
             'S=[VS_RESULT_STRING] N=1 M=1 O=12 CELL2=232 CELL3=234')
    for label, output in (('Native', native), ('PyEmuera', public)):
        flattened = ' '.join(output.split())
        expected = [setup, f'TARGET_BEFORE {condition}', f'ARG NAME {condition} N=1 M=0 O=1']
        expected.append(f'ARG NAME {condition} N=2 M=0 O=11' if unknown and label == 'Native'
                        else f'ARG DIM {condition} N=1 M=1 O=12')
        if result is not None:
            expected.extend([f'TARGET_AFTER {condition}', state, f'FOLLOW {condition}'])
        positions = [flattened.find(event) for event in expected]
        require(all(position >= 0 for position in positions) and positions == sorted(set(positions)),
                f'{label}: VARSIZE observation markers missing or out of order')
        require(len(re.findall(r'^ARG (?:NAME|DIM) ', output, re.M)) == 2
                and (f'TARGET_AFTER {condition}' in output) == (result is not None)
                and (f'STATE {condition}' in output) == (result is not None)
                and (f'FOLLOW {condition}' in output) == (result is not None),
                f'{label}: VARSIZE helper counts or continuation differ')
    if result is not None:
        require('ERB/MAIN.ERB:15:' not in diagnostic and 'MAIN.ERBの15行目' not in native,
                'Unexpected VARSIZE error on normal return')
        return 'return value, helper order and independent result slots'
    require('MAIN.ERBの15行目' in native and 'ERB/MAIN.ERB:15:' in diagnostic,
            'VARSIZE error stop location differs')
    if unknown:
        require('ZZVS_MISSING_2' in native and 'E_VARIABLE: Unknown variable ZZVS_MISSING_1' in diagnostic,
                'VARSIZE dynamic name error differs')
        return 'Native re-evaluates NAME while PyEmuera evaluates DIM before the missing-name stop'
    require('E_INDEX: VARSIZE axis outside rank' in diagnostic
            and ('System.IndexOutOfRangeException:' if condition.endswith('_NEG') else '存在しない次元') in native,
            'VARSIZE axis error differs')
    return 'helper order and dimension error stop; final internal state unobserved'


def verify_strjoin_stopped_projection(case_id, fixture, native, public):
    native_projection, public_projection = map(json.loads, (native, public))
    control = case_id.endswith('_CONTROL_20261116')
    expected = {'RESULT0': 761116, 'RESULT1': 861116, 'RESULTS0': 'A||B|' if control else 'STRING_METHOD_UNUSED',
                'JJ_selected_0_3': ['A', '', 'B', '']}
    for row in (native_projection, public_projection):
        require(row['case_id'] == case_id and row['control'] is control and row['values'] == expected,
                'STRJOIN debugger projection differs')
    outcome = 'quit' if control else 'error'
    [first, second] = public_projection['raw_read_excerpts']
    require(first == second and public_projection['outcome'] == outcome,
            'STRJOIN repeated reads or expected boundary differ')
    log, prompt = first.split('\r\n')
    expression = ast.parse(log, mode='eval').body
    require(prompt == '(Pdb) ' and isinstance(expression, ast.Tuple) and len(expression.elts) == 11,
            'Unexpected STRJOIN debugger literal format')
    actual = [ast.literal_eval(expression.elts[i]) for i in (0, 1, *range(3, 11))]
    require(actual == [outcome, outcome, expected['RESULT0'], expected['RESULT1'], expected['RESULTS0'],
                       (4,), *expected['JJ_selected_0_3']], 'STRJOIN literal read does not match selected storage')
    lines = fixture.splitlines()
    if control:
        require(lines[8] == 'STRJOIN JJ,"|",0,4', 'STRJOIN control fixture differs')
    else:
        suffix = case_id.removeprefix('STRJOIN_METHOD_STOP_STRJOIN_').removesuffix('_20261116')
        start, count = {'NEGATIVE_COUNT': (0, -1), 'NEGATIVE_START': (-1, 1),
                        'START_SIZE_PLUS1': (5, 0), 'END_SIZE_PLUS1': (0, 5)}[suffix]
        require(lines[13] == 'STRJOIN JJ,ZZSM0X2(),ZZSM0X3(),ZZSM0X4()'
                and lines[30] == f'RETURNF {start}' and lines[36] == f'RETURNF {count}',
                'STRJOIN boundary fixture differs')
    return 'selected storage from historical debugger register; Native projection and public literal excerpts'


def verify_active_key_native(case_id, native):
    trigger = 'GETKEYTRIGGERED' in case_id
    command = 'GETKEYTRIGGERED' if trigger else 'GETKEY'
    cases = (('NEG1', -1), ('256', 256)) if '_BOUNDS_' in case_id else (('RELEASED65', 65),)
    lines = native.splitlines()
    run = f'{command}_ACTIVE_RELEASED01'
    require(f'ACTIVATION {run} ACTIVE=1 POLLS=0' in lines and lines[-1] == f'DONE {run}',
            'Native active-window gate or completion differs')
    for suffix, key in cases:
        marker = f'{command}_ACTIVE_{suffix}'
        before = f'BEFORE {marker} ACTIVE=1 A=0 B={key} C=-999 R=701'
        after = f'AFTER {marker} ACTIVE=1 A=1 B={key} C=0 R=701'
        require(lines.count(before) == lines.count(after) == 1 and lines.index(before) < lines.index(after),
                'Native key argument or return snapshot differs')
    return 'Native-only active-window expression readback; public query did not reach the observation'


def verify_permission_or_graphics(case_id, fixture, native, public, diagnostic):
    source = fixture.splitlines()
    nlines, plines = native.splitlines(), public.splitlines()
    if case_id in ('SAVEDENY01', 'SAVEDENYREPLAY01', 'LOADDENY01'):
        filename = case_id.removesuffix('01') + '.ERB'
        command, menu = ('LOADGAME', '何番をロードしますか？') if case_id == 'LOADDENY01' else (
            'SAVEGAME', '何番にセーブしますか？')
        require(source[6:9] == ['@EVENTTRAIN', command, 'RETURN']
                and nlines[:2] == ['Now Loading...', 'BEFORE'] and nlines[2].startswith(f'{filename}の8行目')
                and nlines[3:5] == [command, 'エラー内容：@EVENTTRAIN中でSAVEGAME/LOADGAME命令を実行することはできません'],
                f'Historical Native {command} rejection differs')
        require(plines[:3] == ['Now Loading...', 'BEFORE', menu]
                and '[ 0] （データなし）' in plines and '[19] （データなし）' in plines and plines[-1] == '> '
                and f'ERB/{filename}:8: E_INPUT_EOF:' in diagnostic
                and not any('RETURNED' in t for t in (native, public)),
                f'Historical PyEmuera {command} menu and input EOF differ')
        return f'Historical {command} event-context rejection versus reachable slot menu and EOF'
    name = case_id.rsplit('_',1)[1]
    command = '_method_as_command_' in case_id
    arguments = '0,16,16' if name == 'GCREATE' else '0'
    statement = f'{name} {arguments}' if command else f'B={name}({arguments})'
    require(source[1:4] == [statement, f"PRINTFORML AFTER={{{'RESULT' if command else 'B'}}}", 'PRINTL DONE']
            and nlines == ['Now Loading...', f'AFTER={int(name=="GCREATE")}', 'DONE'],
            'Graphics availability Native witness or invocation form differs')
    if command:
        require(plines[1].startswith('警告Lv2:SEARCHBOUND01.ERB:2行目')
                and plines[2] == statement and 'ERB/SEARCHBOUND01.ERB:2: E_LOAD:' in diagnostic,
                'Graphics METHOD static rejection differs')
    else:
        require(plines == ['Now Loading...']
                and f'ERB/SEARCHBOUND01.ERB:2: E_FUNCTION: Unknown function @{name}' in diagnostic,
                'Graphics expression rejection differs')
    return 'Historical graphics availability and invocation form with reused Native witnesses'


def verify_rand_live_original(case_id, read_text):
    group = case_id.removeprefix('RAND_LIVE_PARENT_20261116_')
    method, _, limit = group.partition('_')
    bound = {'ZERO': 0, 'NEGONE': -1, 'MAXVALUE': 9223372036854775807}[limit]
    call = 'RAND ZZRSBOUND()' if method == 'METHOD' else 'ZZRSOUT = RAND(ZZRSBOUND())'
    source = read_text('fixture').splitlines()
    require(source[2] == 'RANDOMIZE 0' and source[8] == f'ZZRSBND={bound}' and source[18] == call,
            'RAND seed, dynamic bound or callsite differs')

    def snapshot(name, phase):
        cells = read_text(name).split('|')
        require(cells[:3] == ['RNG625', group, phase] and cells[-1] == 'END625',
                'RAND snapshot phase or case differs')
        slots = [cell.split('=',1) for cell in cells[-2].split(',')]
        require([i for i,_ in slots] == [str(i) for i in range(625)], 'RAND snapshot index set differs')
        return dict(cell.split('=',1) for cell in cells[3:-2]), [int(v) for _,v in slots]

    before_vars, before = snapshot('native-before.txt', 'BEFORE')
    require(before_vars == {'R':'777','S':'RNG_SENTINEL','OUT':'888','SENT':'999','HELP':'0'}
            and before[-1] == 624, 'Initial RAND snapshot differs')
    for name, phase in [('native-before-verify.txt','BEFORE_VERIFY'),('public-before.txt','BEFORE'),
                        ('public-before-verify.txt','BEFORE_VERIFY')]:
        require(snapshot(name,phase) == (before_vars,before), 'Pre-call RAND slots or sentinels differ')

    native, public = read_text('native.log'), read_text('public.log')
    stdout, stderr = read_text('stdout.bin'), read_text('stderr.bin')
    marker = f'BOUND COUNT=1 VALUE={bound}'
    continuation = f'AFTER_TARGET {group}'
    require(marker in native.splitlines() and marker in stdout.splitlines(),
            'RAND bound evaluation differs')
    if bound <= 0:
        post_vars, after = snapshot('native-after.txt','AFTER_REJECT')
        require(post_vars == {**before_vars,'HELP':'1'} and after == before,
                'Native rejected RAND advanced or changed selected state')
        replay = json.loads(read_text('public-after-replay.json'))
        require(replay['observation_kind'] == 'new pinned replay at rejected-call boundary'
                and replay['engine_sha256'] == '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
                and replay['state']['slots'] == before
                and replay['state']['variables'] == {'RESULT':777,'RESULTS':'RNG_SENTINEL',
                    'ZZRSOUT':888,'ZZRSSENT':999,'ZZRSHELP':1,'ZZRSBND':bound},
                'Public rejected RAND replay state differs')
        require('MAIN.ERBの19行目' in native and call in native.splitlines()
                and f'RANDの最大値に0以下の値({bound})が指定されました' in native
                and 'ERB/MAIN.ERB:19: E_ARGUMENT: RAND upper bound must exceed lower bound' in stderr
                and not any(continuation in t for t in (native,public,stdout)),
                'RAND rejection and historical diagnostic distinction differ')
        return 'RAND rejection at line 19, historical diagnostic difference and 625 slots preserved in Native and pinned public replay'
    post_vars, after = snapshot('native-after.txt','AFTER_RETURN')
    result = '3318214320664290314'
    expected = {**before_vars,'HELP':'1','R' if method == 'METHOD' else 'OUT':result}
    require(native == public and continuation in native.splitlines()
            and after != before and after[-1] == 2 and post_vars == expected
            and snapshot('public-after.txt','AFTER_RETURN') == (post_vars,after),
            'RAND limit return, result destination or final RNG slots differ')
    return 'RAND Int64 maximum-bound return, destination and exact 625-slot transition'


def verify_bit185_original(case_id, fixture, native, public):
    name = case_id.removeprefix('BITINDEXEFFECT185_')
    start = {'SETBIT': 0, 'CLEARBIT': 2, 'INVERTBIT': 4}[name]
    expected_native = ['0,1,16,32','0,1,16,20','7,6,16,32','7,6,16,16','7,6,16,32','7,6,16,20']
    expected_public = ['1,8,16,32','5,8,16,32','6,8,16,32','2,8,16,32','6,8,16,32','2,8,16,32']
    n_lines, p_lines = native.splitlines(), public.splitlines()
    source = fixture.splitlines()
    require(n_lines[-1] == p_lines[-1] == 'DONE', 'Bit-index batch completion differs')
    for i in (start, start+1):
        tail = f'ZZB{i}X2()' + (f',ZZB{i}X3()' if i%2 else '')
        call = f'{name} ZZBITS:ZZI{i}(),{tail}'
        require(call in source and source[source.index(call)+1].startswith(f'PRINTFORML INDEXBIT{i} DATA='),
                'Bit-index fixture callsite differs')
        n_suffix = 'IDX=4 COUNT=6 ORDER=211311' if i%2 else 'IDX=2 COUNT=3 ORDER=211'
        p_suffix = 'IDX=1 COUNT=3 ORDER=123' if i%2 else 'IDX=1 COUNT=2 ORDER=12'
        label = f'INDEXBIT{i} DATA='
        require([line for line in n_lines if line.startswith(label)] == [f'{label}{expected_native[i]} {n_suffix}']
                and [line for line in p_lines if line.startswith(label)] == [f'{label}{expected_public[i]} {p_suffix}'],
                'Historical bit-index destination array, helper count or order differs')
    return 'Historical difference in dynamic destination index and storage for one and two bit operands'


def verify_printform_four_original(case_id, fixture, native, public, diagnostic=None):
    source = fixture.splitlines()
    if 'RUNTIME_PARSE_INVALID' in case_id:
        call = 'PRINTFORMS ZZBADFORMTEXT()'
        before = 'BEFORE_RUNTIME_PARSE A=0 B=71 R=701 RS=[KEEP]'
        helper = 'BADFORMTEXT_HELPER_ENTERED'
        require(source[7] == call and source[-1] == 'RETURNF "X={1+}"',
                'Runtime FORM failure fixture differs')
        nlines, plines = native.splitlines(), public.splitlines()
        require(all(x.count(before) == x.count(helper) == 1
                    and x.index(before) < x.index(helper) for x in (nlines, plines)),
                'Runtime FORM failure entry sequence differs')
        require(nlines[nlines.index(helper)+1].startswith('MAIN.ERBの8行目')
                and call in nlines and 'エラー内容：式が異常です' in nlines
                and 'ERB/MAIN.ERB:8: E_SYNTAX: 式が異常です' in diagnostic
                and not any('UNREACHABLE_AFTER_RUNTIME_PARSE' in text for text in (native, public)),
                'Runtime FORM error timing, callsite or category differs')
        return 'Dynamic PRINTFORMS error after the helper, with matched syntax category and line-8 stop'
    name = case_id.removeprefix('FORM_CURRENT_').split('_',1)[0]
    dynamic = name == 'PRINTFORMS'
    newline = name == 'PRINTFORML'
    calls = [line for line in source if line.startswith((name+' X=', name+' ZZ'))]
    expected_calls = ([f'{name} ZZFORMTEXT({i})' for i in (1,9,2)] + [f'{name} ZZEMPTY()']
                      if dynamic else [f'{name} X={{ZZN({a})}}  Y=%ZZS({b})%' for a,b in ((1,2),(9,8),(3,4))])
    skip = source.index('SKIPDISP 1')
    require(calls == expected_calls and source[skip:skip+3] == ['SKIPDISP 1', calls[1], 'SKIPDISP 0'],
            'PRINTFORM-family fixture call or skip placement differs')

    def state(label, a, c, e, result):
        return f'{label}_{name} A={a} C={c} E={e} B=71 R={result} RS=[KEEP]'

    def rendered(index, value):
        text = f'PREFIX{index}[X={value}  Y=left  right'
        tail = f']SUFFIX{index}'
        return [text,tail] if newline else [text+tail]

    expected = ['Now Loading...',state('BEFORE_FIRST',0,0,0,701),*rendered(1,11),
                state('AFTER_FIRST',12,int(dynamic),0,701),state('AFTER_SKIP',12,int(dynamic),0,0),
                state('BEFORE_SECOND',12,int(dynamic),0,0),*rendered(2,13),
                state('AFTER_SECOND',1234,12 if dynamic else 0,0,0)]
    if dynamic:
        expected += [f'BEFORE_EMPTY_{name}',f'EMPTY_RECORD_END_{name}',state('AFTER_EMPTY',1234,12,1,0)]
    expected.append(f'DONE_{name}_COUNTED_SKIP_STATE')
    require(native == public and native.splitlines() == expected,
            'PRINTFORM-family output spacing, helper order, skip state or sentinel differs')
    return 'PRINTFORM-family rendered text, skip suppression, helper order and retained sentinels'


def verify_color_fromname_finite(case_id, fixture, native, public):
    group = case_id.removeprefix('COLOR_FROMNAME_FINITE_20261116_')
    method = group.startswith('METHOD_')
    color, value = {'MIXED': ('rEd', 0xFF0000), 'UNKNOWN': ('ZZ_NO_COLOR', -1), 'EMPTY': ('', -1)}[group.rsplit('_',1)[1]]
    route = 'COLOR_FROMNAME ZZCFNAME()' if method else 'ZZCFDEST=COLOR_FROMNAME(ZZCFNAME())'
    source = fixture.splitlines()
    require(source[3] == f"ZZCFINPUT '= {json.dumps(color)}"
            and source[10] == route
            and source[-4:] == ['@ZZCFNAME','#FUNCTIONS','ZZCFCOUNT+=1','RETURNF ZZCFINPUT'],
            'Color-name input, route or helper mismatch')
    result, destination = (value, 951116) if method else (761116, value)
    expected = [
        'Now Loading...', f'BEGIN {group}',
        f'BEFORE {group} R0=761116 R1=861116 RS=[KEEP_RS] D=951116 C=0',
        '※※※ログファイルをemuera.logに出力しました※※※',
        f'AFTER {group} R0={result} R1=861116 RS=[KEEP_RS] D={destination} C=1',
        f'DONE {group}',
    ]
    require(native == public and native.splitlines() == expected,
            'Color-name result, destination, preserved sentinels or helper count differs')
    return 'Color-name lookup value, one helper evaluation, scoped destination and retained sentinels'


def verify_csv_numeric_sp_original(case_id, fixture, native, public):
    operator = 'CSVBASE' if '_CSVBASE_' in case_id else 'CSVCSTR'
    expression = '_EXPR_' in case_id
    route = f"{operator}_{'EXPR' if expression else 'CMD'}_OPTIONAL_ON"
    source = fixture.splitlines()
    helper_args = [(30, 99, 1), (10, 1, 0), (10, 1)]
    n_lines = native.splitlines()
    p_lines = public.splitlines()
    if operator == 'CSVCSTR':
        # The capture wrapped the first result at a fixed display width.
        line, = [i for i, item in enumerate(n_lines) if item.startswith(f'AFTER_{route}_0 ')]
        n_lines[line:line+2] = [n_lines[line] + n_lines[line+1]]
    require(n_lines == p_lines and p_lines[-1] == f'DONE_{route}',
            'SP-separated CSV observations differ outside the recorded wrapping')
    for i, args in enumerate(helper_args):
        arguments = ','.join(f'ZZC{i}H{j}()' for j in range(len(args))) + (',' if i == 2 else '')
        if expression:
            dest = 'C=' if operator == 'CSVBASE' else "STR:0 '= "
            call = f'{dest}{operator}({arguments})'
        else:
            call = f'{operator} {arguments}'
        require(call in source, 'SP-separated CSV callsite differs')
        for j, value in enumerate(args):
            entry = source.index(f'@ZZC{i}H{j}')
            require(source[entry+5] == f'RETURNF {value}', 'SP-separated CSV argument fixture differs')
        tag = f'{route}_{i}'
        before = f'BEFORE_{tag}'
        begin = p_lines.index(before)
        order = '123'[:len(args)]
        trace = [f'HELPER_{j} COUNT={j} ORDER={order[:j]}' for j in range(1,len(args)+1)]
        integer = (1902 if i == 0 else 0) if operator == 'CSVBASE' else 777
        string = 'SP_TAIL_CSTR' if i == 0 else ''
        result = str(integer) if operator == 'CSVBASE' else f'[{string}]'
        dest_i = integer if operator == 'CSVBASE' and not expression else 777
        dest_s = string if operator == 'CSVCSTR' and not expression else 'SENTINEL'
        after = f'AFTER_{tag} VALUE={result} INT={dest_i} STR=[{dest_s}] COUNT={len(args)} ORDER={order}'
        require(p_lines[begin+1:begin+2+len(args)] == [*trace,after],
                'SP-separated CSV value, helper order or destination differs')
    return 'SP and normal character selection, explicit/omitted selector, argument order and result destination'


def verify_methodstyle135(case_id, fixture, native, check, diagnostic):
    variant = case_id.removeprefix('METHODSTYLECHECK_')
    command = 'TOFULL' if variant.startswith('TOFULL') else 'TOHALF'
    missing = variant.endswith('MISSING')
    instruction = command if missing else f'{command} 1'
    description = '引数の数が間違っています' if missing else '第1引数の型が間違っています'
    warning = f'警告Lv2:<RUN>\\ERB\\SEARCHBOUND01.ERB:2行目:{command}関数:{description}'
    require(fixture.splitlines() == ['@SYSTEM_TITLE', instruction, 'PRINTL AFTER', 'QUIT'],
            'Method-style static diagnostic fixture differs')
    native_warnings = [line for line in native.splitlines() if line.startswith('警告')]
    require(native_warnings == [warning] and '<RUN>\\ERB\\SEARCHBOUND01.ERB読み込み中' in native
            and 'ファイル解析終了：Analysis.logに出力します' in native,
            'Native static warning or analysis scope differs')
    require(check.startswith('PyEmuera 3.0.0 | static scan + declarations only')
            and '0 known issue(s); 0 dynamic calls deferred' in check and not diagnostic,
            'PyEmuera 3.0.0 static scan outcome differs')
    return 'Static TOHALF/TOFULL line-2 warning versus PyEmuera 3.0.0 check; gameplay was outside both observations'


def verify_tostr_current(case_id, fixture, native, public, diagnostic, saved_log=None):
    method = '_CMD_' in case_id
    route = 'cmd' if method else 'expr'
    invalid = '_INVALID_STANDARD_' in case_id
    condition = f"{route}-{'invalid-standard' if invalid else 'named-formats'}"
    source = fixture.splitlines()
    require(source[:2] == ['@SYSTEM_TITLE', f'PRINTL CASE {condition}']
            and 'RESULT=701' in source and 'RESULTS=KEEP' in source,
            'TOSTR case fixture or initial sentinels differ')
    if invalid:
        call = 'TOSTR ZZV(),ZZFMT()' if method else "STR:0 '= TOSTR(ZZV(),ZZFMT())"
        prefix = ['Now Loading...', f'CASE {condition}', 'BEFORE_T0', 'VALUE A=1 B=1', 'FORMAT A=2 B=12']
        message = 'TOSTR関数の書式指定が間違っています'
        nlines = native.splitlines()
        require(source[12] == call and 'STR:1 \'= "Z"' in source,
                'Invalid TOSTR condition differs')
        require(nlines[:5] == prefix and nlines[5].startswith('MAIN.ERBの13行目')
                and nlines[6:8] == [call, f'エラー内容：{message}'],
                'Native TOSTR format diagnostic, order or stop differs')
        require(public.splitlines() == prefix
                and diagnostic.splitlines() == [f'ERB/MAIN.ERB:13: E_ARGUMENT: {message}', '  at @SYSTEM_TITLE ERB/MAIN.ERB:13'],
                'PyEmuera TOSTR format diagnostic or stop differs')
        require(not any(f'DONE_{condition}' in text or 'OUT_T0=' in text for text in (native, public)),
                'Unexpected post-error TOSTR observations')
        return 'Invalid format helper order and line-13 diagnostic in both engines'
    values = ('-15', '-0015', 'FFFFFFFFFFFFFFF1', '-ZZ', '0', '0000', '0', 'ZZ')
    expected = ['Now Loading...', f'CASE {condition}']
    for i, result in enumerate(values):
        default_format = i in (0,4)
        tag = f'T{i}'
        expected.extend((f'BEFORE_{tag}', 'VALUE A=1 B=1'))
        if not default_format:
            expected.append('FORMAT A=2 B=12')
        state = 'A=1 B=1' if default_format else 'A=2 B=12'
        expected.extend((f'OUT_{tag}=[{result}]', f'STATE_{tag} {state} C=71',
                         f"ROUTE_{tag} R=701 RS=[{result if method else 'KEEP'}] HOLD=[OTHER]"))
    expected.append(f'DONE_{condition}')
    require(native == saved_log and native.splitlines() == expected and public.splitlines()[:len(expected)] == expected,
            'TOSTR output, argument order, destination or sentinel differs')
    return 'Eight TOSTR formats, argument order and destination with retained sentinels'


def verify_active_real_original(case_id, fixture, native, public):
    condition = case_id.removeprefix('ACTIVE_REAL_20261116_')
    source = fixture.splitlines()
    require('D=ISACTIVE()' in source and source[-4:] == ['@ZZKEYARG', '#FUNCTION', 'A+=1', 'RETURNF B'],
            'Foreground fixture or key helper differs')
    state_prefix = 'STATE ACTIVE='
    sentinels = 'R0=701 R1=861116'
    states = [f'{state_prefix}{active} PHASE={phase} {sentinels}' for active, phase in ((0, 0), (1, 1), (0, 2))]
    startup = f'{state_prefix}1 PHASE=0 {sentinels}'
    finish = ['PHASE FINAL_INACTIVE', 'DONE OWN_ACTIVE_CONTROL']
    for text, expected in ((native, [startup, *states]), (public, states)):
        lines = text.splitlines()
        require([line for line in lines if line.startswith(state_prefix)] == expected
                and lines[-2:] == finish, 'Observed foreground transition or completion differs')
        if condition == 'ISACTIVE_010':
            continue
        cmd, _, token = condition.rpartition('_')
        key = {'NEG1': -1, '65': 65, '256': 256}[token]
        before = f'BEFORE {condition} ACTIVE=1 COUNT=0 R0=701'
        after = f'AFTER {condition} ACTIVE=1 COUNT=1 KEY={key} VALUE=0 R0=701'
        guard = 'SENTINELS R0=701 R1=861116 RS=[KEY_KEEP]'
        fixture_start = next((i for i, line in enumerate(source) if line.startswith(f'PRINTFORML BEFORE {condition} ')), -1)
        require(fixture_start >= 3 and source[fixture_start-2] == f'B={key}'
                and source[fixture_start+2] == f'C={cmd}(ZZKEYARG())'
                and source[fixture_start+3].startswith(f'PRINTFORML AFTER {condition} '),
                'Foreground key fixture callsite differs')
        required = [states[1], before, after, guard, states[2]]
        require(all(lines.count(marker) == 1 for marker in required)
                and [lines.index(marker) for marker in required] == sorted(lines.index(marker) for marker in required),
                'Observed foreground key value, helper count, or sentinel order differs')
    if condition == 'ISACTIVE_010':
        return 'Inactive/active/inactive transition, with separate Native startup-active sample'
    return 'Active key query, one argument evaluation, zero result, retained sentinels and continuation'


def verify_active_key_cold(case_id, fixture, native, public):
    order = 'G_FIRST' if '_G_FIRST_' in case_id else 'T_FIRST'
    vector = [1, 0, 1, 0] if order == 'G_FIRST' else [1, 1, 0, 1]
    names = ('GETKEY', 'GETKEYTRIGGERED') if order == 'G_FIRST' else ('GETKEYTRIGGERED', 'GETKEY')
    calls = [f'ZZVAL:{i}={name}(ZZCOLD65ARG())' for i, name in enumerate(names * 2)]
    lines = fixture.splitlines()
    wait = lines.index('ONEINPUTS')
    require(lines[wait+2:wait+6] == calls and lines[-2:] == ['A+=1', 'RETURNF 65'],
            'Cold key observation fixture changed')
    values = ' '.join(f'V{i}={value}' for i, value in enumerate(vector))
    sample = f'COLD_SAMPLE ORDER={order} AP=1 AQ=1 {values} H=4 R0=701 R1=861116 INPUT='
    for text, detail in ((native, '[\nA]'), (public, '[A]')):
        normalized = text.replace('\r\n', '\n')
        wanted = ['COLD_INITIAL_ZERO VALUE=0\n', f'WAIT_ONEINPUTS ORDER={order} H=0\n',
                  sample+detail+'\n', 'COLD_DUMP_NOT_AUTO_PASS\n']
        require(all(normalized.count(marker) == 1 for marker in wanted)
                and [normalized.index(marker) for marker in wanted] == sorted(normalized.index(marker) for marker in wanted),
                'Cold key state, argument count, input or marker order differs')
    return 'Cold key evaluation order after ONEINPUTS A, active state, four helper calls and selected RESULT/RESULTS'


def verify_charasave208_original(case_id, fixture, native, public):
    operation = case_id.removeprefix('CHARASAVE208_').removeprefix('command_or_syntax_').removeprefix('expression_function_')
    required_calls = {
        'SAVECHARA': ('SAVECHARA "case208one", "metadata208", 1',),
        'LOADCHARA': ('LOADCHARA "case208one"', 'LOADCHARA "absent208"'),
        'CHKCHARADATA': ('A = CHKCHARADATA("case208one")', 'A = CHKCHARADATA("absent208")'),
        'FIND_CHARADATA': ('A = FIND_CHARADATA("case208*")', 'A = FIND_CHARADATA("absent208*")'),
    }
    require(all(call in fixture.splitlines() for call in required_calls[operation]),
            'Character-save fixture calls differ')
    expected = (
        '3|0|10|20', '1|----', '0', '0|3|208|0|1|2', '208|3',
        '0|metadata208', '1|case208one', '10|MutatedTen|999|mutated-string',
        '1|4', '10|SavedTen', '-107|saved-string-208', '10|MutatedTen|999|mutated-string',
        '0|CSV0|20|CSV20', '208|0|1|2', '2|0|20', '1|3|0|20|10',
        'SavedTen|-107|saved-string-208', '208|0|1|-1', '0|metadata208',
        '0|3|10|SavedTen|-107|saved-string-208',
    )
    rows = [f'C{number:02d}={value}' for number, value in enumerate(expected, 1)]
    require(native == public, 'Saved character transcripts differ')
    require(native.splitlines() == ['Now Loading...', *rows, 'DONE208'],
            'Character-save checkpoints or continuation differ')
    return 'Character save/append restore, metadata and search, missing-data handling and 20 selected state checkpoints'


def verify_varsave207_original_stop(case_id, fixture, native, public, diagnostic):
    command, marker, call_start = {
        'VARSAVE207_SAVEVAR_STOP': ('SAVEVAR', 'BEFORE_SAVE', 'SAVEVAR "case207_roundtrip","caption207",'),
        'VARSAVE207_LOADVAR_STOP': ('LOADVAR', 'BEFORE_MISSING', 'LOADVAR "case207_missing"'),
    }[case_id]
    call = fixture.splitlines()[14]
    require(call.startswith(call_start), 'Variable-persistence stop fixture differs')
    native_lines = native.splitlines()
    require(native_lines[0:2] == ['Now Loading...', marker]
            and native_lines[3].startswith('SEARCHBOUND01.ERBの15行目')
            and native_lines[4] == call
            and native_lines[5] == 'エラー内容：この機能は現バージョンでは使えません',
            'Native variable-persistence stop marker, call or diagnostic differs')
    public_lines = public.splitlines()
    require(len(public_lines) == 3 and public_lines[:2] == ['Now Loading...', marker]
            and 'emuera.logに出力しました' in public_lines[2],
            'PyEmuera variable-persistence output differs')
    expected = f'ERB/SEARCHBOUND01.ERB:15: E_SOURCE_UNIMPLEMENTED: {command} is NotImplCodeEE'
    require(expected in diagnostic and 'at @SYSTEM_TITLE ERB/SEARCHBOUND01.ERB:15' in diagnostic,
            'PyEmuera variable-persistence stop category or location differs')
    require(not any(re.search(r'\b(?:[OM]\d\d_|END207)', text) for text in (native, public, diagnostic)),
            'Unexpected post-command marker')
    return 'SAVEVAR/LOADVAR unsupported stop at line 15; post-command checkpoints unreached'


def verify_data_query_boundary(case_id, spec, fixture, native, public):
    condition = case_id.removeprefix('DATA_QUERY_BOUNDARY_20261116_')
    group = 'ENUM' if condition.startswith('FIND_') else 'CORRUPT'
    helper, result_d, result_0 = {
        'CHKDATA_EXPR_CORRUPT': ('ZZSLOT', 4, 777),
        'CHKDATA_METHOD_CORRUPT': ('ZZSLOT', 666, 4),
        'CHKCHARA_EXPR_CORRUPT': ('ZZFILENAME', 4, 777),
        'FIND_EXPR_NOMATCH_STATE': ('ZZNOMATCH', 0, 777),
        'FIND_EXPR_TWO_MATCH': ('ZZPATTERN', 2, 777),
    }[condition]
    source = fixture.splitlines()
    target_index = spec['target_line'] - 1
    require(source[target_index:target_index + 2] == [spec['exact_query'], f'PRINTL AFTER {condition}']
            and helper + '()' in spec['exact_query'], 'Data query callsite differs')

    def observe(text):
        lines = text.splitlines()
        prefix = f'S0_OBS {condition} ['
        diagnostics = [line.removeprefix(prefix)[:-1] for line in lines
                       if line.startswith(prefix) and line.endswith(']')]
        require(len(diagnostics) == 1 and diagnostics[0], 'Data query RESULTS:0 absent or ambiguous')
        second = 'dqb_second_20261116' if result_d == 2 else 'SENTINEL1'
        markers = [
            f'BEFORE {condition} D0=666 R0=777 R1=778 R2=779',
            f'TRACE_BEFORE {condition} E=0 F=0',
            f'AFTER {condition}',
            f'OBS {condition} D0={result_d} R0={result_0} R1=778 R2=779',
            f'{prefix}{diagnostics[0]}]',
            f'S1_OBS {condition} [{second}]',
            f'S2_OBS {condition} [SENTINEL2]',
            f'GUARD_OBS {condition} A0=761116 F9=861116 M=951116',
            f'TRACE_OBS {condition} E=1 F=1',
            f'DONE {group}',
        ]
        require(all(lines.count(marker) == 1 for marker in markers), 'Data query state or continuation differs')
        indices = [lines.index(marker) for marker in markers]
        require(indices == sorted(indices), 'Data query marker order differs')
        call = f'HELP {helper} E=1 F=1'
        require([line for line in lines[indices[1]:indices[2]] if line.startswith('HELP ')] == [call],
                'Data query argument helper trace differs')
        return diagnostics[0]

    actual = [observe(native), observe(public)]
    if group == 'CORRUPT':
        require(actual[0] != actual[1] and 'SENTINEL0' not in actual, 'Corrupt-data diagnostic distinction differs')
        if condition == 'CHKCHARA_EXPR_CORRUPT':
            require(actual[1] == 'Truncated native binary save at byte 0', 'PyEmuera character diagnostic differs')
        return 'Corrupt-data result destination, sentinels, single argument evaluation, continuation and diagnostic difference'
    expected = 'dqb_corrupt_20261116' if result_d == 2 else 'SENTINEL0'
    require(actual == [expected, expected], 'Observed character enumeration or untouched RESULTS:0 differs')
    return 'Character enumeration count, observed name order, result sentinels and continuation'


def verify_reset_state(case_id, fixture, native, public):
    reset_global = case_id == 'RESETGLOBAL198_RESETGLOBAL'
    command = 'RESETGLOBAL' if reset_global else 'RESETDATA'
    require(fixture.splitlines().count(command) == 2, 'Reset and repeat fixture commands differ')
    keys = ('A', 'G0', 'G1', 'GS0', 'UG0', 'UG1', 'UG2', 'UGS0', 'UGS1', 'N0', 'N1',
            'S0', 'S1', 'LOCAL0', 'LOCALS0', 'CHARANUM', 'STYLE')
    before = ('99', '50', '51', '[BUILTIN]', '70', '80', '90', '[CHANGED0]', '[CHANGED1]',
              '110', '120', '[CHANGEDA]', '[CHANGEDB]', '123', '[LOCALTEXT]', '1', '1')
    if reset_global:
        after = ('99', '0', '0', '[]', '7', '8', '9', '[LEFT]', '[RIGHT]', *before[9:])
    else:
        after = ('0', *before[1:9], '11', '12', '[A]', '[B]', '0', '[]', '0', '0')
    only_style = case_id.endswith('_STYLE')
    for log, value in ((native, after), (public, after if reset_global else (*after[:-1], '1'))):
        fields = ('STYLE',) if only_style else (keys if reset_global else keys[:-1])
        def selected(phase, values):
            return [f'{phase} {key}={item}' for key, item in zip(keys, values) if key in fields]
        trace = [line for line in log.splitlines()
                 if line.startswith(('before ', 'after ', 'again ')) and line.split(' ', 1)[1].split('=', 1)[0] in fields]
        require(trace == selected('before', before)+selected('after', value)+selected('again', value)
                and 'DONE' in log.splitlines(), 'Reset values or repeated reset differ')
    return ('GETSTYLE differs after RESETDATA and repeat' if only_style else
            'selected variables and result after initial and repeated reset')


def verify_encodeuni_index_stop(case_id, fixture, native, public, diagnostic):
    negative = 'negative' in case_id
    commands = fixture.splitlines()
    require(commands[7] == 'C=ENCODETOUNI("A",ZZ_IDX())'
            and commands[-1] == ('RETURNF -1' if negative else 'RETURNF 1'),
            'ENCODETOUNI fixture or index differs')
    sentinels = 'R0=701 R1=702 S0="S0" S1="S1"'
    expected = [f'SENTINEL_BEFORE {sentinels}', f'INDEX_HELPER_ENTRY COUNT=1 {sentinels}']
    for log in (native, public):
        trace = [line for line in log.splitlines()
                 if line.startswith(('SENTINEL_BEFORE ', 'INDEX_HELPER_ENTRY ', 'AFTER_TARGET ', 'DONE'))]
        require(trace == expected, 'ENCODETOUNI helper, sentinel or continuation differs')
    detail = '(-1)が負の値です' if negative else '(1)が第１引数の文字列(A)の文字数を超えています'
    require('MAIN.ERBの8行目でエラー' in native and detail in native
            and 'ERB/MAIN.ERB:8: E_INDEX: UTF-16 index outside string' in diagnostic,
            'ENCODETOUNI stop or diagnostic differs')
    return 'one index-helper evaluation, unchanged pre-stop sentinels and line-8 bounds error'


def verify_kanalog(case_id, fixture, native, public):
    if case_id == 'KANALOG02':
        require('FORCEKANA 2' in fixture.splitlines() and 'PRINTKL ｱ' in fixture.splitlines(),
                'Kana single-scalar fixture differs')
        require(native.splitlines() == ['Now Loading...', 'BEFORE', 'ｱ']
                and public.splitlines() == ['Now Loading...', 'BEFORE', 'あ'],
                'Kana scalar in saved log differs')
        return 'Native U+FF71 and PyEmuera U+3042 in the saved log before AFTER'
    samples = {
        'MODE0': ('[あアｱ A]', '[あアｱ A]'),
        'MODE1': ('[アアｱ A]', '[アアｱ A]'),
        'MODE2': ('[ああｱ A]', '[あああ A]'),
        'MODE3': ('［あああ　Ａ］', '［あああ　Ａ］'),
    }
    require([line for line in fixture.splitlines() if line.startswith('FORCEKANA ')]
            == [f'FORCEKANA {n}' for n in range(4)], 'Kana four-mode fixture differs')
    for i, log in enumerate((native, public)):
        require(log.splitlines() == ['Now Loading...', 'BEGIN', *[line for mode, pair in samples.items()
                                    for line in (mode, pair[i])]], 'Kana mode output differs')
    return 'four FORCEKANA saved-log mode outputs; mode 2 differs'


def verify_log_domain(case_id, fixture, native, public, diagnostic):
    command = 'LOG10' if case_id.startswith('LOG10') else 'LOG'
    returns = case_id == 'LOGEXPRTHRESHOLD03'
    argument = 3 if returns else (-1 if 'NEG' in case_id else 0)
    source = fixture.splitlines()
    require(source[7] == f'C={command}(ZZ_ARG())' and source[-1] == f'RETURNF {argument}',
            'LOG fixture function, line or argument differs')
    sentinels = 'R0=701 R1=702 S0="S0" S1="S1"'
    expected = [f'BEFORE {sentinels}', f'HELPER_ENTRY COUNT=1 {sentinels}']
    if returns:
        expected += ['AFTER_TARGET C=1 R0=701 R1=702', 'AFTER_TARGET S0="S0" S1="S1"', 'DONE']
    for label, log in (('Native', native), ('PyEmuera', public)):
        marked = [line for line in log.splitlines()
                  if line.startswith(('BEFORE ', 'HELPER_ENTRY ', 'AFTER_TARGET ', 'DONE'))]
        require(marked == expected, f'{label}: LOG helper, sentinels or continuation differs')
    if returns:
        require(not re.search(r'\bE_[A-Z_]+:', diagnostic), 'Unexpected LOG threshold diagnostic')
        return 'LOG(3), one helper evaluation, integer result 1 and unchanged sentinels'
    require('MAIN.ERBの8行目でエラー' in native
            and '対数関数の引数に0以下の値が指定されました' in native
            and 'ERB/MAIN.ERB:8: E_ARITH: Math domain error' in diagnostic,
            'LOG domain diagnostic or stop location differs')
    return 'nonpositive domain stop after the helper; independent sentinels observed before stopping'


def verify_opdec_original(case_id, fixture, native, public, diagnostic, read_text):
    scenario = case_id.removeprefix('OPDEC_20261115_')
    def trace(log):
        return [line for line in log.splitlines() if line.startswith(('REVIEW ', 'EVENT '))]

    if scenario in ('dec-edge-pre', 'dec-edge-post'):
        high = 9223372036854775807
        pre = scenario.endswith('-pre')
        result = high if pre else -9223372036854775808
        require(('C=--ZZREVD:ZZIDX()' if pre else 'C=ZZREVD:ZZIDX()--') in fixture.splitlines(),
                'Expected prefix or postfix decrement of indexed variable')
        seen = [f'REVIEW BEFORE {scenario}', 'EVENT INDEX A=1', f'REVIEW RETURN C={result} D0={high}',
                'EVENT INDEX A=1', f'REVIEW AFTER C={result} A=1 B=0 D0={high} D1=99 S=[ab]',
                f'REVIEW DONE {scenario}']
        require(trace(native) == trace(public) == seen and read_text('public_log') == native,
                'Decrement wrap, evaluation count or continuation differs')
        require(not re.search(r'\bE_[A-Z_]+:', diagnostic), 'Unexpected wrapping-decrement diagnostic')
        return 'signed MinValue decrement, selected returned and stored values, and indexed helper count'
    definitions = {
        'dec-double-post': ('C=A----', '後置の単項演算子が複数存在しています', 'E_SYNTAX'),
        'dec-post-nonlvalue': ('C=(A+1)--', '変数以外をインクリメントすることはできません', 'E_REFERENCE'),
        'dec-post-readonly': ('C=ZZCONST--', '変更できない変数をインクリメントすることはできません', 'E_READONLY'),
        'dec-post-string-type': ('C=LOCALS--', "文字列型に後置単項演算子'--'は適用できません", 'E_TYPE'),
        'dec-pre-and-post': ('C=--A--', 'インクリメント・デクリメントを前置・後置両方同時に使うことはできません', 'E_REFERENCE'),
        'dec-string-type': ('C=--LOCALS', "文字列型に単項演算子'--'は適用できません", 'E_TYPE'),
        'dec-badindex-post': ('C=ZZREVD:ZZIDX()--', '配列型変数ZZREVDの第１引数(2)は配列の範囲外です', 'E_INDEX'),
    }
    statement, reason, code = definitions[scenario]
    indexed = scenario == 'dec-badindex-post'
    line = 13 if indexed else 12
    label = scenario if indexed else scenario.replace('dec-', 'incdec-', 1)
    markers = [f'REVIEW BEFORE {label}'] + (['EVENT INDEX A=1'] if indexed else [])
    require(fixture.splitlines()[line-1] == statement and trace(native) == trace(public) == markers,
            'Decrement fixture, reached markers or helper effects differ')
    require(f'REVIEW.ERBの{line}行目でエラー' in native and f'エラー内容：{reason}' in native
            and f'ERB/REVIEW.ERB:{line}: {code}:' in diagnostic,
            'Decrement stop site or diagnosis differs')
    if indexed:
        require(reason in diagnostic, 'Array bounds diagnostic body differs')
    return 'decrement error stop and observed pre-stop trace; final internal state unobserved'


def verify_csvbase_asymmetry(case_id, fixture, native, public, diagnostic, read_text):
    lower_base = 'BASE_LT_MAXBASE' in case_id
    sizes = (100, 101) if lower_base else (101, 100)
    result = 1902 if lower_base else 0
    require(read_text('sizes').splitlines() == [f'BASE,{sizes[0]}', f'MAXBASE,{sizes[1]}'],
            'Declared BASE and MAXBASE dimensions differ')
    character = ['NO,10', 'NAME,ASYM10', 'CFLAG,0,0', 'BASE,99,901']
    require(read_text('character').splitlines() == character + (['BASE,100,1902'] if lower_base else []),
            'CSVBASE character data differs')
    normal = case_id.endswith('NORMAL_BOTH')
    roles = ('EXPR', 'CMD') if normal else (('EXPR',) if case_id.endswith('EXPR_MAX_ERROR') else ('CMD',))
    expected = [f'AB_SIZE BASE={sizes[0]} MAXBASE={sizes[1]} CHARS=0']
    for role in roles:
        expected.extend([f'AB_BEFORE_{role}', 'AB_HELPER_1 H=1 ORDER=1', 'AB_HELPER_2 H=2 ORDER=12'])
        if normal:
            returned = 701 if role == 'EXPR' else result
            expected.append(f'AB_AFTER_{role} VALUE={result} R={returned} RS=[KEEP] H=2 ORDER=12')
    if normal:
        expected.append('AB_DONE')
    for output in (native, public):
        require([line for line in output.splitlines() if line.startswith('AB_')] == expected,
                'CSVBASE dimension gate, helper order or selected result differs')
    source = fixture.splitlines()
    require(f'FLAG:9={100 if normal else 101}' in source, 'CSVBASE query index differs')
    if normal:
        require(not re.search(r'\bE_[A-Z_]+:', diagnostic), 'Unexpected error after successful CSVBASE calls')
        return 'asymmetric dimensions, both destinations, helper order and unchanged sentinel'
    command = 'C=CSVBASE(AB_NO(),AB_INDEX())' if roles == ('EXPR',) else 'CSVBASE AB_NO(),AB_INDEX()'
    require(source[14] == command and 'MAIN.ERBの15行目でエラー' in native
            and 'ERB/MAIN.ERB:15: E_INDEX:' in diagnostic, 'CSVBASE bounds stop differs')
    return 'asymmetric dimensions and helper order before both engines stop at index 101'


def verify_saveio_observation(case_id, fixture, native, public, diagnostic, read_text):
    name = case_id.removeprefix('SAVEIO204_')
    condition, command = {
        'save_directory_collision': ('directory_at_slot_path', 'SAVEDATA 3,"collision204"'),
        'save_negative_before_caption': ('negative_slot_and_caption_division_by_zero', 'SAVEDATA ZZ204SLOT(),ZZ204CAPTION()'),
        'load_missing': ('missing_slot', 'LOADDATA 3'),
    }[name]
    require(fixture.splitlines()[4] == command, 'Unexpected save or load command at line 5')
    collision = name == 'save_directory_collision'
    for channel, location in (('native', 'save03.sav'), ('public', '.pyemuera/saves/3.json')):
        initial = json.loads(read_text(channel + '_initial'))
        require(initial['kind'] == condition and initial['engine_relative_slot_path'] == location
                and initial['initial_exists'] is collision
                and (not collision or initial['initial_type'] == 'directory'),
                'Incorrect initial save slot state')
    require(read_text('native_repeat') == native, 'Native save I/O repeats differ')
    for output, continues in ((native, collision), (public, name == 'load_missing')):
        actual = [line for line in output.splitlines() if line in ('BEFORE', 'AFTER')]
        require(actual == (['BEFORE', 'AFTER'] if continues else ['BEFORE']),
                'Save I/O continuation differs')
    if collision:
        require('SAVEDATA命令によるセーブ中に予期しないエラーが発生しました' in native
                and 'ERB/SEARCHBOUND01.ERB:5: E_SAVE_IO:' in diagnostic,
                'Directory collision diagnosis differs')
        return 'Native reports a write failure and continues; PyEmuera stops at SAVEDATA'
    require('SEARCHBOUND01.ERBの5行目でエラー' in native, 'Native save I/O stop differs')
    if name == 'load_missing':
        require('不正なデータをロードしようとしました' in native and 'E_SAVE' not in diagnostic,
                'Missing-load behavior differs')
        return 'Native stops on missing LOADDATA; PyEmuera continues'
    require('負の値(-1)' in native and 'ERB/SEARCHBOUND01.ERB:14: E_ARITH:' in diagnostic
            and '@ZZ204CAPTION' in diagnostic, 'Slot rejection or caption evaluation boundary differs')
    return 'Native rejects the negative slot before evaluating the caption; PyEmuera reaches the caption'


def verify_global_save_observation(case_id, case, read_text):
    stages = ('INITIAL', 'MISSING', 'PRE_SAVE', 'SAVED', 'MUTATED', 'RESTORED', 'REPEATED')
    fields = ('G0', 'G1', 'GS0', 'GS1', 'UG0', 'UG1', 'UG2', 'UGS0', 'UGS1', 'A', 'DAY',
              'FLAG0', 'SAVESTR0', 'N0', 'N1', 'S0', 'S1', 'LOCAL0', 'LOCALS0', 'R', 'R1', 'RS', 'RS1')
    marker_order = ['MISSING_CONTINUED', 'SAVE_CONTINUED', 'LOAD_CONTINUED', 'REPEAT_CONTINUED', 'DONE']

    def states(text):
        lines = text.splitlines()
        require([line for line in lines if line in marker_order] == marker_order,
                'Global save did not reach all continuation markers')
        records = {}
        for line in lines:
            phase, _, state = line.partition(' ')
            if phase in stages:
                key, _, value = state.partition('=')
                require((phase, key) not in records, 'Repeated global state observation')
                records[phase, key] = value
        require(list(records) == [(phase, key) for phase in stages for key in fields],
                'Global save state checks missing or out of order')
        return records

    labels = ('global_only', 'global_savedata') if case_id == 'GLOBALSAVE205_LOADGLOBAL' else (
        'global_savedata' if 'global_savedata' in case_id else 'global_only',)
    for i, label in enumerate(labels, 1):
        layout = read_text(f'header_{i}')
        require(('GLOBAL SAVEDATA ZZ205G' in layout) == (label == 'global_savedata'),
                'GLOBAL/SAVEDATA fixture variant differs')
        native = states(read_text(f'native_{i}'))
        require(states(read_text(f'native_repeat_{i}')) == native, 'Native global-save repeats differ')
        public = states(read_text(f'public_{i}'))
        require(public == states(read_text(f'public_stdout_{i}')), 'Public global-save channels disagree')
        require({key for key in native if native[key] != public[key]} == {('SAVED', 'R')}
                and native['SAVED', 'R'] == '703' and public['SAVED', 'R'] == '1',
                'The SAVEGLOBAL RESULT difference or other checkpoint values changed')
        if case_id == 'GLOBALSAVE205_LOADGLOBAL':
            require(native['MISSING', 'R'] == '0', 'Missing LOADGLOBAL must return zero')
            user = ('70', '[SAVEDLEFT]') if label == 'global_savedata' else ('170', '[MUTLEFT]')
            for phase in ('RESTORED', 'REPEATED'):
                require(tuple(native[phase, key] for key in ('R', 'G0', 'UG0', 'UGS0')) == ('1', '50', *user),
                        'LOADGLOBAL result and saved-variable selection differ')
                require(all(native[phase, key] == native['MUTATED', key]
                            for key in fields[9:19]), 'LOADGLOBAL overwrote unrelated variables')
    return 'SAVEGLOBAL result routing and global state checkpoints' if case_id.endswith('_RESULT') else (
        'missing and repeated LOADGLOBAL, built-in and selected SAVEDATA user globals')


def verify_noskip_timing(case_id, fixture, native, public, diagnostic):
    nested = case_id == 'NOSKIP_NESTED_REJECTION_20261115'
    line, keyword, error = (7, 'NOSKIP', 'E_UNSUPPORTED: Nested NOSKIP blocks') if nested else (
        3, 'ENDNOSKIP', 'E_SYNTAX: ENDNOSKIP without NOSKIP')
    require(fixture.splitlines()[line - 1] == keyword, 'Unexpected NOSKIP fixture stop line')
    warning = native.find(f'警告Lv2:NOSKIPCASE.ERB:{line}行目:')
    before = native.find('\nBEFORE\r\n')
    stop = native.find(f'NOSKIPCASE.ERBの{line}行目でエラー')
    require(0 <= warning < before < stop, 'Native warning, execution or stop order differs')
    require('AFTER' not in native.splitlines()
            and not {'BEFORE', 'AFTER'}.intersection(public.splitlines())
            and f'ERB/NOSKIPCASE.ERB:{line}: {error}' in diagnostic,
            'PyEmuera load rejection or continuation differs')
    if nested:
        require(before < native.find('OUTER_ENTRY|ISSKIP=0|HELPER=1') < stop
                and 'OUTER_ENTRY' not in public, 'Nested NOSKIP helper observation differs')
    return 'Native reaches the fault after BEFORE; PyEmuera stops during load'


def verify_debug_output_window(case_id, fixture, native, public, native_ordinary, public_ordinary):
    command = case_id.removeprefix('DEBUGOUTPUT218_')
    site, printed = {
        'DEBUGPRINT': ('POST_RAW={BUMP()}|', 'POST_RAW={BUMP()}|'),
        'DEBUGPRINTL': ('POST_LINE={BUMP()}', 'POST_LINE={BUMP()}\r\n'),
        'DEBUGPRINTFORM': ('POST_FORM={BUMP()}|', 'POST_FORM=2|'),
    }[command]
    require(f'{command} {site}' in fixture.splitlines() and 'DEBUGCLEAR' in fixture.splitlines(),
            'Unexpected debug output fixture or command site')
    require(all(output.count(printed) == 1 for output in (native, public)),
            'Selected debug output window differs')
    expected = ['STATE0=0', 'STATE1=0', 'STATE2=1', 'STATE3=1', 'STATE4=2', 'CASE218_DONE']
    for output in (native_ordinary, public_ordinary):
        require([line for line in output.splitlines() if line.startswith(('STATE', 'CASE218_DONE'))] == expected,
                'Debug expression evaluation counts or continuation differ')
    require('POST_RAW={BUMP()}|POST_LINE={BUMP()}\r\nPOST_FORM=2|END' in native
            and 'POST_RAW={BUMP()}|POST_LINE={BUMP()}\r\nPOST_FORM=2|END' in public,
            'Post-clear debug concatenation or newline differs')
    return 'selected literal or formula output, post-clear concatenation, and evaluation counts'


def verify_shared_route_window(case_id, fixture, native, public, native_repeat, public_repeat=None):
    outputs = [native, public, native_repeat]
    if public_repeat is not None:
        outputs.append(public_repeat)
    if case_id.startswith('SELECT270_'):
        helper_case = case_id == 'SELECT270_P1'
        if helper_case:
            require('SELECTCASE ZZ270SELECT()' in fixture
                    and 'CASE ZZ270MISSFN(), ZZ270HITFN(), ZZ270TAILFN()' in fixture,
                    'SELECTCASE string selector or helper list differs')
            prefix = ('ZZ270_S ', 'ZZ270_S_BEFORE')
            expected = ['ZZ270_S_BEFORE', 'ZZ270_S SEL=1 MISS=1 HIT=1',
                        'ZZ270_S TAIL=0 LATER=0', 'ZZ270_S ORDER=123 BODY=10']
        else:
            require(case_id == 'SELECT270_P2' and 'CASE 1 TO 3' in fixture
                    and 'CASE IS >= 4' in fixture and 'CASEELSE' in fixture,
                    'SELECTCASE range or default fixture differs')
            branches = {'LOW': 'VALUE=1 BODY=11', 'HIGH': 'VALUE=3 BODY=11',
                        'IS': 'VALUE=4 BODY=22', 'NONE': 'VALUE=0 BODY=77', 'DEFAULT': 'BODY=33'}
            prefix = tuple(f'ZZ270_{phase}' for phase in branches)
            expected = [line for phase, state in branches.items()
                        for line in (f'ZZ270_{phase}_BEFORE', f'ZZ270_{phase} {state}')]
        for output in outputs:
            lines = output.splitlines()
            require([line for line in lines if line.startswith(prefix)] == expected
                    and 'ZZ270_DONE' in lines, 'SELECTCASE scoped trace or continuation differs')
        return 'first matching string helper and skipped tail' if helper_case else 'inclusive range, threshold and default branches'
    if case_id.startswith('SELECT277_'):
        suffix = case_id.removeprefix('SELECT277_')
        phase = 'ZZ277_' + suffix
        expected = {
            'RANGE': ('S=1 LO=1 HI=1', 'REL=0 T=0 L=0', 'C1=0 C2=0 O=123', 'B=11 A=1'),
            'FALLBACK': ('S=1 LO=0 HI=0', 'REL=0 T=0 L=0', 'C1=1 C2=1 O=178', 'B=33 A=1'),
            'NODEFAULT': ('S=1 LO=0 HI=0', 'REL=0 T=0 L=0', 'C1=1 C2=1 O=178', 'B=77 A=1'),
        }[suffix]
        require('SELECTCASE ZZ277SELECT()' in fixture and f'{phase}_BEFORE' in fixture,
                'SELECTCASE fixture and phase differ')
        for output in outputs:
            lines = output.splitlines()
            trace = [line for line in lines if line == f'{phase}_BEFORE' or line.startswith(phase + ' ')]
            require(trace == [f'{phase}_BEFORE', *(f'{phase} {fields}' for fields in expected)]
                    and 'ZZ277_DONE' in lines, 'SELECTCASE scoped state or continuation differs')
        return 'selected branch, selector and CASE helper counts, order and continuation'
    if case_id.startswith('LINEBUF20261114_'):
        suffix = case_id.removeprefix('LINEBUF20261114_')
        slot, result = {'empty': (0, 1), 'button': (2, 0)}[suffix]
        prefix = f'LEBUF I={slot} '
        wanted = f'{prefix}V={result} R0=701 R1=702 S=SENT_LEBUF'
        require('LINEISEMPTY' in fixture and public_repeat is not None, 'Missing buffer fixture or second public run')
        for output in outputs:
            lines = output.splitlines()
            require([line for line in lines if line.startswith(prefix)] == [wanted]
                    and 'DONE_LEBUF' in lines, 'LINEISEMPTY scoped value or other result slots differ')
        return 'selected empty-line or button buffer result and independent slots across four runs'
    suffix = case_id.removeprefix('CP932LEN258_')
    slot, scalar, helper = {
        'RAW_YEN': (1, '¥', 0), 'RAW_SUPP': (2, '😀', 0),
        'FORM_YEN': (3, '¥', 1), 'FORM_SUPP': (4, '😀', 1),
    }[suffix]
    require(scalar in fixture and f'ZZ258_A{slot}' in fixture, 'Unicode scalar or fixture checkpoint differs')
    for channel, output in enumerate(outputs):
        lines = output.splitlines()
        result = 2 if scalar == '😀' and channel != 1 else 1
        marker = f'ZZ258_A{slot} '
        pair = [f'ZZ258_B{slot} [{scalar}]',
                f'{marker}R={result} S1=25801 S2=25802 H={helper} C={slot} T=[ZZ258_SENT]']
        trace = [line for line in lines if line.startswith((f'ZZ258_B{slot} ', marker))]
        require(trace == pair and 'ZZ258_DONE' in lines, 'CP932-length scalar, value or side effects differ')
    return 'original scalar and STRLEN result, independent sentinels and helper count'


def verify_unicode_if_catch(case_id, fixture, native, public, diagnostic):
    if case_id.startswith('UNICODE_CR_VALUE_'):
        method = 'METHOD' in case_id
        prefix = 'CR_VALUE BYTE=13 LEN=1 A=1 B=1 RESULT0=777 RESULTS0='
        require('UNICODEBYTE' in fixture and 'STRLENSU' in fixture,
                'Unicode CR fixture must observe byte and UTF-16 length')
        for text in (native, public):
            require(text.count(prefix) == 1 and 'DONE' in text.splitlines(),
                    'Unicode CR value or continuation differs')
        if method:
            require(re.search(re.escape(prefix) + r'\[\s*\]', native)
                    and prefix + '[]' in public,
                    'Unicode CR method result display differs')
            return 'CR byte 13, length one, helper counts and display continuation'
        require(all(prefix + '[SENTINEL]' in text for text in (native, public)),
                'Unicode CR expression result slots differ')
        return 'CR byte 13, length one, helper counts and independent result slots'
    if case_id == 'IF_P38B_PINNED_20261115':
        lines = fixture.splitlines()
        require(lines[2] == 'IF 1' and 'ENDIF' not in lines, 'Expected unclosed IF on line 3')
        warning = native.find('警告Lv2:P38B.ERB:3行目')
        before = native.find('\nBEFORE\r\n')
        stop = native.find('P38B.ERBの3行目でエラー')
        require(0 <= warning < before < stop and 'ERB/P38B.ERB:3: E_SYNTAX: Unclosed IF' in diagnostic
                and 'BEFORE' not in public.splitlines()
                and all('BODY' not in text.splitlines() for text in (native, public)),
                'Unclosed IF warning, execution order or stop differs')
        return 'Native reaches BEFORE after a warning; PyEmuera rejects the fixture at load'
    require('FLAG:1 = 1 / ZZ_ZERO_HELPER()' == fixture.splitlines()[15],
            'Expected division in the existing callee on line 16')
    expected = ['BEFORE_TRYCALL', 'CALLEE_ENTER', 'CALLEE_MARK=1', 'ZERO_HELPER=1']
    for text in (native, public):
        markers = [line for line in text.splitlines()
                   if line.startswith(('BEFORE_', 'CALLEE_', 'ZERO_HELPER=', 'CATCH_', 'AFTER_'))]
        require(markers == expected, 'Existing-callee runtime trace differs')
    require('CALLEE-FAULT.ERBの16行目でエラー' in native
            and 'ERB/CALLEE-FAULT.ERB:16: E_ARITH:' in diagnostic,
            'Expected both engines to stop at the reached division')
    return 'existing callee enters and faults at line 16; CATCH does not run'


def verify_chara_lookup_fault(case_id, fixture, native, public, diagnostic):
    _, _, command, form, setting, _, _ = case_id.split('_')
    sp = command == 'GETSPCHARA'
    enabled = setting == 'ON'
    before = f'CL_{command}_{form.lower()}_BEFORE'
    after = f'CL_{command}_{form.lower()}_AFTER'
    args = 'CL_ID()' if sp else 'CL_ID(),CL_FLAG()'
    target = f'FLAG:7={command}({args})' if form == 'EXPR' else f'{command} {args}'
    lines = fixture.splitlines()
    [target_line] = [i for i, line in enumerate(lines, 1) if line == target]
    [fault_line] = [i for i, line in enumerate(lines, 1) if line == 'RETURNF 1/FLAG:5']
    require(target_line == (16 if enabled else 14), 'Unexpected character lookup target line')
    base = [before]
    if enabled or not sp:
        base.append('CL_ID_ENTER')
    if not sp:
        base.append('CL_FLAG_ENTER')
    expected_native = base.copy()
    native_continues = not sp and not enabled
    if native_continues:
        expected_native = [before, 'CL_ID_ENTER', after, 'CL_DONE']
    for side, output, expected in (('Native', native, expected_native), ('PyEmuera', public, base)):
        trace = [line.split()[0] for line in output.splitlines()
                 if line.startswith((before, after, 'CL_ID_ENTER', 'CL_FLAG_ENTER', 'CL_DONE'))]
        require(trace == expected, f'{side}: character lookup helper order or continuation differs')
    stop_line = target_line if sp and not enabled else fault_line
    expected_error = 'SPキャラ関係の機能' if sp and not enabled else '0による除算'
    require(f'ERB/SEARCHBOUND01.ERB:{stop_line}: ' in diagnostic and expected_error in diagnostic,
            'PyEmuera character lookup stop or diagnostic differs')
    if native_continues:
        state = 'R=777 S=[SENTINEL] V=0' if form == 'EXPR' else 'R=0 S=[SENTINEL] V=-888'
        require(f'{after} ID=1 OPT=0 {state} N=3' in native and 'でエラーが発生しました' not in native,
                'Native GETCHARA off continuation or result routing differs')
        return 'Native skips the optional helper and continues; PyEmuera stops in the helper'
    require(f'SEARCHBOUND01.ERBの{stop_line}行目' in native and expected_error in native,
            'Native character lookup stop or diagnostic differs')
    return 'helper order and stop; post-fatal state unobserved'


def verify_persistent_roundtrip(case):
    def text(name):
        asset = case[name]
        return read_asset(ROOT, asset).decode(asset['encoding'])

    writer, reader = text('writer_fixture'), text('reader_fixture')
    require(writer.count('RESULT = 1\r\n') == 1
            and writer.replace('RESULT = 1\r\n', 'RESULT = 2\r\n') == reader,
            'Writer and reader must differ only in the stage selection')
    header = text('header').splitlines()
    require(header == ['#DIM SAVEDATA CHARADATA PM_NUM,2', '#DIMS SAVEDATA CHARADATA PM_STR,2',
                       '#DIM CHARADATA PM_UNUM,2', '#DIMS CHARADATA PM_USTR,2'],
            'Persistent and unsaved character declarations differ')
    expected = {
        'writer': ['WRITER_BEFORE', 'WRITE_COUNT=2', 'WRITE0=11,[AA],41,[UA]',
                   'WRITE1=22,[BB],42,[UB]', 'WRITER_AFTER'],
        'reader': ['READER_BEFORE_COUNT=0', 'READER_LOAD_BEFORE', 'READ_COUNT=2',
                   'READ0=11,[AA],0,[]', 'READ1=22,[BB],0,[]',
                   'READ_UNUSED=0,0,[],[]', 'READER_AFTER'],
    }
    for phase, markers in expected.items():
        for channel in ('native', 'native_repeat', 'public', 'stdout'):
            lines = text(f'{phase}_{channel}').splitlines()
            relevant = [line for line in lines
                        if line.startswith(('WRITER_', 'WRITE', 'READER_', 'READ', 'LOAD_FALLTHROUGH', 'COUNT_FAILURE'))]
            require(relevant == markers, f'{phase}/{channel}: persistence markers differ')
    require('leaves the active RNG unchanged' in text('reader_stderr'),
            'Expected reader RNG policy warning is missing')
    for name in ('native_save', 'public_save'):
        raw = read_asset(ROOT, case[name])
        require(raw.startswith(b'\x89ERA\r\n\x1a\n'), 'Expected an original Native-format binary slot')
    return 'fresh writer and reader processes, own-engine save slots, persistent fields restored and unsaved fields reset'


def verify_uncalled_noskip(case_id, case, read_text):
    fixture = read_text('fixture').splitlines()
    called = case_id == 'NOSKIPC01'
    line = 9 if called else 7
    require(case_id in ('NOSKIPU01', 'NOSKIPC01') and fixture[line - 2:line + 1] == [
        '@UNUSED_BAD', 'NOSKIP', 'PRINTL BODY'] and ('CALL UNUSED_BAD' in fixture) == called,
        'Historical NOSKIP fixture or call boundary differs')
    require(read_text('public').splitlines() == ['Now Loading...']
            and read_text('diagnostic').splitlines() == [
                f'ERB/{case_id}.ERB:{line}: E_SYNTAX: NOSKIP without ENDNOSKIP'],
            'Historical PyEmuera loading boundary differs')
    if not called:
        crop = read_asset(ROOT, case['native'])
        require(crop.startswith(b'BM') and len(crop) == 516854, 'Historical Native crop format differs')
        return 'Original Native crop available for visual reading of BEFORE; PyEmuera stops at load line 7'
    native = read_text('native').splitlines()
    require(native[3] == 'BEFORE' and native[4].startswith('NOSKIPC01.ERBの9行目')
            and native[6] == 'エラー内容：NOSKIPに対応するENDNOSKIPが見つかりません'
            and native[-1] == '↑NOSKIPC01.ERBの3行目（関数@SYSTEM_TITLE内）' and 'RETURNED' not in native,
            'Historical Native call boundary or stop differs')
    return 'Native reaches the call and stops at line 9; PyEmuera stops at load line 9'


def verify_archived_group(case_id, index_ref, codecs_ref):
    index = json.loads(read_asset(ROOT, index_ref))
    codecs = json.loads(read_asset(ROOT, codecs_ref))
    folder = Path(index_ref['file']).parent
    record = index['cases'][case_id]

    def content(reference):
        relative = reference['file']
        return read_asset(ROOT, {'file': (folder / relative).as_posix(), 'sha256': reference['sha256']})

    def decode(reference):
        relative = reference['file']
        return content(reference).decode(codecs[str((folder / relative).as_posix())])

    for reference in record['inputs']:
        decode(reference)
    native = record['outputs']['Emuera']
    public = record['outputs']['PyEmuera']
    if folder.name == 'wait-and-blank-input-originals':
        def lines(name, refs):
            return decode(next(ref for ref in refs if Path(ref['file']).name == name)).splitlines()

        crops = [content(ref) for ref in native if ref['role'] == 'historical Native output crop']
        dimensions = [(int.from_bytes(raw[16:20], 'big'), int.from_bytes(raw[20:24], 'big'))
                      for raw in crops if raw.startswith(b'\x89PNG\r\n\x1a\n')]
        if case_id == 'PRINTDATAW01':
            trace = ['TRACE_BEFORE_WAIT', 'TRACE_AFTER_WAIT']
            require(len(native) == 5 and dimensions == [(250, 20)]
                    and all(decode(ref).splitlines() == trace for ref in native
                            if ref['role'] == 'raw Native debug console output')
                    and lines('py.debug.stderr.bin', public) == trace
                    and lines('py.debug.stdout.bin', public) == ['Now Loading...', 'ONLY_CHOICE', '> '],
                    'PRINTDATAW output or wait markers differ')
            return 'Single candidate and before/after resume evidence; Native candidate crop byte-checked'
        stdout, stderr = lines('stdout.bin', public), lines('stderr.bin', public)
        if case_id == 'TWAITARGORDER01':
            require(dimensions == [(171, 83), (171, 121)]
                    and stdout == ['Now Loading...', 'BEFORE_TWAIT', 'TIME_ARG_EVALUATED',
                                   'FLAG_ARG_EVALUATED', 'AFTER_TWAIT']
                    and lines('inputs.txt', record['inputs']) == ['41'] and not stderr,
                    'TWAIT crop dimensions, input or CLI trace differ')
            return 'TWAIT argument order and resumed CLI trace; both Native crops byte-checked'
        if case_id == 'PRINTVDC15':
            trace = ['Now Loading...', 'BEFORE_EMPTY_PRINTVD', 'AFTER_EMPTY_PRINTVD',
                     'BEFORE_FAULT_PRINTVD', 'FIRST_TERM_SIDE_EFFECT']
            require(not crops and len(native) == 2 and stdout == trace
                    and all(decode(ref).splitlines()[:5] == trace
                            and 'PRINTVDC15.ERB' in decode(ref).splitlines()[5]
                            and '0\u306b\u3088\u308b\u9664\u7b97' in decode(ref) for ref in native)
                    and stderr[0].startswith('ERB/PRINTVDC15.ERB:7: E_ARITH:'),
                    'PRINTVD output, side effect or division stop differs')
            return 'Empty output, later side effect and divide-by-zero stop'
        require(case_id in {'INPUTBLANKLITERAL26', 'INPUTBLANKDYNAMIC26'} and not crops,
                'Unknown archived input case')
        count = int(case_id == 'INPUTBLANKDYNAMIC26')
        trace = ['Now Loading...', f'BEFORE_{case_id}']
        if count:
            trace.append('DEFAULT_HELPER A=1 R=777 RS=[KEEP]')
        tail = [f'AFTER_{case_id} R=7 RS=[KEEP] OUT=[HOLD] A={count} C=71', f'DONE_{case_id}']
        expected = trace + ['7'] + tail
        log = next(ref for ref in public if ref['role'] == 'saved PyEmuera output log')
        require(len(native) == 1 and decode(native[0]).splitlines() == expected
                and stdout[:len(expected)] == trace + ['> 7'] + tail
                and decode(log).splitlines()[:len(expected)] == expected,
                'Blank input echo, default, helper count or sentinels differ')
        return 'Blank input default and sentinels; Native and CLI echo formats recorded separately'
    if index['schema'] == 'survey-archived-console-host/1':
        observation = record['observed']
        if case_id == 'CLICONSOLE228_PRECONDITION':
            require(not native and len(public) == 1, 'Console precondition must be one-sided')
            cells = decode(public[0])
            begin = cells.index('BEGIN_CASE228')
            query = cells.index('BEFORE_CLIENTWIDTH', begin)
            error = cells.index('ERB/CASE228.ERB:5: E_PLATFORM: ', query)
            require('visible classic Windows console' in cells[error:]
                    and 'BEFORE_CLIENTHEIGHT' not in cells and 'DONE_CASE228' not in cells
                    and observation['native_not_run'] and not observation['height_reached'],
                    'Console host precondition observation differs')
            return 'PyEmuera stopped at the visible-console precondition; no Native run'
        modes = {
            'HOST247_default_host_show4': ('243', (0, 0)),
            'HOST247_explicit_conhost': ('247D', (640, 450)),
        }
        marker, public_size = modes[case_id]
        require(len(native) == 2 and len(public) == 1, 'Unexpected console-host run count')

        def dimensions(ref, expected):
            lines = decode(ref).splitlines()
            required = [f'BEGIN{marker}', f'WIDTH{marker} V={expected[0]}',
                        f'HEIGHT{marker} V={expected[1]}', f'DONE{marker}']
            return [line for line in lines if line.startswith(('BEGIN', 'WIDTH', 'HEIGHT', 'DONE'))] == required

        require(all(dimensions(ref, (760, 461)) for ref in native)
                and dimensions(public[0], public_size)
                and observation['public_size'] == list(public_size)
                and observation['raw_numeric_parity_assessed'] is False,
                'Per-host dimension or completion marker differs')
        launch_path = ROOT / 'evidence/console-host-observations-originals/host247-original-launches.json'
        launch = json.loads(launch_path.read_bytes())
        recovered = launch['cases'][case_id]
        host = recovered['public_host']
        expected_count = 35 if marker == '243' else 22
        owns_native_geometry = marker == '247D'
        require(recovered['inputs'] == record['inputs'] and recovered['outputs'] == record['outputs']
                and recovered['historical_verdict'] == record['historical_verdict'] == 'unverified',
                'Archived console-host launch points to different inputs, logs or verdict')
        require(recovered['native_sizes'] == observation['native_size_samples']
                and recovered['native_owned_component_geometry_observed'] == owns_native_geometry
                and recovered['native_owned_component_sizes'] == (recovered['native_sizes'] if owns_native_geometry else []),
                'Archived Native component geometry differs')
        require(host['launcher'] == ('explicit_conhost' if owns_native_geometry else 'default_host')
                and host['startup_show'] == 4
                and host['engine_sha256'] == '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
                and host['source_worker_receipt'] in launch['source_members']
                and recovered['public_shared_console_samples'] == expected_count
                and host['size_samples'] == [list(public_size)] * expected_count
                and recovered['public_size'] == list(public_size)
                and recovered['public_exit'] == observation['public_exit'] == 0,
                'Archived console samples disagree with the public getter output')
        return 'Original getter values and host-specific geometry cross-checked; no cross-host equality claim'
    if index['schema'] == 'survey-archived-fontclient-expressions/1':
        kind = case_id.removeprefix('FONTCLIENT223_')
        require(kind in {'client-expression', 'height-expression'}
                and len(native) == len(public) == 2, 'Unexpected dimension expression case')
        native_lines = [decode(ref).splitlines() for ref in native]
        first_query = 'width' if kind == 'client-expression' else 'height'
        dimension_values = [{'height=461', 'height_repeat=461'},
                            {'width=760', 'width_repeat=760'}]
        expected_values = set.union(*dimension_values[:2 if first_query == 'width' else 1])
        require(native_lines[0] == native_lines[1]
                and native_lines[0][1:] == record['native_query_markers']
                and set(line for line in native_lines[0] if line.startswith(('height', 'width')))
                == expected_values
                and native_lines[0].count('R=223001,223002') == len(expected_values)
                and native_lines[0].count('S=keep223,other223') == len(expected_values)
                and native_lines[0][-1] == 'DONE_' + kind,
                'Native query values or preserved slots differ')
        stdout, stderr = (decode(ref).splitlines() for ref in public)
        require(stdout == ['Now Loading...', 'BEGIN_' + kind, 'BEFORE_' + first_query]
                and stderr[0].startswith('ERB/SEARCHBOUND01.ERB:9: E_PLATFORM: ')
                and record['public_numeric_parity_established'] is False,
                'Public console-host stop or scope differs')
        return 'Native dimensions and result slots read back; PyEmuera E_PLATFORM at first query'
    if index['schema'] == 'refcommand210-original-historical/1':
        fixture, = [decode(ref).splitlines() for ref in record['inputs']
                    if ref['file'].endswith('/SEARCHBOUND01.ERB')]
        command = fixture[13].strip()
        argument_kind = command.split()[0]
        require(argument_kind in {'REF', 'REFBYNAME'} and len(native) == 2 and len(public) == 3,
                'Unexpected reference-command case shape')
        native_logs = [decode(ref).splitlines() for ref in native]
        public_outputs = {Path(ref['file']).name: decode(ref).splitlines() for ref in public}
        markers = record['observations']['actual_markers']['native-01']
        marker_prefixes = (case_id.replace('REFCOMMAND210_', 'CASE210_'), 'BEFORE|')
        for lines in (*native_logs, public_outputs['emuera.log'], public_outputs['verified.stdout.bin']):
            require([line for line in lines if line.startswith(marker_prefixes)] == markers
                    and not any(line.startswith(('AFTER|', 'DONE', 'WRITE|')) for line in lines),
                    'Initial state or unreached command boundary differs')
        require(native_logs[0] == native_logs[1] and command in native_logs[0]
                and any('SEARCHBOUND01.ERBの14行目' in line
                        for line in native_logs[0])
                and any(line.startswith('ERB/SEARCHBOUND01.ERB:14: E_ARGUMENT: ' + argument_kind)
                        for line in public_outputs['verified.stderr.bin']),
                'Reference-command diagnostics or stop position differ')
        return 'Initial state and line-14 argument rejection; rebind body was not observed'
    if index['schema'] == 'survey-archived-printvw-followup/1':
        inputs = {Path(ref['file']).name: decode(ref).splitlines()
                  for ref in record['followup_inputs']}
        require(inputs['PRINTVW02.ERB'] == ['@SYSTEM_TITLE', 'A = 17',
                                           'PRINTFORML BEFORE_PRINTVW', 'PRINTVW A',
                                           'PRINTFORML AFTER_PRINTVW', 'QUIT']
                and bool(inputs['emuera.config']), 'PRINTVW follow-up input differs')
        followup = record['followup_outputs']
        crops = followup['Emuera']
        require([Path(ref['file']).name for ref in crops] == ['before-first.png', 'after-enter.png']
                and all(content(ref).startswith(b'\x89PNG\r\n\x1a\n')
                        and content(ref)[16:24] == bytes.fromhex('000001040000004f') for ref in crops),
                'PRINTVW before and after image identity differs')
        stdout, stderr = (decode(ref).splitlines() for ref in followup['PyEmuera'])
        require(stdout == ['Now Loading...', 'BEFORE_PRINTVW', '17', '> AFTER_PRINTVW']
                and not stderr, 'PRINTVW empty Enter CLI observations differ')
        return 'Empty-Enter continuation markers on PyEmuera; Native before/after crops byte-checked'
    if index['schema'] == 'survey-archived-legacy-visual/1':
        crops = record['native_display_dimensions']
        require(crops and set(crops) == {ref['file'] for ref in native
                                        if ref['role'] == 'historical Native output crop'},
                'Historical display crop missing')
        for ref in native:
            if ref['file'] not in crops:
                decode(ref)
                continue
            raw = content(ref)
            if raw.startswith(b'\x89PNG\r\n\x1a\n'):
                dimensions = [int.from_bytes(raw[i:i + 4], 'big') for i in (16, 20)]
            else:
                require(raw.startswith(b'BM'), 'Unsupported historical crop format')
                dimensions = [abs(int.from_bytes(raw[i:i + 4], 'little', signed=True)) for i in (18, 22)]
            require(dimensions == crops[ref['file']], 'Historical crop dimensions differ')
        marker_map = record['selected_cli_markers']
        require(marker_map and set(marker_map) == {ref['file'] for ref in public
                                                   if ref['role'] == 'historical_cli_output'},
                'Historical CLI comparison channel missing')
        for ref in public:
            lines = iter(decode(ref).splitlines())
            for marker in marker_map.get(ref['file'], ()):
                require(any(marker in line for line in lines), 'Selected CLI marker missing or out of order')
        comparison = record.get('saved_log_comparison')
        if comparison:
            refs = {ref['file']: ref for ref in native + public}
            pylog = decode(refs[comparison['public']])
            line = comparison['removed_native_line']
            require(line == '@DEBUG\r\n', 'Unrecognized Native automation echo')
            for path in comparison['native']:
                nlog = decode(refs[path])
                require(nlog.count(line) == 1 and nlog.replace(line, '', 1) == pylog,
                        'Native and PyEmuera log differ after removing the one automation echo')
        return 'Original Native display crops and ordered CLI observations; visual scope'

    if index['schema'] == 'survey-archived-flow-crops/1':
        require(len(native) == len(public) == 1, 'Historical crop or CLI output missing')
        image = content(native[0])
        dimensions = [int.from_bytes(image[i:i + 4], 'big') for i in (16, 20)]
        require(image.startswith(b'\x89PNG\r\n\x1a\n') and dimensions == record['pixel_dimensions'],
                'Historical Native crop signature or size differs')
        require(decode(public[0]).splitlines() == record['observed_native_lines'],
                'CLI output differs from the manually read Native crop')
        return 'Frozen Native crop integrity and CLI comparison against its visual readback'

    for reference in native + public:
        decode(reference)

    if index['schema'] == 'survey-archived-historical-partial/1':
        require(record['historical_verdict'] == 'unverified', 'Original unverified verdict differs')
        if case_id.startswith('CASE289_SUPP_'):
            require(not public and len(native) == 3, 'Native-only post-fatal scope differs')
            log = decode(next(ref for ref in native if ref['role'] == 'native_saved_log'))
            after = decode(next(ref for ref in native if ref['file'].endswith('/after-console-text.txt')))
            statement = record['fault_statement']
            line = record['fault_line']
            require(f'REVIEW.ERBの{line}行目' in log and statement in log,
                    'Original fault statement or source position differs')
            region = after.split('関数呼び出しスタック：', 1)[1]
            values = [text for text in region.splitlines() if text]
            present = dict(zip(values[::2], values[1::2], strict=True))
            require(all(present.get(key) == value for key, value in record['observed_post_values'].items()),
                    'Captured post-fatal whitelist values differ')
            return 'Native-only post-fatal whitelist observations'
        if case_id.startswith('UIQUERY239_'):
            require(not public and len(native) == 2 and content(native[0]) == content(native[1])
                    and decode(native[0]).splitlines() == record['expected_native_lines'],
                    'Bounded no-input checkpoint differs')
            return 'Original bounded Native no-input checkpoint, with continuation unobserved'
        require(case_id == 'CONVERT_EXPLORATORY_ROUTING_LITERAL_FAILURE_20261116'
                and len(native) == 2 and content(native[0]) == content(native[1]),
                'Partial CONVERT run identity differs')
        logs = {ref['role']: decode(ref) for ref in public}
        expected = []
        for i, digits in enumerate(('1010', '10', 'a')):
            expected.extend([
                f'CV{i}_EXPR OUT=[{digits}] R=777 RS=[KEEP] A=2 B=ORDER C=71',
                f'CV{i}_METHOD OUT=[HOLD] R=777 RS=[{digits}] A=2 B=ORDER C=71',
            ])
        for text, order in ((decode(native[0]), 21), (logs['historical_cli_output'], 12)):
            require([line for line in text.splitlines() if re.match(r'^CV[0-2]_(EXPR|METHOD) ', line)] ==
                    [line.replace('ORDER', str(order)) for line in expected] and 'DONE' not in text,
                    'Partial CONVERT return, helper order, sentinel or stop boundary differs')
        require('MAIN.ERBの71行目' in decode(native[0]) and 'ERB/MAIN.ERB:71: E_SYNTAX:' in
                logs['historical_cli_diagnostic'], 'MinValue literal stop was not observed as recorded')
        return 'Six partial CONVERT observations with divergent helper order and a later literal stop'

    if index['schema'] == 'survey-archived-debug-default/1':
        require(len(native) == 1, 'Historical Native disabled-mode run missing')
        channels = {ref['role']: ref for ref in public}
        cli_saved = channels['historical_cli_saved_log']
        require(content(native[0]) == content(cli_saved), 'Ordinary history bytes differ')
        state = record['selected_state_vector']
        require(state == [0] * 5, 'Disabled-mode shared state differs')
        expected = ['Now Loading...', *(f'STATE{i}=0' for i in range(5)), 'CASE218_DONE']
        require(decode(cli_saved).splitlines() == expected, 'Ordinary history markers differ')
        stdout = decode(channels['historical_cli_output'])
        stderr = decode(channels['historical_cli_diagnostic'])
        require([line for line in stdout.splitlines() if not line.startswith('※')] == expected
                and stderr.splitlines() == [
                    '[PyEmuera warning] OUTPUTLOG writes the bounded text history under .pyemuera/logs; review it before sharing.',
                ], 'Default public run contains unexpected debug output')
        return 'Ordinary disabled-mode history and public channels, with Native debug buffer unobserved'

    if index['schema'] == 'survey-archived-role-and-key/1':
        if case_id == 'SELECTROLE284_CURRENT_PUBLIC':
            refs = {ref['file']: ref for ref in native + public}
            expected = {
                'F284_ORIGINAL_NESTED': ['TRACE_BEFORE_SELECT', 'TRACE_OUTER_CASE2',
                                         'TRACE_INNER_CASE3', 'TRACE_AFTER_INNER', 'TRACE_AFTER_SELECT'],
                'F284_ORIGINAL_FALLBACK': ['ELSE=20', 'NOMATCH=7'],
            }
            for unit in record['units']:
                matched = refs[unit['public_comparison']]
                for original in unit['native']:
                    require(content(refs[original]) == content(matched), 'Selected Native and public channels differ')
                require(all(line in decode(matched).splitlines() for line in expected.pop(unit['unit'])),
                        'Expected SELECTCASE role markers missing')
            require(not expected, 'SELECTCASE fixture group omitted')
            return 'Nested and CASEELSE role comparisons against retained historical Native channels'
        require(len(native) == 2 and content(native[0]) == content(native[1]), 'Native repetitions differ')
        if case_id == 'CONFIGQUERY_PUBLIC_NORMAL_GATE_20261116':
            original = decode(native[0]).splitlines()
            require(all(line in original for line in record['selected_native_markers']),
                    'Selected Native config role markers differ')
            observed = next(decode(ref) for ref in public if ref['role'] == 'historical_cli_output')
            selected = [line for line in observed.splitlines()
                        if line and line != 'Now Loading...' and not line.startswith('※')]
            require(selected == record['selected_public_markers'], 'Fresh public config role observations differ')
            return 'Four selected config roles checked across the recorded distinct fixtures'
        require(case_id.startswith('KEY_RUNTIME10_WARM_') and not record['triggered_first_observed'],
                'Unknown warm key scope')
        for ref in native + public:
            text = decode(ref)
            summary = record['runs'][ref['file']]
            rows = re.findall(r'^HELD_BLOCK I=(\d+) AP=(\d+) AQ=(\d+) V0=(\d+) V1=(\d+) V2=(\d+) V3=(\d+) H=(\d+)',
                              text, re.M)
            held, release = summary['held'], summary['release']
            require(release == 2 and len(rows) == held + release and 'HELD_DUMP_COMPLETE' in text,
                    'Warm key run did not contain the recorded hold and release blocks')
            for number, row in enumerate(rows):
                active = int(number < held)
                require(tuple(map(int, row)) == (number, 1, 1, active, 0, active, 0, 12 + number * 4),
                        'Warm key value, order or helper count differs')
            r0, r1 = summary['result_sentinels']
            require(f'R0={r0} R1={r1} INPUT=[A]' in text, 'Warm key sentinels or actual input differs')
        return 'Warm held/released values and observed zero triggered samples, with run-specific counts'

    if index['schema'] == 'survey-archived-bounded-expressions/1':
        stdout = [ref for ref in public if ref['role'] == 'historical_cli_output']
        stderr = [ref for ref in public if ref['role'] == 'historical_cli_diagnostic']
        if case_id.startswith('SWAP_'):
            expected = {
                'type-mismatch': (['Now Loading...', 'BEFORE A=11|S=["22"]'], 'E_TYPE', 'SWAP命令:引数の型が異なります'),
                'invalid-second-index': (['Now Loading...', 'BEFORE D0=11|D1=22',
                                          'FIRST_INDEX_EVALUATED', 'SECOND_INDEX_EVALUATED'],
                                         'E_INDEX', '配列変数Dの第１引数(1000000)は配列の範囲外です'),
            }
            for group, (lines, code, diagnostic) in expected.items():
                inputs = [decode(ref) for ref in native if f'/{group}/' in ref['file']]
                outputs = [decode(ref) for ref in stdout if f'/{group}/' in ref['file']]
                errors = [decode(ref) for ref in stderr if f'/{group}/' in ref['file']]
                require(len(inputs) == len(outputs) == len(errors) == 1, 'SWAP channel or condition missing')
                original, output, error = inputs[0], outputs[0], errors[0]
                require(original.splitlines()[:len(lines)] == lines
                        and [line for line in output.splitlines() if line] == lines
                        and diagnostic in original and 'SEARCHBOUND01.ERBの5行目' in original
                        and f'ERB/SEARCHBOUND01.ERB:5: {code}:' in error and 'AFTER' not in original,
                        'SWAP stop position or evaluation sequence differs')
            return 'Separate type and second-index faults with observed pre-stop evaluation order'
        require(len(native) == 2 and content(native[0]) == content(native[1]) and len(stdout) == 1,
                'Selected repeated comparison channels missing')
        original = decode(native[0])
        observed = decode(stdout[0])
        if case_id.startswith('ASSIGN_STRING_'):
            original = re.sub(r'(C=701 A=0 )\r?\n(B=0)', r'\1\2', original)
            expected = ['Now Loading...',
                        'REVIEW CELLS BEFORE V0=[SEED0] V1=[KEEP1] D0=6 D1=99 S=[ab] OTHERSTR=[ab] C=701 A=0 B=0',
                        'REVIEW BEFORE plain-str-control', 'REVIEW AFTER C=701 A=0 B=0 D0=6 D1=99 S=[ab]',
                        'REVIEW CELLS AFTER V0=[ab] V1=[KEEP1] D0=6 D1=99 S=[ab] OTHERSTR=[ab] C=701 A=0 B=0',
                        'REVIEW DONE plain-str-control']
        elif case_id == 'SLICE_JAPANESE_BOUNDARIES_20261116':
            expected = original.splitlines()
            require(len([line for line in expected if re.match(r'^J\d+ OUT=', line)]) == 28
                    and all(f'J{i} OUT=' in original for i in range(28))
                    and expected[-1] == 'DONE_JAPANESE_BOUNDARIES', 'Japanese slice condition count differs')
        else:
            require(case_id == 'UNICODE_UNIT_REGEX_OBSERVER_20261116', 'Unknown expression case')
            expected = ['Now Loading...', r'PATTERN=[\u0041] HIGH=[\uD83D] LOW=[\uDE00]', 'CTRL_A=1', 'CTRL_B=0']
            for operator in ('SUBSTRING', 'SUBSTRINGU'):
                expected.extend([f'{operator}_1 LEN=1 HIGH=1 LOW=0 REPLACEMENT=0',
                                 f'{operator}_2 LEN=1 HIGH=0 LOW=1 REPLACEMENT=0'])
            expected.append('DONE_UNICODE_OBSERVER')
        require(original.splitlines() == [line for line in observed.splitlines()
                                          if not line.startswith('※')] == expected,
                'Selected original values, state or continuation differs')
        return 'Original expression values and continuation in the registered finite scope'

    if index['schema'] == 'survey-archived-typed-routes/1':
        require(len(native) == 2 and content(native[0]) == content(native[1]), 'Native repeats differ')

        def selected_lines(ref):
            return [line for line in decode(ref).splitlines() if line and not line.startswith('※')]

        logs = {ref['role']: ref for ref in public}
        nlines = selected_lines(native[0])
        plines = selected_lines(logs['historical_cli_saved_log'])
        if case_id.startswith('FUNCTION276_'):
            case = case_id.removeprefix('FUNCTION276_')
            values = {'F276_02': 'C=2 R0=701', 'F276_04': 'C=907 R0=2'}[case]
            expected = [f'{case} BEFORE', 'F276 HELPER A=1',
                        f'{case} AFTER A=1 {values} R1=702 RS0=[RS276] RS1=[NEIGHBOR276]', f'{case} DONE']
            for log in (nlines, plines):
                pos = log.index(expected[0])
                require(log[pos:pos + len(expected)] == expected and log[-1] == 'F276 ALL_DONE',
                        'Selected STRLENSU result, one helper invocation or sentinel differs')
            return 'Isolated selected STRLENSU condition within a shared run'
        if case_id == 'LEVEL_FRESH_NORMAL_CURRENT_20261115':
            expected = ['Now Loading...']
            values = {'GETPALAMLV': (0, 1, 2, 2), 'GETEXPLV': (0, 3, 3, 3)}
            for function, results in values.items():
                for argument, result in zip((0, 100, 500, 1000), results, strict=True):
                    marker = f'LN_{function}_{argument}'
                    expected.extend([marker + '_BEFORE', f'{marker} V={result} C=2 O=12 R=777 S=[SENTINEL]'])
            require(nlines == plines == expected + ['LN_DONE']
                    and content(native[0]) == content(logs['historical_cli_saved_log']),
                    'Level result, helper order, sentinel or saved bytes differ')
            return 'Eight level lookups with sentinels and left-to-right helper order'
        variable, value = {
            'DIM_FIRST_INVALID_20261116': ('OOB_N2', '77'),
            'DIMS_FIRST_INVALID_20261116': ('OOB_S2', '[Z]'),
        }[case_id]
        expected = ['Now Loading...', f'BEFORE_{case_id}', f'LAST_VALID_{case_id}={value}',
                    f'BEFORE_FIRST_INVALID_{case_id}']
        message = f'配列型変数{variable}の第２引数(2)は配列の範囲外です'
        source = decode(record['inputs'][0]).splitlines()
        require(nlines[:4] == selected_lines(logs['historical_cli_output']) == expected
                and nlines[4].startswith('MAIN.ERBの14行目') and nlines[5] == source[13]
                and message in nlines[6] and f'ERB/MAIN.ERB:14: E_INDEX: {message}' in
                decode(logs['historical_cli_diagnostic']), 'Declaration boundary or stop position differs')
        return 'Last valid element and first invalid index at the matching source line'

    if case_id.startswith('SG_GLOBAL_') or case_id == 'SORTCHARA_KEY_FOLLOWUP_20261116_KEY2D':
        logs = [ref for ref in native if ref['role'] == 'native_saved_log']
        saved = [ref for ref in public if ref['role'] == 'pyemuera_saved_log']
        require(len(logs) == 2 and len(saved) == 1 and content(logs[0]) == content(logs[1]),
                'Recorded Native repeats or PyEmuera saved log missing')
        markers = ['Now Loading...', *record['comparison_detail']['selected_markers']]
        for ref in logs + saved:
            require([line for line in decode(ref).splitlines() if not line.startswith('※')] == markers,
                    'Saved marker sequence differs')
        if case_id in ('SG_GLOBAL_SAVEDATA_20261115', 'SG_GLOBAL_UNSAVED_20261115'):
            native_save = [ref for ref in native if ref['role'] == 'native_saved_global_artifact']
            py_save = [ref for ref in public if ref['role'] == 'pyemuera_saved_global_json']
            require(len(native_save) == 2 and content(native_save[0]) == content(native_save[1])
                    and len(py_save) == 1, 'Native and PyEmuera save artifacts missing')
            original = decode(native_save[0]).splitlines()
            saved_vars = json.loads(decode(py_save[0]))['variables']
            require('__EMUERA_1808_STRAT__' in original, 'Native global text layout differs')
            if case_id == 'SG_GLOBAL_SAVEDATA_20261115':
                require(['ZZ_GTEXT', '', 'HELLO'] == original[original.index('ZZ_GTEXT'):][:3]
                        and ['ZZ_GNUM', '0', '31'] == original[original.index('ZZ_GNUM'):][:3]
                        and saved_vars['ZZ_GNUM']['values'] == [[[1], 31]]
                        and saved_vars['ZZ_GTEXT']['values'] == [[[1], 'HELLO']],
                        'Saved GLOBAL values differ')
            else:
                require(all(name not in original and name not in saved_vars for name in ('ZZ_GTEXT', 'ZZ_GNUM')),
                        'Unsaved variables leaked into the global save')
        return 'Saved markers, evaluation order and applicable global persistence check'

    if index['schema'] == 'survey-archived-debug-flow/1':
        require(len(native) == record.get('native_run_count', 2) and len(public) == 1,
                'Archived flow run count differs')
        for engine, references in record['outputs'].items():
            for reference in references:
                lines = [line for line in decode(reference).splitlines() if not line.startswith('※')]
                require(lines == record['expected_lines'][engine],
                        f'{case_id}/{engine} saved control-flow or expression trace differs')
        return 'Original Native repetitions and PyEmuera trace checked per observation channel'

    if index['schema'] == 'survey-archived-column-local/1':
        require(len(native) == 2 and content(native[0]) == content(native[1]), 'Native repetitions differ')
        observed = decode(native[0])
        if case_id.startswith('COLUMN_'):
            require(len(public) == 1, 'Column output missing')
            native_lines = observed.splitlines()
            public_lines = [line for line in decode(public[0]).splitlines() if line and not line.startswith('※')]
            require(native_lines == public_lines and native_lines[-1] == 'COLUMN_DONE',
                    'Column alignment, state or continuation differs')
            command = case_id.split('_')[1]
            if command == 'PRINTC':
                short, equal = ' ' * 22 + 'ABC', 'ABCDEFGHIJKLMNOPQRSTUVWXY'
            else:
                require(command == 'PRINTLC', 'Unexpected column command')
                short, equal = 'ABC' + ' ' * 23, 'ABCDEFGHIJKLMNOPQRSTUVWXY '
            for label, displayed in (('EMPTY', ''), ('SHORT', short), ('EQUAL', equal)):
                anchor = f'{command}_{label}'
                begin = native_lines.index(anchor + '_BEGIN')
                require(native_lines[begin + 1:begin + 3] == [
                    displayed + f'|{anchor}_END', f'{anchor}_STATE R=777 S=[SENTINEL]',
                ], 'Column text or sentinel differs')
            return 'Width-25 serialized alignment for empty, short and equal-width inputs'
        require(case_id.startswith(('LOCAL2_LOCALSIZE_', 'LOCAL2_LOCALSSIZE_')) and len(public) == 2,
                'Unknown local-size condition or missing observation')
        decl = case_id.split('_')[1]
        variable, value = ('LOCAL', '42') if decl == 'LOCALSIZE' else ('LOCALS', '[LOCAL2_OK]')
        fixture = decode(record['inputs'][0]).splitlines()
        require(f'#{decl} 2' in fixture and fixture[19].startswith(variable + ':2 ' if variable == 'LOCALS'
                                                                   else variable + ':2='),
                'Local size or failing fixture line differs')
        cause = f'配列変数{variable}の第１引数(2)は配列の範囲外です'
        expected = [
            'Now Loading...', f'BEFORE_{case_id}', 'OBSERVER_GATE=3', f'TARGET_{case_id}',
            f'LAST_VALID {decl} INDEX=1 VALUE={value} R0=701 R1=702 RS=[LOCAL2_KEEP] A=0',
            f'BEFORE_INVALID_{case_id}',
        ]
        public_logs = {ref['role']: decode(ref) for ref in public}
        lines = [line for line in observed.splitlines() if not line.startswith('※')]
        cli = [line for line in public_logs['historical_cli_output'].splitlines() if not line.startswith('※')]
        require(lines[:len(expected)] == cli == expected
                and lines[len(expected)].startswith('MAIN.ERBの20行目')
                and cause in observed and f'ERB/MAIN.ERB:20: E_INDEX: {cause}' in public_logs['historical_cli_diagnostic'],
                'Local index, pre-stop state, or diagnostic differs')
        return 'Last valid local index, sentinels and first invalid index stop'

    if index['schema'] == 'survey-archived-set-print/1':
        expected = record['selected_lines']
        position = record['division_error_line']
        fixture_name = record['fixture_name']
        for reference in native + public:
            text = decode(reference)
            if reference['role'] == 'historical_cli_diagnostic':
                require(f'{fixture_name}:{position}: E_ARITH: 0による除算が行なわれました' in text,
                        'PRINT arithmetic diagnostic differs')
                continue
            lines = [line for line in text.splitlines() if line and not line.startswith('※')]
            if expected[0] != 'Now Loading...':
                require(lines.pop(0) == 'Now Loading...', 'Missing startup marker')
            if position is not None and reference in native:
                require(lines[len(expected)].startswith(f'{fixture_name}の{position}行目')
                        and '0による除算が行なわれました' in text,
                        'Native PRINT arithmetic diagnostic differs')
                lines = lines[:len(expected)]
            require(lines == expected and 'UNREACHABLE' not in text,
                    'PRINT/SET selected output, state or continuation differs')
        return 'Four recorded runs preserve selected output, spacing, state or error stop'

    if index['schema'] == 'survey-archived-textio-normal-gate/1':
        observation = record['observation']
        for reference in native + public:
            if reference['role'].endswith('_saved_text_bytes'):
                require(content(reference) == bytes.fromhex(observation['saved_bytes_hex']),
                        'Normal gate saved text bytes differ')
        logs = [decode(ref) for ref in native if ref['role'] == 'native_saved_log']
        require(len(logs) == 2 and logs[0] == logs[1], 'Native normal gate repeats differ')
        logs += [decode(ref) for ref in public if ref['role'] == 'historical_cli_output']
        require(len(logs) == 3, 'Normal gate output channel missing')
        for log in logs:
            # The Native render wraps these recorded ORDER suffixes; retain raw bytes.
            normalized = re.sub(r'( ORDER=)(1)\r?\n(234)(?=\r?\n)', r'\g<1>1234', log)
            normalized = re.sub(r'( ORDER=)(12)\r?\n(3)(?=\r?\n)', r'\g<1>123', normalized)
            lines = normalized.splitlines()
            for row in observation['conditions']:
                before, after = lines.index(row['before']), lines.index(row['after'])
                require(before < after < lines.index(row['completion']),
                        'Text IO marker, routing, evaluation order or continuation differs')
        return 'Shared gate checks two flags, two invocation forms, routing and saved UTF-8 bytes'

    logs = {
        ref['file'].split('/')[2]: ref
        for ref in native + public if ref['role'].endswith('saved_log')
    }
    checked = set()
    for group, modes in record['fixture_groups'].items():
        labels = [mode.replace('/', '--') for mode in modes]
        files = [logs[label] for label in labels]
        checked.update(labels)
        raw = [content(ref) for ref in files]
        if case_id == 'SPLITCOMMAND191':
            decoded = [decode(ref) for ref in files]
            def rows(value):
                joined = ''.join(value.splitlines())
                return re.split(r'(?=C191_\d\d\|)', joined)[1:]

            result = rows(decoded[0])
            require(raw[0] == raw[1] and len(result) == 18
                    and all(row.startswith(f'C191_{i:02}|') for i, row in enumerate(result))
                    and all(rows(log) == result for log in decoded),
                    'SPLIT Native repeats or line-boundary-normalized observations differ')
        else:
            require(all(value == raw[0] for value in raw), f'{case_id}/{group} saved logs differ')
            text = decode(files[0])
            if case_id == 'ARRAYSORTCOMMAND182':
                lines = text.splitlines()
                rows = [line for line in lines if line.startswith(('NUM_', 'STR_'))]
                require(len(rows) == 16 and 'ARRAYSORT182_DONE' in lines,
                        'ARRAYSORT row count or completion differs')
            elif case_id == 'UPCHECK_TARGETS_SKIP_20261114':
                marker = {
                    'main': 'UPCHECK_FOLLOWUP_DONE',
                    'short_name_list_normal': 'UPCHECK_NAMEBOUNDARY_AFTER',
                    'short_name_list_skipdisp': 'UPCHECK_NAMEBOUNDARY_AFTER',
                    'three_array_minimum_normal': 'UPCHECK_BOUNDARY_AFTER',
                    'three_array_minimum_skipdisp': 'UPCHECK_BOUNDARY_AFTER',
                }[group]
                require(marker in text, f'UPCHECK completion or boundary marker missing for {group}')
            else:
                require(case_id == 'SORTCHARA195' and 'CASE ' in text and 'A I=' in text,
                        'SORTCHARA observation markers missing')
    require(checked == logs.keys(), 'The archive comparison omitted a saved run')
    return f'{len(checked)} accepted saved array-operation logs grouped by exact fixture'


def verify_operator_observer_recovery(case_id, index_ref, codecs_ref, original_ref=None):
    index = json.loads(read_asset(ROOT, index_ref))
    codecs = json.loads(read_asset(ROOT, codecs_ref))
    case = index['cases'][case_id]
    prefix = index_ref['file'].rsplit('/', 1)[0] + '/'

    def read(ref):
        path = ref['path'] if 'path' in ref else prefix + ref['file']
        return read_asset(ROOT, {'file': path, 'sha256': ref['sha256']})

    def lines(ref):
        path = ref['path'] if 'path' in ref else prefix + ref['file']
        return read(ref).decode(codecs[path]).splitlines()

    if original_ref is not None:
        origin = json.loads(read_asset(ROOT, original_ref))
        related, = [entry for entry in origin['cases'].values() if entry['case_id'] == case_id]
        require(related['followup_verdict'] == case['historical_verdict'],
                'Observer follow-up verdict reference differs')
        for route, run in index['runs'].items():
            mappings = origin['inputs_by_run'][route]
            require(set(mappings) == set(run['inputs']), 'Batch input set differs')
            for name, ref in run['inputs'].items():
                pair = mappings[name]
                original = read_asset(ROOT, {'file': pair['original_path'],
                                             'sha256': pair['original_sha256']})
                require(pair['followup_path'] == prefix + ref['file']
                        and pair['followup_sha256'] == ref['sha256']
                        and original.replace(b'STRLENU', b'STRLENSU') == read(ref),
                        'Observer batch fixture change differs')
            start = case['first_line_1_based'][route] - 1
            length = case['line_count'][route]
            window = lines(run['output'])[start:start + length]
            require(len(window) == length
                    and [line for line in window if line.startswith('C262 ')] == case['selected_lines'][route]
                    and [line for line in window if line.startswith('EVENT ')] == case['helper_order'][route],
                    'Batch outcome or helper order differs')
        return 'Corrected batch observer input, selected lines and helper order'

    require(set(case['original_inputs']) == set(case['inputs']), 'Retry input set differs')
    for name, ref in case['original_inputs'].items():
        require(read(ref).replace(b'STRLENU', b'STRLENSU') == read(case['inputs'][name]),
                'Retry observer fixture change differs')
    comparison = case['comparison']
    for route, run in case['runs'].items():
        native = route.startswith('native-')
        side = 'native' if native else 'public'
        stdout = lines(run['outputs']['emuera.log' if native else 'verified.stdout.bin'])
        errors = stdout if native else lines(run['outputs']['verified.stderr.bin'])
        markers = [line for line in stdout if line.startswith(('REVIEW ', 'EVENT '))]
        require(markers == comparison[side + '_markers'] and run['status'] == comparison[side + '_status'],
                'Retry observation or status differs')
        fault = comparison[side + '_first_fault_line']
        if fault is None:
            require(any(line.startswith('REVIEW DONE ') for line in markers), 'Retry completion missing')
        elif native:
            require(any(f'REVIEW.ERBの{fault}行目' in line for line in errors),
                    'Native retry fault location differs')
        else:
            code = comparison['public_error_code']
            require(any(line.startswith(f'ERB/REVIEW.ERB:{fault}: {code}:') for line in errors),
                    'PyEmuera retry fault location or diagnostic differs')
    return 'Corrected isolated observer input, markers and completion or first fault'


def verify_direct_case(case_id, case):
    kind = case['kind']
    if kind == 'OPERATOR_OBSERVER_RECOVERY':
        return verify_operator_observer_recovery(case_id, case['index'], case['codecs'], case.get('original'))
    if kind == 'SWAPCHARA_BATCH':
        return check_swapchara_batch(case)
    if kind == 'PERSIST_ROUNDTRIP':
        return verify_persistent_roundtrip(case)
    if kind == 'ARCHIVED_GROUP':
        return verify_archived_group(case_id, case['index'], case['codecs'])

    def read_text(name):
        asset = case[name]
        return read_asset(ROOT, asset).decode(asset['encoding'])

    if kind == 'GLOBAL_SAVE_CHECKPOINTS':
        return verify_global_save_observation(case_id, case, read_text)
    if kind == 'ACTIVE_KEY_NATIVE_ORIGINAL':
        return verify_active_key_native(case_id, read_text('native'))
    if kind == 'RAND_LIVE_ORIGINAL':
        return verify_rand_live_original(case_id, read_text)
    if kind == 'NOSKIP_UNCALLED_ORIGINAL':
        return verify_uncalled_noskip(case_id, case, read_text)
    if kind == 'IRCCASE02_VISUAL_ORIGINAL':
        crop = read_asset(ROOT, case['native'])
        require(crop.startswith(b'BM') and len(crop) == 355734,
                'IRCCASE02 historical Native crop format differs')
        lines = read_text('fixture').splitlines()
        require(case_id == 'IRCCASE02' and lines[1:7] == ['ADDVOIDCHARA'] * 3 + [
                    'CFLAG:0:0=5', 'CFLAG:1:0=2', 'CFLAG:2:0=8']
                and lines[9:12] == ['PRINTFORML EXPLICIT={INRANGECARRAY(CFLAG:0,5,8,0,3)}',
                                    'PRINTFORML DEFAULT={INRANGECARRAY(CFLAG:0,5,8)}', 'PRINTL DONE'],
                'IRCCASE02 historical fixture differs')
        require(read_text('public').splitlines() == ['Now Loading...', 'CHARANUM=3', 'VALUES=5,2,8',
                                                    'EXPLICIT=2', 'DEFAULT=2', 'DONE']
                and not read_text('diagnostic'), 'IRCCASE02 historical PyEmuera result differs')
        return 'Native crop retained for visual review (EXPLICIT=1, DEFAULT=1); verified PyEmuera transcript returns 2 for both'
    if kind == 'E143E_ORIGINAL_CROP':
        crop = read_asset(ROOT, case['native'])
        require(crop.startswith(b'BM') and crop[18:26] == bytes.fromhex('d800000079000000'),
                'E143E Native output-area crop size differs')
        source = read_text('fixture').splitlines()
        require(case_id == 'E143E' and source[14:18] == [
                    'EXPLV:2=30', 'EXPLV:3=20', 'PALAMLV:2=30', 'PALAMLV:3=20']
                and source[20] == 'PRINTFORML NONMONO={GETEXPLV(25,5)},{GETPALAMLV(25,5)}'
                and read_text('public').splitlines() == [
                    'Now Loading...', 'MONO=2,2', 'TABLE=0,10,30,20,40,50',
                    'PTABLE=0,10,30,20,40,50', 'NONMONO=3,3', 'DONE'],
                'E143E fixture or PyEmuera transcript differs')
        return 'Native crop for visual review shows NONMONO=1,1; archived PyEmuera stdout shows 3,3'
    native, public = read_text('native'), read_text('public')
    fixture = read_text('fixture') if 'fixture' in case else None
    if kind == 'ONEINPUT_FOLLOWUP_ORIGINAL':
        receipt = json.loads(read_text('invocation'))
        read_asset(ROOT, case['config'])
        tape = read_text('tape')
        require(case_id == receipt['case_id'] == 'ONEINPUT_FOLLOWUP_NEXT_INPUT_20261114'
                and receipt['fixture_sha256'] == case['fixture']['sha256']
                and receipt['native_config_sha256'] == case['config']['sha256']
                and receipt['repeats_per_engine'] == 2 and receipt['pyemuera_exit_code'] == 0,
                'ONEINPUT invocation receipt does not identify the recorded fixture and configuration')
        require(receipt['native_executable_sha256'] == '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
                and receipt['pyemuera_pyz_sha256'] == '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
                and tape == '57\n8\n' and receipt['pyemuera_stdin_hex'] == tape.encode('ascii').hex()
                and receipt['native_input_texts'] == tape.splitlines(),
                'ONEINPUT recorded engines or input sequence differs')
        require(fixture.splitlines()[1:8] == [
                    'ONEINPUT', 'PRINTFORM ONE_RESULT={RESULT}', 'PRINTL',
                    'INPUT', 'PRINTFORM NEXT_RESULT={RESULT}', 'PRINTL FOLLOWUP_DONE=1', 'OUTPUTLOG']
                and receipt['both_engines_saved_log_sha256'] == case['native']['sha256'] == case['public']['sha256']
                and native == public and native.splitlines() == [
                    'Now Loading...', '5', 'ONE_RESULT=5', '8', 'NEXT_RESULT=8FOLLOWUP_DONE=1'],
                'ONEINPUT saved log or fixture no longer matches the expected two-step observation')
        return 'Both saved logs agree: ONEINPUT takes the first digit of 57 and the next INPUT receives 8'
    if kind == 'SEARCH_BOUNDARY_ORIGINAL':
        expected_native = ['Now Loading...', 'U0=0', 'U2=2', 'U3=-1', 'UN3=-1', 'UE=-1', 'F3=-1', 'DONE']
        expected_public = ['Now Loading...', 'U0=0', 'U2=2', 'U3=3', 'UN3=-1', 'UE=0', 'F3=3', 'DONE']
        require(case_id == 'SEARCHBOUND01' and fixture.splitlines()[1:7] == [
                    'PRINTFORML U0={STRFINDU("abc","",0)}', 'PRINTFORML U2={STRFINDU("abc","",2)}',
                    'PRINTFORML U3={STRFINDU("abc","",3)}', 'PRINTFORML UN3={STRFINDU("abc","a",3)}',
                    'PRINTFORML UE={STRFINDU("","",0)}', 'PRINTFORML F3={STRFIND("abc","",3)}']
                and native.splitlines() == expected_native and public.splitlines() == expected_public
                and read_text('stdout').splitlines()[:8] == expected_public
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'SEARCHBOUND01 stored input or observations differ')
        return 'Native and PyEmuera 3.0.0 differ for U3, UE and F3 in the six search-boundary probes'
    if kind == 'EXPRESSION_BOUNDARY_ORIGINAL':
        src = fixture.splitlines()
        nlines = native.splitlines()
        plines = public.splitlines()
        if case_id == 'STRFINDU_EMPTY_END01':
            require(src[1:5] == ['PRINTFORML RESULT={STRFINDU("abc","",3)}',
                                'PRINTL DONE', 'OUTPUTLOG', 'INPUT']
                    and nlines == ['Now Loading...', 'RESULT=-1', 'DONE']
                    and plines == ['Now Loading...', 'RESULT=3', 'DONE'],
                    'STRFINDU saved-output boundary observation differs')
            return 'Native returns -1 and PyEmuera 3.0.0 returns 3 for the empty needle at the end'
        diagnostic = read_text('diagnostic')
        if case_id == 'COLORORDER02':
            require(src[2] == 'A=COLOR_FROMRGB(1,256,ZZ_VALUE())'
                    and src[3] == 'PRINTL AFTER'
                    and nlines[:2] == ['Now Loading...', 'BEFORE']
                    and 'の3行目' in nlines[2] and src[2] == nlines[3]
                    and nlines[4].startswith('エラー内容：第２引数')
                    and '0から255の範囲外です' in nlines[4]
                    and 'VALUE_EVAL' not in nlines and 'AFTER' not in nlines
                    and plines == ['Now Loading...', 'BEFORE', 'VALUE_EVAL']
                    and diagnostic.splitlines()[0] == 'ERB/MAIN.ERB:3: E_ARGUMENT: RGB component outside 0..255',
                    'COLOR_FROMRGB second-component stop or side-effect marker differs')
            return 'Native stops on component 2 before the third-argument side effect; PyEmuera 3.0.0 emits VALUE_EVAL'
        if case_id == 'GETSPCHARAEMPTY01':
            replay = read_text('replay_diagnostic')
            error_prefix = 'ERB/MAIN.ERB:2: E_ARGUMENT: '
            require(src[1] == 'PRINTFORML RESULT={GETSPCHARA(0)}'
                    and src[2] == 'PRINTL AFTER_GETSPCHARA_EMPTY'
                    and 'の2行目' in nlines[1] and src[1] == nlines[2]
                    and nlines[3].startswith('エラー内容：SP')
                    and 'をONにしてください)' in nlines[3]
                    and 'AFTER_GETSPCHARA_EMPTY' not in nlines and plines == ['Now Loading...']
                    and replay.splitlines()[0].startswith(error_prefix)
                    and replay.splitlines()[0].removeprefix(error_prefix) == nlines[3].split('：', 1)[1]
                    and '�' in diagnostic and replay.encode('cp932').decode('utf-8', errors='replace') == diagnostic,
                    'GETSPCHARA diagnostic does not reproduce both Native text and archived capture')
            return 'Both engines stop on line 2 and report the same reason; archived corruption is reproduced by misdecoding CP932'
        raise ValueError(f'Unknown historical expression boundary case: {case_id}')
    if kind == 'TRY_FLOW_ORIGINAL':
        src = fixture.splitlines()
        plines = public.splitlines()
        diagnostic = read_text('diagnostic')
        if case_id in ('TRYCGOTOFORM01', 'TRYCGOTOFORM02'):
            observed = json.loads(native)
            form = observed['native']
            required_target = 'MISSING{1}' if case_id == 'TRYCGOTOFORM01' else 'MISSING'
            require(src[5] == f'TRYCGOTOFORM {required_target}'
                    and observed['case_id'] == case_id and observed['fixture_sha256'] == case['fixture']['sha256']
                    and form['ordered_visible_markers'] == ['BEFORE_TRYCGOTOFORM', 'AFTER_TRYCGOTOFORM']
                    and form['catch_body_visible'] is False and form['isolated_desktop'] and not form['input_sent']
                    and plines == ['Now Loading...', 'BEFORE_TRYCGOTOFORM', 'CATCH_BODY', 'AFTER_ENDCATCH']
                    and not diagnostic, 'Historical TRYCGOTOFORM screen transcription or public branch differs')
            return 'Historical Native screen transcription reaches AFTER_TRYCGOTOFORM; public log enters CATCH_BODY'
        if case_id == 'TRYCGOTO01':
            require(src[6] == 'TRYCGOTO MISSING_TARGET'
                    and native.splitlines() == ['TRACE_BEFORE_TRYCGOTO', 'TRACE_AFTER_TRYCGOTO', 'TRACE_AFTER_ENDCATCH']
                    and plines == ['Now Loading...', 'BEFORE_TRYCGOTO', 'CATCH_BODY', 'AFTER_ENDCATCH']
                    and diagnostic.splitlines() == ['TRACE_BEFORE_TRYCGOTO', 'TRACE_CATCH_BODY', 'TRACE_AFTER_ENDCATCH'],
                    'Historical TRYCGOTO debug trace or public branch differs')
            return 'Native debug trace skips CATCH; public trace enters CATCH and both reach ENDCATCH'
        require(case_id == 'TRYCALLLIST01' and src[6:9] == ['TRYCALLLIST', 'FUNC GOOD', 'ENDFUNC']
                and src[12:16] == ['@GOOD', 'DEBUGPRINTFORML TRACE_GOOD_ENTRY',
                                   'PRINTFORML GOOD_BODY', 'DEBUGPRINTFORML TRACE_AFTER_GOOD_PRINT']
                and native.splitlines() == ['TRACE_BEFORE_TRYCALLLIST', 'TRACE_GOOD_ENTRY',
                                            'TRACE_AFTER_GOOD_PRINT', 'TRACE_AFTER_TRYCALLLIST']
                and plines == ['Now Loading...', 'BEFORE']
                and diagnostic.startswith('ERB/TRYCALLLISTDBG01.ERB:14: E_UNCALLED:'),
                'Historical TRYCALLLIST body, continuation or public stop differs')
        return 'Native calls GOOD and returns from the list; public stops at GOOD before printing the body'
    if kind == 'CHARQUERY_CORRUPT_METHOD_ORIGINAL':
        mode = case_id.rsplit('_', 1)[-1]
        command, result, message = {
            'CHK': ('CHKCHARADATA', 4, '読み取るべき数値がありません'),
            'FIND': ('FIND_CHARADATA', 1, 'ccq_corrupt_20261116'),
        }[mode]
        target = f'{command} ZZCQNAME()'
        require(fixture.splitlines()[16] == target and read_asset(ROOT, case['save']) == b'',
                'Historical character-save query statement or zero-byte input differs')
        nlines = native.splitlines()
        common = ' S1=[SENTINEL1] S2=[SENTINEL2] S3=[SENTINEL3] A0=761116 FLAG9=861116 MONEY=951116'
        before = f'BEFORE {mode} R0=777 R1=778 R2=779 S0=[SENTINEL0]{common} COUNT=0 ORDER=0'
        after = f'STATE {mode} R0={result} R1=778 R2=779 S0=[{message}]{common} COUNT=1 ORDER=1'
        require(len(nlines) == 10 and nlines[:2] == ['Now Loading...', f'BEGIN {mode}']
                and ''.join(nlines[2:4]) == before
                and nlines[5:7] == [f'HELPER {mode} COUNT=1 ORDER=1', f'AFTER {mode}']
                and ''.join(nlines[7:9]) == after and nlines[-1] == f'DONE {mode}',
                'Historical character-save query continuation, helper count or state differs')
        fatal = 'ERBコードに解釈不可能な行があるためEmueraを終了します'
        require(public.splitlines() == ['Now Loading...', '警告Lv2:MAIN.ERB:17行目:解釈できない行です',
                                        target, fatal]
                and read_text('diagnostic').splitlines() == [f'ERB/MAIN.ERB:17: E_LOAD: {fatal}'],
                'Historical PyEmuera character-save query load rejection differs')
        return 'Native queries the zero-byte save and continues with one helper call; PyEmuera 3.0.0 stops at load line 17'
    if kind == 'SAVEVAR_PREP_ORIGINAL':
        src = fixture.splitlines()
        if case_id == 'SAVEVAR_PREP_PRIVATE_LOCAL_20261116':
            line = 9
            command = 'SAVEVAR "remaining-private", "caption", ZZSV_PRIVATE'
            marker = 'SAVEVAR_PRIVATE_BEFORE|V=11'
            diagnostic = 'プライベート変数ZZSV_PRIVATEはセーブできません'
            require(src[1] == '#DIM ZZSV_PRIVATE, 2' and 'ZZSV_PRIVATE:0 = 11' in src,
                    'Historical private local declaration differs')
        else:
            line = 7
            command = 'SAVEVAR "remaining-const", "caption", ZZSV_CONST'
            marker = 'SAVEVAR_CONST_BEFORE|C=7'
            diagnostic = '第3引数に変数以外を指定することはできません'
            require(case_id == 'SAVEVAR_PREP_CONST_HEADER_20261116'
                    and read_text('header').splitlines() == ['#DIM CONST ZZSV_CONST, 1 = 7'],
                    'Historical constant header differs')
        marker += '|R0=761116|R1=861116|RS=[STRING_METHOD_UNUSED]'
        nlines, plines = native.splitlines(), public.splitlines()
        require(src[line-1] == command and nlines[:2] == plines[:2] == ['Now Loading...', marker]
                and nlines[3].startswith(f'SEARCHBOUND01.ERBの{line}行目')
                and nlines[4:6] == [command, f'エラー内容：SAVEVAR命令:{diagnostic}']
                and f'ERB/SEARCHBOUND01.ERB:{line}: E_SOURCE_UNIMPLEMENTED: SAVEVAR' in read_text('diagnostic')
                and all('AFTER_UNEXPECTED' not in output for output in (native, public)),
                'Historical SAVEVAR preparation values, stop boundary or diagnosis differs')
        return 'Both reach the SAVEVAR line with preserved sentinels; Native gives a more specific diagnostic'
    if kind == 'METHODSTYLE_ORIGINAL':
        function, value = {'METHODSTYLE_TOHALF': ('TOHALF', 'Az ｶﾞｶﾞ'),
                           'METHODSTYLE_TOFULL': ('TOFULL', 'Ａｚ　ガガ')}[case_id]
        src = fixture.splitlines()
        require([line for line in src if line.startswith(function + ' ')] == [
                    f'{function} ZZ_MIX()', f'{function} ZZ_EMPTY()']
                and src[-8:] == ['@ZZ_MIX', '#FUNCTIONS', 'A += 1', 'RETURNF "Ａｚ ｶﾞガ"',
                                 '@ZZ_EMPTY', '#FUNCTIONS', 'A += 1', 'RETURNF ""'],
                'Historical width conversion method fixture differs')
        lines = native.splitlines()
        expected = [f'{function}MIX COUNT=1 RESULT=[{value}]', f'{function}EMPTY COUNT=1 RESULT=[]']
        require(native == public and [line for line in lines if line.startswith(function)] == expected
                and lines[0] == 'Now Loading...' and lines[-1] == 'DONE'
                and read_text('stdout').splitlines()[:len(lines)] == lines
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'Width conversion values, evaluation count or continuation differs')
        return 'Mixed and empty arguments are each evaluated once; converted RESULTS and DONE agree'
    if kind == 'OUTPUTLOG_ORIGINAL_COLLISION':
        followup = case['supplemental_replay']
        require(followup['kind'] == 'OUTPUTLOG_REPLAY', 'Missing supplemental OUTPUTLOG replay')
        verify_direct_case(case_id, followup)
        source = json.loads(read_text('receipt'))
        nroute, proute = source['routes']
        observation = json.loads(native)
        require(case_id == 'OUTPUTLOG_COLLISION_20261114'
                and source['fixture_sha256'] == case['fixture']['sha256'] == nroute['fixture_sha256']
                and fixture.splitlines() == ['@SYSTEM_TITLE', 'PRINTL OUTPUTLOG_COLLISION_BEGIN', 'OUTPUTLOG',
                    'PRINTL OUTPUTLOG_COLLISION_AFTER', 'OUTPUTLOG', 'PRINTL OUTPUTLOG_COLLISION_END', 'QUIT'],
                'Historical OUTPUTLOG collision fixture differs')
        require(observation['source_receipt_sha256'] == case['receipt']['sha256']
                and nroute['route'] == 'native-collision' and observation['dialog_count'] == nroute['dialog_count'] == 2
                and observation['all_observed_dialogs_closed'] and nroute['all_observed_dialogs_closed']
                and nroute['second_separate_failure_dialog_observed']
                and not (nroute['process_exited_before_cleanup'] or observation['process_exited_before_cleanup']),
                'Historical OUTPUTLOG modal sequence, continuation or natural-exit scope differs')
        dialogs = observation['dialogs']
        assert len(dialogs) == len(nroute['dialogs']) == 2
        for index, modal in enumerate(nroute['dialogs'], 1):
            require(dialogs[index-1] == dict(ordinal=index, title=modal['title'],
                        text=next(child['text'] for child in modal['children'] if child['class'] == 'Static'),
                        closed_after_targeted_idok=True)
                    and modal['closed_after_targeted_idok'] and modal['title'] == 'ログ出力失敗'
                    and dialogs[index-1]['text'] == 'ログの出力に失敗しました',
                    'Historical Native OUTPUTLOG dialog text or close differs')
        sentinel = sha256(read_asset(ROOT, case['sentinel'])).hexdigest()
        require(sentinel == nroute['sentinel_sha256_after'] == proute['sentinel_sha256_after']
                == observation['preserved_sentinel_sha256'] and proute['returncode'] == 0
                and proute['stdout_sha256'] == case['public']['sha256']
                and proute['stderr_sha256'] == case['diagnostic']['sha256']
                and public.splitlines() == ['Now Loading...', 'OUTPUTLOG_COLLISION_BEGIN',
                                            'OUTPUTLOG_COLLISION_AFTER', 'OUTPUTLOG_COLLISION_END']
                and read_text('diagnostic').splitlines() == ['[PyEmuera warning] ログの出力に失敗しました'],
                'Historical OUTPUTLOG sentinel or public output differs')
        return 'Two distinct Native modals and public stderr warning; continuation past the first fault; sentinel preserved'
    if kind == 'ONEINPUTS_BOUNDARY_ORIGINAL':
        tape = {'ONEINPUTS_NEXT_INPUT01': 'A\n8\n', 'ONEINPUTS_MULTI_CHAR01': 'ABC\n8\n',
                'ONEINPUTS_DEFAULT_EMPTY01': '\n\n8\n'}[case_id]
        src = fixture.splitlines()
        require(read_text('tape') == tape and src.count('ONEINPUTS') == src.count('INPUTS') == 1
                and src.index('ONEINPUTS') < src.index('INPUTS'), 'Historical ONEINPUTS fixture or tape differs')
        if case_id == 'ONEINPUTS_DEFAULT_EMPTY01':
            require('ONEINPUTS %DEFAULTS:0%' in src and 'DEFAULTS:0 \'= "XYZ"' in src,
                    'Historical ONEINPUTS default expression differs')
            markers = ['READY_FOR_DEFAULT', 'DEFAULT=[X]', 'READY_FOR_EMPTY', 'EMPTY=[]',
                       'READY_FOR_INPUTS', 'INPUTS=[8]', 'ONEINPUTS_SEQUENCE_DONE']
        else:
            finish = 'FOLLOWUP_DONE=1' if case_id == 'ONEINPUTS_NEXT_INPUT01' else 'ONEINPUTS_MULTI_DONE'
            markers = ['FIRST=[A]', 'READY_FOR_INPUTS', 'SECOND=[8]', finish]
        nlines = native.splitlines()
        stdout = read_text('stdout').splitlines()
        if case_id == 'ONEINPUTS_DEFAULT_EMPTY01' and '> EMPTY=[]' in stdout:
            stdout[stdout.index('> EMPTY=[]')] = 'EMPTY=[]'
        require(public == native and nlines[0] == 'Now Loading...' and nlines[-1] == markers[-1]
                and [line for line in nlines if line in markers] == markers
                and [line for line in stdout if line in markers] == markers
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'Historical ONEINPUTS output, follow-up input or continuation markers differ')
        return 'Both engines agree on the recorded ONEINPUTS values and the following INPUTS response'
    if kind == 'SUBSTRING_BOUNDS_ORIGINAL':
        function = {'SUBBOUND_SUBSTRING': 'SUBSTRING', 'SUBBOUND_SUBSTRINGU': 'SUBSTRINGU'}[case_id]
        args = [('AあBC', 0, 2), ('AあBC', 1, 1), ('AあBC', 2, 2), ('abc', -1, 2),
                ('abc', 1, -1), ('abc', 1, 0), ('abc', 3, 1), ('', 0, 1)]
        src = fixture.splitlines()
        expected_fixture = [f'PRINTFORML {function}{i}=[%{function}("{arg}",{start},{count})%]'
                            for i, (arg, start, count) in enumerate(args)]
        require([line for line in src if line.startswith('PRINTFORML ' + function)
                 and line[len('PRINTFORML ' + function)].isdigit()] == expected_fixture
                and src[-3:] == ['PRINTL DONE', 'OUTPUTLOG', 'QUIT'], 'Historical substring fixture differs')
        nlines = native.splitlines()
        expected = [f'{function}{i}=[{value}]' for i, value in enumerate(('Aあ', 'あ', 'BC', 'ab', 'bc', '', '', ''))]
        require(native == public and nlines[0] == 'Now Loading...' and nlines[-1] == 'DONE'
                and len(nlines) == 18 and [line for line in nlines if line.startswith(function)
                 and line[len(function)].isdigit()] == expected
                and read_text('stdout').splitlines()[:len(nlines)] == nlines
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'Historical substring values or batch boundaries differ')
        return 'Eight literal-argument substring conditions and the DONE marker agree'
    if kind == 'INPUT_BOUNDARY_ORIGINAL':
        first = {'INPUT_EMPTY_THEN_VALID_20261114': '', 'INPUT_INVALID_THEN_VALID_20261114': 'ABC'}[case_id]
        src = fixture.splitlines()
        require(src[:7] == ['@SYSTEM_TITLE', 'INPUT', 'PRINTFORML INPUT_RESULT={RESULT}',
                            'OUTPUTLOG', 'PRINTL INPUT_DONE=1', 'OUTPUTLOG', 'QUIT']
                and read_text('tape') == f'{first}\n42\n', 'INPUT fixture or tape differs')
        suffix = ['42', 'INPUT_RESULT=42', '※※※ログファイルをemuera.logに出力しました※※※', 'INPUT_DONE=1']
        require(native.splitlines() == ['Now Loading...', *suffix]
                and public.splitlines() == ['Now Loading...', '整数を入力してください。', *suffix],
                'INPUT acceptance, persistence or completion markers differ')
        stdout = read_text('stdout').splitlines()
        require(stdout == ['Now Loading...', '> 整数を入力してください。', '> 42', *suffix[1:], suffix[2]]
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'INPUT public retry output or saved log notice differs')
        return 'Both engines accept 42 after the first attempt and reach INPUT_DONE=1; prompt rendering differs'
    if kind == 'DECLARATION_CONTROL_ORIGINAL':
        src = fixture.splitlines()
        if case_id.startswith('DECL_DYNAMIC_DIM_DIMS_20261114_R2_'):
            require(src.count('CALL TESTDYNAMIC') == 2 and src[8:10] == [
                    '#DIM DYNAMIC DNUM', '#DIMS DYNAMIC DSTR'] and 'DSTR = "X"' in src,
                    'Dynamic declaration fixture differs')
            expected = ['ENTRY DNUM=0 DSTRLEN=0', 'EXIT DNUM=1 DSTR=["X"] N=3'] * 2
            observation = 'Both calls reset numeric/string values; both engines preserve literal quotes (N=3).'
        else:
            require(case_id.startswith('DECL_UNINITIALIZED_2D_3D_COLON_INDEX_20261114_')
                    and src[8:10] == ['#DIM N2,2,2', '#DIMS S2,2,2']
                    and src[18:20] == ['#DIM N3,2,2,2', '#DIMS S3,2,2,2'],
                    'Ranked declaration fixture differs')
            expected = ['2D_ZERO N=0/0 S=[]/[]', '2D_SET N=11/22 S=[A]/[Z]',
                        '3D_ZERO N=0/0 S=[]/[]', '3D_SET N=33/44 S=[B]/[Y]']
            observation = 'Both engines agree on unset and assigned 2D/3D numeric and string array values.'
        transcript = ['Now Loading...', 'BEFORE', *expected, 'DONE']
        require(native == public and native.splitlines() == transcript
                and read_text('stdout').splitlines()[:len(transcript)] == transcript
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'Historical declaration value or log boundary differs')
        return observation
    if kind == 'CONTINUE_DISPATCH_ORIGINAL':
        src = fixture.splitlines()
        require(case_id == 'CONTINUE_FOR_WHILE_DISPATCH_20261115' and src.count('CONTINUE') == 2
                and src[9] == 'FOR FLAG:0, 0, 4' and src[17] == 'WHILE ZZCWCOND()'
                and src[-4:] == ['#FUNCTION', 'FLAG:6 += 1', 'FLAG:7 = FLAG:7 * 10 + FLAG:5',
                                 'RETURNF FLAG:5 < 3'], 'CONTINUE dispatch fixture differs')
        expected = [
            'Now Loading...', 'CD_BEFORE', 'CF_ENTRY I=0', 'CF_TAIL I=0 H=1', 'CF_ENTRY I=1',
            'CF_ENTRY I=2', 'CF_TAIL I=2 H=2', 'CF_ENTRY I=3', 'CF_TAIL I=3 H=3',
            'CF_AFTER I=4 H=3 R=777 S=["SENTINEL"]', 'CW_ENTRY I=1 C=1 T=0',
            'CW_TAIL I=1 C=1 T=0', 'CW_ENTRY I=2 C=2 T=1', 'CW_ENTRY I=3 C=3 T=12',
            'CW_TAIL I=3 C=3 T=12', 'CW_AFTER I=3 C=4 T=123 R=777 S=["SENTINEL"]', 'CD_DONE',
        ]
        require(native == public and native.splitlines() == expected
                and read_text('stdout').splitlines()[:len(expected)] == expected
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'CONTINUE dispatch counters, skipped tails or sentinels differ')
        return 'FOR/WHILE entries, skipped tails, condition evaluation and unchanged return sentinels agree'
    if kind == 'MATH_HELPER_FULL_BATCH_ORIGINAL':
        values = {'LIMIT': 4, 'INRANGE': 0, 'MIN': -7, 'MAX': 9}
        _, _, number, function = case_id.split('_')
        tag = 'ZZBATCH_' + case_id
        source = fixture.splitlines()
        args = ','.join(f'ZZMH03C{number}A{i}()' for i in range(1, 4))
        require(f'ZZAV0={function}({args})' in source and f'PRINTL {tag}_BEGIN' in source
                and f'PRINTL {tag}_END' in source, 'Math helper invocation or marker differs')
        expected = dict(value=values[function], result0=701, result1=702, results='AUTO_SENT',
                        helper_count=3, helper_order=123)
        expected_segment = [f'{tag}_BEGIN', *[f'{tag}_OBS_{k}=[{v}]' for k, v in expected.items()],
                            f'{tag}_END']
        nlines = native.splitlines()
        start = nlines.index(f'{tag}_BEGIN')
        require(nlines.count(f'{tag}_BEGIN') == nlines.count(f'{tag}_END') == 1
                and nlines[start:start+len(expected_segment)] == expected_segment
                and nlines[-1] == 'ZZBATCH_DONE' and public == native
                and read_text('stdout').splitlines()[:len(nlines)] == nlines
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'Math helper value, sentinels, evaluation count/order or carry-through differs')
        return 'Both Native logs and public replay agree on value, sentinels and helper evaluation 3 / 123'
    if kind == 'CONTINUE_FINITE_ORIGINAL':
        src, nlines, plines = fixture.splitlines(), native.splitlines(), public.splitlines()
        if case_id == 'CONTINUE_CONDITION_ERROR_20261115':
            require(src[1:6] == ['PRINTL CONTINUE_ERROR_BEFORE', 'DO', 'CONTINUE',
                                 'LOOP 1 / 0', 'PRINTL CONTINUE_ERROR_AFTER']
                    and nlines[:4] == plines == ['Now Loading...',
                        '警告Lv2:SEARCHBOUND01.ERB:5行目:0による除算が行なわれました',
                        'LOOP 1 / 0', 'CONTINUE_ERROR_BEFORE']
                    and nlines[4].startswith('SEARCHBOUND01.ERBの5行目') and nlines[5] == 'LOOP 1 / 0'
                    and nlines[6] == 'エラー内容：0による除算が行なわれました'
                    and 'CONTINUE_ERROR_AFTER' not in native
                    and read_text('diagnostic').splitlines() == [
                        'ERB/SEARCHBOUND01.ERB:5: E_ARITH: 0による除算が行なわれました',
                        '  at @SYSTEM_TITLE ERB/SEARCHBOUND01.ERB:5'],
                    'Historical CONTINUE condition fault or stopping boundary differs')
            return 'Both stop at the LOOP condition on line 5 after BEFORE and before AFTER'
        if case_id == 'CONTINUE_CONDITION_EFFECT_20261115':
            require(src[3:7] == ['DO', 'FLAG:0 += 1', 'CONTINUE', 'LOOP ZZ_CONT_TEST()']
                    and src[-4:] == ['@ZZ_CONT_TEST()', '#FUNCTION', 'FLAG:1 += 1', 'RETURNF FLAG:1 < 2'],
                    'CONTINUE side-effect probe differs')
            values = ['CONTINUE_BODY=2', 'CONTINUE_COND=2', 'CONTINUE_AFTER']
        else:
            require(case_id == 'CONTINUE_INITIALLY_FALSE_20261115'
                    and src[2:5] == ['DO', 'FLAG:0 += 1', 'LOOP 0'], 'DO false-condition probe differs')
            values = ['CONTINUE_FALSE_BODY=1', 'CONTINUE_FALSE_AFTER']
        expected = ['Now Loading...', *values]
        require(nlines == expected == plines[:len(expected)] and read_text('engine_log') == native,
                'CONTINUE loop counters or continuation differ')
        return 'Native and PyEmuera agree on counters and the following sentinel'
    if kind == 'ARRAY_AGGREGATE_CONTROL_ORIGINAL':
        lines = fixture.splitlines()
        require(native == public and native.splitlines() == [
            'Now Loading...', 'BEGIN', 'SUMA=10', 'MAXA=8', 'MINA=2', 'SUMC=10', 'MAXC=8', 'MINC=2'],
            'Historical array control transcript differs')
        expected = [('SUMARRAY', 'LOCAL', 'SUMA'), ('MAXARRAY', 'LOCAL', 'MAXA'),
                    ('MINARRAY', 'LOCAL', 'MINA'), ('SUMCARRAY', 'CFLAG:0', 'SUMC'),
                    ('MAXCARRAY', 'CFLAG:0', 'MAXC'), ('MINCARRAY', 'CFLAG:0', 'MINC')]
        calls = []
        for name, variable, marker in expected:
            args = f'{variable},1,3'
            if case_id == 'ARRAYCOMMANDNORMAL01':
                calls.extend([f'{name} {args}', f'PRINTFORML {marker}={{RESULT}}'])
            else:
                calls.append(f'PRINTFORML {marker}={{{name}({args})}}')
        start = lines.index('PRINTL BEGIN') + 1
        require(case_id in ('ARRAYRANGENORMAL01', 'ARRAYCOMMANDNORMAL01')
                and lines[start:] == calls + ['OUTPUTLOG', 'PRINTL DONE', 'INPUT', 'QUIT'],
                'Historical array control invocation form or cutoff differs')
        return 'Native and PyEmuera saved engine logs agree on all six aggregate values before INPUT'
    if kind == 'INRANGEARRAY_INVOCATION_ORIGINAL':
        nlines, plines = native.splitlines(), public.splitlines()
        require(len(nlines) == len(plines) == 18 and nlines[0] == plines[0] == 'Now Loading...'
                and nlines[-1] == plines[-1] == 'DONE'
                and read_text('stdout').splitlines()[:18] == plines
                and 'OUTPUTLOG writes the bounded text history' in read_text('diagnostic'),
                'INRANGEARRAY batch boundaries or transport differ')
        is_command = case_id == 'ARRAYRANGEINVOKE_INRANGEARRAYCMD'
        calls = [line for line in fixture.splitlines() if line.startswith(('RESULT=INRANGEARRAY(', 'INRANGEARRAY '))]
        require(len(calls) == 16, 'INRANGEARRAY invocation count differs')
        for row in range(int(is_command), 16, 2):
            args = ','.join(f'ZZH{row}X{index}()' for index in range(1, 6))
            args = 'D:' + args
            invocation = f'INRANGEARRAY {args}' if is_command else f'RESULT=INRANGEARRAY({args})'
            native_value = (3, 6, 0, 0, 2, 3, 0, 0)[row // 2]
            public_value = (6, 6, 3, 0, 2, 3, 0, 0)[row // 2]
            require(calls[row] == invocation and nlines[row+1] == (
                        f'ARRAY{row} INT={native_value} STR=[SENTINEL] COUNT=5 ORDER=23451 DATA=7,0,7,2,7,0')
                    and plines[row+1] == (
                        f'ARRAY{row} INT={public_value} STR=[SENTINEL] COUNT=5 ORDER=12345 DATA=7,0,7,2,7,0'),
                    f'INRANGEARRAY observed value, helper count or order differs at ARRAY{row}')
        return 'Eight invocation rows: six matching counts, two differing counts, eight differing helper orders'
    if kind == 'STRJOIN_STOPPED_PROJECTION':
        return verify_strjoin_stopped_projection(case_id, fixture, native, public)
    if kind == 'RESET_STATE':
        return verify_reset_state(case_id, fixture, native, public)
    if kind == 'DATA_QUERY_BOUNDARY_ORIGINAL':
        return verify_data_query_boundary(case_id, case, fixture, native, public)
    if kind == 'VARSAVE207_ORIGINAL_STOP':
        return verify_varsave207_original_stop(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'CHARASAVE208_ORIGINAL':
        return verify_charasave208_original(case_id, fixture, native, public)
    if kind == 'ACTIVE_KEY_COLD_ORIGINAL':
        return verify_active_key_cold(case_id, fixture, native, public)
    if kind == 'ACTIVE_REAL_ORIGINAL':
        return verify_active_real_original(case_id, fixture, native, public)
    if kind == 'TOSTR_CURRENT_ORIGINAL':
        saved = read_text('public_saved_log') if 'public_saved_log' in case else None
        return verify_tostr_current(case_id, fixture, native, public, read_text('diagnostic'), saved)
    if kind == 'METHODSTYLE135_ORIGINAL':
        return verify_methodstyle135(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'CSV_NUMERIC_SP_ORIGINAL':
        return verify_csv_numeric_sp_original(case_id, fixture, native, public)
    if kind == 'TRYCCALL_ARCHIVED':
        read_text('config')
        require(read_text('native_repeat') == native == public, 'TRYCCALL saved logs differ')
        fixture_lines = [line.strip() for line in fixture.splitlines()]
        log_lines = [line for line in native.splitlines()[1:] if not line.startswith('※')]
        if case_id.endswith('TRYCCALL_MISSING_ARGUMENT'):
            expected_calls = ['TRYCCALL ZZ_STRUCT_MISSING,ZZARG()']
            expected_log = ['BEFORE TRYCCALL_MISSING_ARGUMENT', 'MISSING_CATCH',
                            'MISSING_AFTER E=0 F=0 C=1 R0=777 R1=778',
                            'MISSING_GUARD S0=[KEEP] F9=861116', 'DONE TRYCCALL_MISSING_ARGUMENT']
        elif case_id.endswith('285_BINDING'):
            expected_calls = ['TRYCCALL ZZ285_ACCEPT,ZZ285_ARG()', 'TRYCCALL ZZ285_ACCEPT']
            expected_log = []
            for form, arg, helper in (('SUPPLIED', 41, 1), ('DEFAULT', 73, 0)):
                fields = [('BEFORE', 1), ('FOUND_PATH', 1), ('HITS', 1), ('ARG', arg),
                          ('COUNT', helper), ('ORDER', helper), ('CATCHCOUNT', 0), ('RESULT', 91), ('AFTER', 1)]
                expected_log.extend(f'ZZ285_{form}_{name}={value}' for name, value in fields)
            expected_log.append('ZZ285_DONE=1')
        else:
            require(case_id.endswith('RETAINED_NESTED'), 'Unknown archived TRYCCALL observation')
            expected_calls = ['TRYCCALL OUTER_OK', 'TRYCCALL MISSING_INNER']
            expected_log = ['BEFORE_OUTER', 'OUTER_ENTER', 'INNER_CATCH', 'AFTER_INNER_END',
                            'AFTER_OUTER_TRY', 'AFTER_OUTER_END']
        require([line for line in fixture_lines if line.startswith('TRYCCALL ')] == expected_calls
                and log_lines == expected_log, 'TRYCCALL fixture, binding, CATCH or continuation differs')
        return 'Own TRYCCALL invocation, bound arguments or missing-target handling, and continuation'
    if kind == 'METHOD_CALL_ARCHIVED':
        read_text('config')
        require(read_text('native_repeat') == native, 'Native repeats differ')
        lines = fixture.splitlines()
        if case_id == 'METHOD_ROUTING04_ESCAPE_01':
            prefix = 'ZZBATCH_' + case_id
            expected = [
                prefix + '_BEGIN', prefix + r'_OBS_value=[a\.b]',
                prefix + '_OBS_result0=[701]', prefix + '_OBS_result1=[702]',
                prefix + r'_OBS_results=[a\.b]', prefix + '_END', 'ZZBATCH_DONE',
            ]
            require('ESCAPE LOCALS:0' in lines and native == public
                    and native.splitlines()[1:] == expected, 'ESCAPE routing or continuation differs')
            return 'ESCAPE result routing and numeric RESULT sentinels'
        if case_id.startswith(('METHOD_TOFULL_', 'METHOD_TOHALF_')):
            command = case_id.split('_')[1]
            converted = {'TOHALF': 'Az ｶﾞｶﾞ', 'TOFULL': 'Ａｚ　ガガ'}[command]
            expected = [f'{command}MIX COUNT=1 RESULT=[{converted}] NUMERIC=777',
                        f'{command}EMPTY COUNT=1 RESULT=[] NUMERIC=777']
            observed = native.splitlines()
            require(all(f'{command} ZZ_{arg}()' in lines for arg in ('MIX', 'EMPTY'))
                    and native == public and observed[-1] == 'DONE'
                    and [line for line in observed if line.startswith(command)] == expected,
                    'Width conversion, helper calls, numeric RESULT, or continuation differs')
            return 'Width conversion, helper calls, numeric RESULT sentinel and continuation'
        call, position, invocation, markers = {
            'CALL_FAMILY_CURRENT_CALL_CALLEE_FAULT_20261116':
                ('CALL RCALLEE,RARG()', 32, 'C=1/(E-E)', ['BEFORE', 'ARG A=1 B=1', 'BODY_ENTER A=1 B=1 E=1']),
            'CALL_FAMILY_CURRENT_CALLFORM_ARG_FAULT_20261116':
                ('CALLFORM %RNAME()%,RARG(),1/(E-E)', 9, 'CALLFORM %RNAME()%,RARG(),1/(E-E)',
                 ['BEFORE', 'ARG A=2 B=21']),
        }[case_id]
        require(lines[8] == call and lines[position - 1] == invocation,
                'CALL or division by zero fixture line differs')
        prefixes = ('BEFORE', 'ARG ', 'BODY_ENTER', 'AFTER', 'DONE')
        require(all([line for line in text.splitlines() if line.startswith(prefixes)] == markers
                    for text in (native, public)), 'CALL execution markers differ')
        require(f'REVIEW.ERBの{position}行目' in native
                and '0による除算が行なわれました' in native
                and f'ERB/REVIEW.ERB:{position}: E_ARITH: 0による除算が行なわれました' in read_text('diagnostic'),
                'CALL diagnostic class or stop position differs')
        return 'CALL argument trace, body entry or absence, and division error stop position'
    if kind == 'SHIFT_BOUNDARY_ORIGINAL':
        side = case_id.removeprefix('SHIFTBOUND_')
        operator, offset = {'LEFT': ('<<', 0), 'RIGHT': ('>>', 19)}[side]
        conditions = json.loads(read_text('index'))['cases'][case_id]['conditions']
        read_text('config')
        require(len(conditions) == 19 and read_text('native_repeat') == native == public,
                'Shift condition count or saved log equality differs')
        lines = fixture.splitlines()
        observed = native.splitlines()
        require(observed[-1] == 'DONE', 'Shift fixture never reached DONE')
        for ordinal, condition in enumerate(conditions, offset):
            marker = f'SHIFT{ordinal}'
            expression = condition['expression']
            draw = f'PRINTFORML {marker} VALUE={{C}} COUNT={{A}} ORDER={{B}}'
            require(condition['marker'] == marker and condition['operator'] == operator
                    and operator in expression and draw in lines
                    and lines[lines.index(draw) - 1] == 'C=' + expression
                    and observed[ordinal + 1] == condition['observed_line'],
                    'Shift expression or saved result differs')
        return '19 signed shift conditions including boundary counts and operand evaluation order'
    if kind == 'POWER_FOLLOWUP_ORIGINAL':
        label = case_id.removeprefix('POWER_EXPR_FOLLOWUP_20261116_')
        base, exponent, result = {'ZERO': (2, 0, 1), 'NEGEXP': (2, -1, 0), 'NEGBASE': (-2, 3, -8)}[label]
        require('ZZPXR=POWER(ZZPXARG1(),ZZPXARG2())' in fixture.splitlines()
                and re.findall(r'^RETURNF (-?\d+)\r?$', fixture, re.M) == [str(base), str(exponent)],
                'POWER fixture call or arguments differ')
        read_text('config')
        require(read_text('native_repeat') == native, 'Native repetitions differ')
        expected = [
            f'BEGIN {label}', f'BEFORE {label} RET=-999999 R0=777 R1=778',
            f'ARG {label} SLOT=1 COUNT=1 ORDER=1', f'ARG {label} SLOT=2 COUNT=2 ORDER=12',
            f'AFTER {label} RET={result} R0=777 R1=778', f'STATE {label} S0=[SENTINEL0] S1=[SENTINEL1]',
            f'EXTRA {label} OUT=[OUT_SENTINEL] COUNT=2 ORDER=12', f'DONE {label}',
        ]
        prefixes = ('BEGIN ', 'BEFORE ', 'ARG ', 'AFTER ', 'STATE ', 'EXTRA ', 'DONE ')
        for observation in (native, public):
            require([line for line in observation.splitlines() if line.startswith(prefixes)] == expected,
                    'POWER result, sentinels, argument order or continuation differ')
        return 'POWER original return value, argument order, RESULT and RESULTS sentinels, and continuation'
    if kind == 'COLOR_FROMNAME_FINITE_ORIGINAL':
        return verify_color_fromname_finite(case_id, fixture, native, public)
    if kind == 'PRINTFORM_FOUR_ORIGINAL':
        diagnostic = read_text('diagnostic') if 'diagnostic' in case else None
        return verify_printform_four_original(case_id, fixture, native, public, diagnostic)
    if kind == 'BIT185_ORIGINAL':
        return verify_bit185_original(case_id, fixture, native, public)
    if kind in ('SAVEDENY_ORIGINAL', 'RECEIPT252_GRAPHICS_ORIGINAL'):
        if 'archived_stdout' in case:
            lossy = public.encode('cp932').decode('utf-8', errors='replace')
            require(lossy == read_text('archived_stdout'), 'Historical stdout transport differs')
        return verify_permission_or_graphics(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'ENCODEUNI_INDEX_STOP':
        return verify_encodeuni_index_stop(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'KANALOG_ORIGINAL':
        return verify_kanalog(case_id, fixture, native, public)
    if kind == 'LOG_DOMAIN':
        return verify_log_domain(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'OPDEC_ORIGINAL':
        return verify_opdec_original(case_id, fixture, native, public, read_text('diagnostic'), read_text)
    if kind == 'ONEINPUT_INVALID_RETRY':
        require(fixture.splitlines()[1:5] == ['ONEINPUT', 'PRINTFORM ONE_RESULT={RESULT}',
                'PRINTL', 'PRINTL AFTER_ONEINPUT'] and read_text('tape').splitlines() == ['ABC', '8'],
                'ONEINPUT command or reconstructed event sequence differs')
        require(native.splitlines() == ['Now Loading...', '8', 'ONE_RESULT=8', 'AFTER_ONEINPUT'],
                'Native retry result or continuation differs')
        require(public.splitlines()[1:5] == ['> 整数を入力してください。', '> 8', 'ONE_RESULT=8', 'AFTER_ONEINPUT']
                and read_text('public_log').splitlines() == ['Now Loading...', '整数を入力してください。',
                     '8', 'ONE_RESULT=8', 'AFTER_ONEINPUT'], 'PyEmuera retry or continuation differs')
        require('E_INPUT:' not in read_text('diagnostic'), 'Unexpected terminal input failure')
        return 'invalid entry, numeric retry and continued result 8; transport differs'
    if kind == 'CSVBASE_ASYMMETRIC':
        return verify_csvbase_asymmetry(case_id, fixture, native, public, read_text('diagnostic'), read_text)
    if kind == 'SAVEIO204_FAULT':
        return verify_saveio_observation(case_id, fixture, native, public, read_text('diagnostic'), read_text)
    if kind == 'REF_SAVEDATA_GUARD':
        require(read_text('header').splitlines() == ['#DIM REF SAVEDATA AUD_R']
                and 'REF_PREP_TITLE_REACHED' in fixture, 'REF/SAVEDATA fixture differs')
        require(all('REF_PREP_TITLE_REACHED' not in log for log in (native, public))
                and 'REFGUARD.ERH:1行目:SAVEDATAとREFキーワードは同時に指定できません' in native
                and 'ERB/REFGUARD.ERH:1: E_UNSUPPORTED: Global DYNAMIC / REF declarations'
                    in read_text('diagnostic'), 'REF/SAVEDATA load rejection or diagnostics differ')
        return 'both reject at header line 1 before title; diagnostic scopes differ'
    if kind == 'NOSKIP_TIMING':
        return verify_noskip_timing(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'LOADVAR_PARSER_ORIGINAL':
        prefix = ['Now Loading...', 'BEFORE_LOADVAR']
        lines = native.splitlines()
        if case_id == 'LOADVAR_DYNAMIC_NOT_EVALUATED_20261115':
            command = 'LOADVAR SUBSTRING(RESULTS:0,0,1/(RESULT-1))'
            require(fixture.splitlines()[1:6] == [
                        'RESULT=1', "RESULTS:0 '= \"VALUE\"", 'PRINTL BEFORE_LOADVAR',
                        command, 'PRINTL AFTER_LOADVAR']
                    and lines[:2] == prefix and lines[2].startswith('SEARCHBOUND01.ERBの5行目')
                    and lines[3:5] == [command, 'エラー内容：この機能は現バージョンでは使えません']
                    and 'AFTER_LOADVAR' not in native and public.splitlines() == prefix
                    and read_text('diagnostic').splitlines() == [
                        'ERB/SEARCHBOUND01.ERB:5: E_SOURCE_UNIMPLEMENTED: LOADVAR is NotImplCodeEE in '
                        'the supplied src1824; no fake success implementation',
                        '  at @SYSTEM_TITLE ERB/SEARCHBOUND01.ERB:5'],
                    'Historical LOADVAR dynamic probe or stop differs')
            return 'Both engines reject LOADVAR at line 5 without evaluating the division-by-zero argument'
        command, message = {
            'LOADVAR_PARSER_OMITTED_20261115': ('LOADVAR', '引数が足りません'),
            'LOADVAR_PARSER_NUMERIC_20261115': ('LOADVAR 1', '第1引数の型が正しくありません'),
        }[case_id]
        require(fixture.splitlines()[1:4] == ['PRINTL BEFORE_LOADVAR', command, 'PRINTL AFTER_LOADVAR']
                and lines[:2] == prefix and lines[2].startswith('SEARCHBOUND01.ERBの3行目')
                and lines[3:5] == [command, 'エラー内容：LOADVAR命令:' + message]
                and 'AFTER_LOADVAR' not in native and public.splitlines() == prefix
                and 'ERB/SEARCHBOUND01.ERB:3: E_SOURCE_UNIMPLEMENTED: LOADVAR' in read_text('diagnostic'),
                'Historical LOADVAR argument or stop differs')
        return 'Historical stop at line 3 on both engines; Native argument diagnostic differs'
    if kind == 'DEBUGOUTPUT218_WINDOW':
        return verify_debug_output_window(case_id, fixture, native, public,
                                          read_text('native_ordinary'), read_text('public_ordinary'))
    if kind == 'SHARED_ROUTE_WINDOW':
        return verify_shared_route_window(case_id, fixture, native, public, read_text('native_repeat'),
                                          read_text('public_repeat') if 'public_repeat' in case else None)
    if kind == 'UNICODE_CR_IF_CATCH':
        return verify_unicode_if_catch(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'CHARA_LOOKUP_FAULT':
        return verify_chara_lookup_fault(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'VARSIZE_DIMENSIONS':
        return check_varsize_dimensions(case_id, fixture, read_text('header'), native, public,
                                        read_text('diagnostic'))
    if kind == 'SHAPEIMG229':
        return check_shape_output(case_id, case, fixture, native, public, read_text('diagnostic'))
    if kind == 'ARRAYSHIFTEFFECT181':
        return check_arrayshift_effect(case_id, case, fixture, native, public, read_text('diagnostic'))
    if kind == 'COMPOUND248':
        return check_compound_248(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'PRINT16_FAULT':
        return check_print16_fault(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'TIMED_HISTORICAL':
        return check_timed_historical(case_id, fixture, native, public)
    if kind == 'ABS_STOPPED':
        return check_abs_stopped(case_id, fixture, native, public)
    if kind == 'PARSER_TIMING':
        return check_parser_timing(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'TEXTIO_MALFORMED':
        return check_malformed_textio(case_id, case, fixture, native, public)
    if kind == 'CSV_ABSENT99':
        return check_csv_absent(case_id, case, fixture, native, public, read_text('diagnostic'))
    if kind == 'WAIT_SEQUENCE':
        return check_wait_sequence(case_id, case, fixture, read_text('tape'), native, public)
    if kind == 'CHARA_LOOKUP_NORMAL':
        return check_chara_lookup_normal(case_id, case, fixture, native, public)
    if kind in {'NEXT_REPLAY', 'OUTPUTLOG_REPLAY'}:
        return check_replay_observation(case_id, case, fixture, native, public, read_text)
    if kind == 'PRINTWAIT_ORIGINAL_REPLAY':
        return check_printwait_replay(case_id, case, fixture, native, public, read_text('diagnostic'))
    if kind == 'INPUT_DEFAULT':
        require('INPUTS %DEFAULTS()%' in fixture.splitlines() and 'COUNT += 1' in fixture.splitlines(),
                'Unexpected dynamic-default fixture')
        for label, log, echo in (('Native', native, 'DEFAULT_SENTINEL'), ('PyEmuera', public, '> DEFAULT_SENTINEL')):
            expected = ['BEFORE_INPUTS', echo, 'RESULTS=[DEFAULT_SENTINEL]', 'DEFAULT_CALLS=1', 'DONE_INPUTS']
            trace = [line for line in log.splitlines()
                     if line in {'BEFORE_INPUTS', echo, 'DONE_INPUTS'} or line.startswith(('RESULTS=', 'DEFAULT_CALLS='))]
            require(trace == expected, f'{label}: dynamic default or continuation differs')
        return 'empty INPUTS uses the default, evaluates it once and continues'
    if kind == 'DELALL_SECOND':
        statements = fixture.splitlines()
        require(statements.count('ADDVOIDCHARA') == 3 and statements.count('DELALLCHARA') == 2
                and statements[12] == statements[14] == 'DELALLCHARA',
                'Unexpected consecutive clear fixture')
        state = ' M=1 T=2 A=0 R0=777 R1=778 S=[DELALL_SENTINEL]'
        expected = [f'BEFORE N=3{state}', f'FIRST N=0{state}', f'SECOND N=0{state}', 'DONE DELALL_SECOND']
        for label, log in (('Native', native), ('PyEmuera', public)):
            trace = [line for line in log.splitlines() if line.startswith(('BEFORE ', 'FIRST ', 'SECOND ', 'DONE '))]
            require(trace == expected, f'{label}: consecutive clear or pointer state differs')
        return 'populated-to-empty and empty-to-empty clear with saved pointers and result slots'
    if kind == 'LEVEL_CUSTOM':
        return check_custom_level(case_id, fixture, native, public)
    if kind == 'MACROFUNC':
        require(read_text('header').splitlines() == ['#DEFINE SUM(X) X+1'] and 'A=SUM(1,2)' in fixture.splitlines(),
                'Unexpected function-style macro fixture')
        require(native.splitlines() == [
            'Now Loading...',
            '警告Lv2:Header.ERH:1行目:関数型マクロは宣言できません',
            'ERHの読み込み中にエラーが発生したため処理を終了しました',
        ], 'Unexpected Native macro load diagnostic')
        require(public.splitlines() == ['Now Loading...'] and read_text('diagnostic').splitlines() == [
            'ERB/Header.ERH:1: E_UNSUPPORTED: Parameterized #DEFINE is not implemented'
        ], 'Unexpected PyEmuera macro load diagnostic')
        return 'function-style macro fixture and both engines’ header-load diagnostics'
    if kind == 'NESTEDSELECT':
        observed = [
            ('TRACE_OUTER_CASE2', 'OUTER_GOOD'), ('TRACE_INNER_CASE3', 'INNER_GOOD'),
            ('TRACE_AFTER_INNER', 'AFTER_INNER'), ('TRACE_AFTER_SELECT', 'AFTER_SELECT'),
        ]
        require(all(f'DEBUGPRINTFORML {name}\nPRINTFORML {value}' in fixture.replace('\r\n', '\n')
                    for name, value in observed), 'Supplemental fixture markers disagree')
        require(native.splitlines() == ['TRACE_BEFORE_SELECT', *[name for name, _ in observed]]
                and public.splitlines() == ['Now Loading...', *[value for _, value in observed]],
                'Supplemental nested SELECTCASE selection or continuation differs')
        return 'supplemental shared fixture: selected outer and inner branches and continuation'
    if kind == 'TRYFORM':
        return check_tryform(case_id, fixture, native, public, read_text('diagnostic'))
    if kind == 'PRINTPLAIN196':
        marker = case_id.removeprefix('PRINTPLAIN196_')
        require(f'{marker}_BEGIN' in fixture and f'{marker}_END' in fixture,
                'Fixture lacks the selected PRINT boundaries')
        comparison = json.loads(read_asset(ROOT, case['comparison']))
        row, = (row for row in comparison['rows'] if row['condition']['id'] == marker)
        block = re.compile(fr'^{marker}_BEGIN\r\n.*?^{marker}_END\r\n', re.M | re.S)
        for name, log in (('native-01', native), ('public-01', public)):
            require(block.findall(log) == [row['observed'][name]['raw_block']],
                    f'{name}: PRINT output differs from the comparison record')
        require(block.findall(native) == block.findall(public), 'PRINT output differs between engines')
        return 'PRINT case boundaries, literal layout and recorded state'
    if kind == 'CHARLIFE183':
        require('CASE COPYCHARA' in fixture and native == public, 'COPYCHARA fixture or output differs')
        lines = native.splitlines()
        require(lines[:2] == ['Now Loading...', 'CASE COPYCHARA'] and lines[-1:] == ['DONE'],
                'Missing COPYCHARA start or completion marker')
        require(all(lines.count(prefix + ' N=3') == 1 for prefix in ('B', 'A', 'M')),
                'Missing before, after or mutation state')
        return 'COPYCHARA before, after and source mutation observations'
    if kind == 'TRAINLIFE220':
        require('STOP_INACTIVE' in fixture, 'Missing STOP_INACTIVE fixture marker')
        pattern = re.compile(r'^T\|STOP_INACTIVE\|.+?(?=\r\n(?:T\||UNREACHED_|CASE220_DONE))', re.M | re.S)
        selected = [pattern.findall(log) for log in (native, public)]
        require(all(len(rows) == 1 for rows in selected), 'Missing or repeated STOP_INACTIVE checkpoint')
        fields = [
            dict(field.split('=', 1) for field in rows[0].replace('\r\n', '').split('|')[2:])
            for rows in selected
        ]
        require(fields[0] == fields[1] and len(fields[0]) == 14 and fields[0].get('H') == '0',
                'STOP_INACTIVE checkpoint state differs')
        return 'STOP_INACTIVE checkpoint and its 14 state fields'
    require(kind == 'LEVEL', f'Unknown direct observation kind: {kind}')
    condition = case_id.removeprefix('LEVEL_CURRENT_REFRESH_').removesuffix('_20261115')
    if condition == 'DEFAULT44':
        require(bool(fixture) and native == public and len(re.findall(r'^LEVEL\d+ INT=', native, re.M)) == 44,
                'DEFAULT44 observations differ or are incomplete')
        return '44 covered default level observations'
    command, _, limit = condition.partition('_')
    require(command in {'GETPALAMLV', 'GETEXPLV'} and limit in {'NEGATIVE', 'SIZEPLUS1'},
            'Unknown level condition')
    provenance = json.loads((ROOT / 'evidence/level-current-fixtures-recovered/index.json').read_bytes())['cases'][case_id]
    require(provenance['fixture'] == case['fixture'], 'Level fixture and recovery index disagree')
    original = read_asset(ROOT, provenance['source_fixture'])
    before = provenance['replace_before'].encode('ascii')
    after = provenance['replace_after'].encode('ascii')
    require(original.count(before) == 1 and original.replace(before, after) == fixture.encode('ascii'),
            'Level fixture differs from the recorded one-line change')
    if limit == 'SIZEPLUS1':
        log_pin = provenance['native_log']
        require(log_pin['asset'] == case['native'], 'Native log and recovery index disagree')
        previous = read_asset(ROOT, log_pin['source_log'])
        encoding = log_pin['replacement_encoding']
        before = log_pin['replace_before'].encode(encoding)
        after = log_pin['replace_after'].encode(encoding)
        require(previous.count(before) == 1
                and sha256(previous.replace(before, after)).hexdigest() == case['native']['sha256'],
                'Native log differs from the recorded stack frame replacement')
        native_lines, public_lines = native.splitlines(), public.splitlines()
        shared = native_lines[:7]
        require(shared == public_lines[:7] and shared[1] == f'CASE={condition}' and 'MAX=1001' in shared[-1],
                'Size-plus-one setup or helper trace differs')
        target = f'{command} ZZVALUE(),ZZMAX()'
        line, = (n for n, text in enumerate(fixture.splitlines(), 1) if text == target)
        require(f'SEARCHBOUND01.ERBの{line}行目' in native_lines[7]
                and native_lines[8].startswith('System.IndexOutOfRangeException:')
                and not any(value.startswith(('AFTER ', 'DONE_')) for value in native_lines),
                'Native stop position or exception differs')
        require(public_lines[7:] == ['AFTER COUNT=2 ORDER=12 INT=999 STR=[SENTINEL]', f'DONE_{condition}'],
                'PyEmuera continuation or result differs')
        return 'size-plus-one fixture bytes, native stop line, helper trace and saved result 999'
    require(f'CASE={condition}\r\n' in native and f'DONE_{condition}' in native,
            'Missing level execution boundaries')
    expected_line = 'AFTER COUNT=2 ORDER=12 INT=-1 STR=[SENTINEL]\r\n'
    require(native.count(expected_line) == 1 and native.replace(expected_line, expected_line.replace('INT=-1', 'INT=0')) == public,
            'Expected level difference or helper trace has changed')
    return 'negative-limit fixture bytes, saved result difference and helper trace'


def verify_configured_pilot(case_id, case, historical, split):
    def asset(ref):
        return read_asset(ROOT, {'file': ref['path'], 'sha256': ref['sha256']})

    original = asset(case['original_fixture'])
    asset(case['recovered_configuration'])
    derivative = asset(case['outputlog_fixture'])
    runs = case['observed_runs']
    require(runs['native_original']['fixture_sha256'] == case['original_fixture']['sha256']
            and runs['native_outputlog']['fixture_sha256'] == case['outputlog_fixture']['sha256']
            and case['original_fixture'] == historical['erb']
            and case['recovered_configuration']['sha256'] == historical['native_config']['sha256']
            and case['historical_native_prelaunch_config_sha256'] is None,
            'Pilot launch fixture or configuration differs')
    for mode in ('native_original', 'native_outputlog'):
        require(runs[mode]['desktop_closed'] and runs[mode]['input_sent'] == (case_id == 'PRINTW01'),
                'Unexpected Native input or desktop state')
    native_log = split(asset(case['native_log']))
    if case_id == 'PRINTW01':
        for crop in case['owned_display_crops'].values():
            require(asset(crop).startswith(b'\x89PNG\r\n\x1a\n'), 'Unexpected pilot crop format')
        require(original.count(b'\nINPUT') == 1
                and derivative == original.replace(b'\nINPUT', b'\nOUTPUTLOG\r\nINPUT'),
                'Wait observation fixture differs from the recorded insertion')
        cli = json.loads(asset(case['public_saved_replay']))['cases'][case_id]['public_cli_replay']
        before = bytes.fromhex(cli['before_input_stdout_hex'])
        after = bytes.fromhex(cli['after_first_input_stdout_hex'])
        require(sha256(bytes.fromhex(cli['stdout_hex'])).hexdigest() == cli['stdout_sha256']
                and cli['stdin_chunks_hex'] == ['4142430a', '370a']
                and b'WAITMARK' in before and b'AFTERWAIT' not in before
                and after.startswith(before) and b'AFTERWAIT' in after
                and case['input_steps'] == ['ABC', 'Enter']
                and native_log == ['Now Loading...', 'WAITMARK', 'ABC', 'AFTERWAIT']
                and case['selected_native_before_after'] == {'before': native_log[:2], 'after': native_log},
                'Wait markers, input bytes or retained observation differ')
        return 'saved input boundaries, Native continuation log and original fixture crop integrity'
    require(original.count(b'\nQUIT') == 1
            and derivative == original.replace(b'\nQUIT', b'\nOUTPUTLOG\r\nQUIT'),
            'Pilot observation fixture differs from the recorded insertion')
    public = asset(case['public_stdout'])
    stderr = asset(case['public_stderr'])
    old_cli = historical['public_cli_replay']
    require(runs['public_original']['exit_code'] == 0
            and sha256(public).hexdigest() == old_cli['stdout_sha256']
            and sha256(stderr).hexdigest() == old_cli['stderr_sha256']
            and not case['input_steps']
            and case['selected_rows'] == [line for line in old_cli['lines'] if line != 'Now Loading...'],
            'Public pilot replay differs from the retained receipt')
    selected = case['selected_rows']
    require([line for line in native_log if line in selected]
            == [line for line in split(public) if line in selected] == selected,
            'Selected Native and public pilot rows differ')
    return 'recovered configuration, instrumented Native log and public replay'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append', help='Verify only this case ID. Repeat to select several.')
    args = parser.parse_args()
    selected = set(args.case or [])
    results = {}
    try:
        for name in COLLECTIONS:
            root = ROOT / 'evidence' / name
            cases = json.loads((root / 'index.json').read_bytes())['cases']
            codecs = json.loads((root / 'text-previews.json').read_bytes())
            for case_id, case in sorted(cases.items()):
                if not selected or case_id in selected:
                    results[case_id] = verify_case(root, codecs, case_id, case)
        for collection in BATCH_COLLECTIONS:
            root = ROOT / 'evidence' / collection['name']
            index = json.loads((root / 'index.json').read_bytes())
            batches = {batch['batch_id']: batch for batch in index['batches']}
            verify_batch = {
                'printdata': verify_printdata_case, 'slice': verify_slice_case, 'unicode': verify_unicode_batch_case,
                'priority': verify_priority_case,
            }[collection['kind']]
            for case in index['cases']:
                case_id = case['case_id']
                if not case_id.startswith(tuple(collection['case_prefixes'])):
                    continue
                if not selected or case_id in selected:
                    require(case_id not in results, f'Duplicate verification entry: {case_id}')
                    results[case_id] = verify_batch(root, batches[case['batch_id']], case)
        direct = json.loads((ROOT / 'harness/direct-historical-observations.json').read_bytes())
        for case_id, case in direct.items():
            if not selected or case_id in selected:
                require(case_id not in results, f'Duplicate verification entry: {case_id}')
                results[case_id] = verify_direct_case(case_id, case)
        pilots = json.loads((ROOT / COLLECTION_INDEX['pilot_followup']).read_bytes())['cases']
        if not selected or selected & pilots.keys():
            pilot_source = 'evidence/c2-initial-native-configs-196/pilot-native-receipt-readback.json'
            historical = json.loads((ROOT / pilot_source).read_bytes())['cases']
            split = runpy.run_path(str(ROOT / 'harness/verify_paired_observations.py'))['split']
            for case_id, case in pilots.items():
                if not selected or case_id in selected:
                    require(case_id not in results, f'Duplicate verification entry: {case_id}')
                    results[case_id] = verify_configured_pilot(case_id, case, historical[case_id], split)
        if not selected or selected - results.keys():
            paired = runpy.run_path(str(ROOT / 'harness/verify_paired_observations.py'))
            for case_id, result in paired['verify_paired_observations'](
                    ROOT, selected - results.keys(), COLLECTION_INDEX['paired_observation_cases']).items():
                require(case_id not in results, f'Duplicate verification entry: {case_id}')
                results[case_id] = result
        require(not selected - results.keys(), 'Unknown case ID: ' + ', '.join(sorted(selected - results.keys())))
    except (OSError, ValueError, KeyError, IndexError) as error:
        parser.exit(1, f'Verification failed: {error}\n')
    print(json.dumps({'verified_cases': len(results), 'cases': results}, indent=2))


if __name__ == '__main__':
    main()
