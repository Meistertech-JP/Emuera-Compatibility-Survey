"""Verify the grouped Native and public CLI observations bundled with the survey."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import PurePosixPath
import re
from zipfile import ZipFile


def digest(raw):
    return sha256(raw).hexdigest()


def split(raw):
    codecs = ('utf-16',) if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else ('utf-8-sig','cp932')
    for codec in codecs:
        try:
            return raw.decode(codec).splitlines()
        except UnicodeDecodeError:
            continue
    raise ValueError('Recorded output encoding is not recognized')


def observed(expected, actual):
    """Find each selected row in order, while allowing unselected log rows."""
    assert expected
    cursor = iter(actual)
    return all(any(candidate==line for candidate in cursor) for line in expected)


def markers_by_mode(grp, row, loaded):
    if grp=='varset-cvarset-batches-historical':
        return row['condition_markers_by_run']
    if grp in ('displaystate-method-historical','operator-logic-batches-historical') or (
            grp=='getnum-222-historical' and 'compared_markers' in row):
        return {mode:row['compared_markers'] for mode in loaded}
    if grp=='arrayordereffect-matchexpr-original-historical':
        comp=row['comparison_scope']
        return {mode:[comp['native_marker' if mode.startswith('native-') else 'pyemuera_marker']]
                for mode in loaded}
    if grp=='refcommand210-observed-historical':
        return row['observations']['actual_markers']
    if grp=='search02-strfind-neg1-original-historical':
        prefix=row['case_marker'].removesuffix('_BEGIN/END')
        expected=row['comparison_scope']
        if isinstance(expected,str):
            expected=json.loads(expected)
        return {mode:[prefix+'_BEGIN',
                      *[f'{prefix}_OBS_{name}=[{val}]' for name,val in expected[side].items()],prefix+'_END']
                for mode in loaded if (side:='native' if mode.startswith('native-') else 'public') in expected
                and expected[side]}
    return {}


class Evidence:
    def __init__(self, root):
        self.root = root.resolve()
        self.manifest = {
            row['path']: (row['size'], row['sha256'])
            for row in json.loads((root / 'manifests/public-file-set.json').read_bytes())['files']
            if row['root'] == 'repo'
        }
        self.read = {}

    def load(self, path, expected=None):
        size, pin = self.manifest[path]
        if expected is not None and pin != expected:
            raise ValueError("Evidence reference disagrees with the manifest: " + path)
        if path not in self.read:
            relative = PurePosixPath(path)
            resolved = (self.root / relative).resolve(strict=True)
            if (relative.is_absolute() or '..' in relative.parts or chr(92) in path
                    or ':' in path or not resolved.is_relative_to(self.root)):
                raise ValueError("Unsafe evidence path")
            raw = resolved.read_bytes()
            if (len(raw), digest(raw)) != (size, pin):
                raise ValueError("Evidence file failed validation: " + path)
            self.read[path] = raw
        return self.read[path]


def compare_math254(evidence, case_id, row, input_paths):
    records = json.loads(evidence.load('evidence/paired-launch-replays-20261127/index.json'))
    pair = records['cases'][case_id]['comparison']
    assert pair['historical_verdict'] == row['historical_verdict']
    assert {ref['path'] for ref in pair['inputs']} == set(input_paths)
    for ref in pair['inputs']:
        evidence.load(ref['path'], ref['sha256'])
    for refs in row['outputs'].values():
        for ref in refs:
            evidence.load('evidence/math254-original-historical/' + ref['file'], ref['sha256'])

    prefixes = ('BEGIN254 ', 'BEFORE254 ', 'TRACE254 ', 'AFTER254 ', 'DONE254 ')
    wanted = pair['native_markers']
    assert wanted and wanted[0] == row['case_marker']
    stop_line = pair['native_stop_line']
    body = pair['native_diagnostic_body']
    for ref in pair['native_logs']:
        lines = split(evidence.load(ref['path'], ref['sha256']))
        assert [line for line in lines if line.startswith(prefixes)] == wanted
        if stop_line is not None:
            assert any(f'ZZ254.ERBの{stop_line}行目でエラーが発生' in line for line in lines)
            assert f'エラー内容：{body}' in lines

    diagnostics = {}
    for version, replay in pair['runs'].items():
        refs = pair['cli_streams'][version]
        stdout = split(evidence.load(refs['stdout']['path'], replay['stdout_sha256']))
        stderr = split(evidence.load(refs['stderr']['path'], replay['stderr_sha256']))
        assert [line for line in stdout if line.startswith(prefixes)] == replay['markers']
        # One archived comparison excludes the final ORDER field from its selected row.
        for raw_line, selected in zip(replay['markers'], replay['compared_markers'], strict=True):
            assert raw_line == selected or (
                case_id == 'MATH254_EXPONENT_method_43' and version == '3.1.0.dev1'
                and raw_line == selected + ' ORDER=1'
            )
        if stop_line is not None:
            prefix = f"ERB/ZZ254.ERB:{stop_line}: {replay['diagnostic_code']}: "
            assert prefix + replay['diagnostic_body'] in stderr
            assert replay['exit_code'] != 0
            diagnostics[version] = replay['diagnostic_body']
        else:
            assert replay['exit_code'] == 0
    return {'inputs': input_paths, 'markers': wanted, 'native_stop_line': stop_line,
            'native_diagnostic': body, 'cli_diagnostics': diagnostics,
            'invocation_scope': row['comparison_scope']}


def compare_inactive_console(row, output_lines, input_paths):
    native = row['native_marker_lines']
    public = row['pyemuera_marker_lines']
    assert native and native == public
    assert row['run_receipts']['public-01']['inherited_console'] is True
    for ref in row['outputs']['Emuera'] + row['outputs']['PyEmuera']:
        path = 'evidence/skip-call-classic-original-historical/' + ref['file']
        assert [line for line in output_lines[path] if line in native] == native
    return {'inputs': input_paths, 'markers': native, 'invocation_scope': row['comparison_scope']}


def compare_console_geometry(evidence, case_id, row, output_lines, input_paths):
    base = 'evidence/skip-call-classic-original-historical/CLASSIC243/'
    cases = json.loads(evidence.load(base + 'geometry-index.json'))['cases']
    ref, = cases[case_id]['files']
    receipt = evidence.load(ref['path'], ref['sha256'])
    condition = row['condition']
    axis, marker = {'CLIENTWIDTH_state': (0, 'WIDTH243'), 'CLIENTHEIGHT_state': (1, 'HEIGHT243')}[condition]
    selected = {side: row[field] for side, field in
                (('Emuera', 'native_marker_lines'), ('PyEmuera', 'pyemuera_marker_lines'))}
    for side, logs in row['outputs'].items():
        for log in logs:
            lines = output_lines['evidence/skip-call-classic-original-historical/' + log['file']]
            assert [line for line in lines if line.startswith(marker + ' ')] == selected[side]

    with ZipFile(BytesIO(receipt)) as observations:
        assert sorted(observations.namelist()) == ['cli-emuera.log', 'native-emuera.log', 'result.json']
        result = json.loads(observations.read('result.json'))
        assert set(input_paths) == {base + 'inputs/' + name for name in result['inputs']}
        for name, pin in result['inputs'].items():
            evidence.load(base + 'inputs/' + name, pin)
        native = result['native']
        cli = result['cli']
        assert native['matching_child']['size'] == native['erb_size']
        assert cli['win32_client_sizes'] == [cli['erb_size']]
        measurements = {}
        for name, engine in (('native', native), ('cli', cli)):
            log = observations.read(name + '-emuera.log')
            assert digest(log) == engine['log_sha256']
            lines = split(log)
            value = engine['erb_size'][axis]
            assert [line for line in lines if line.startswith(marker + ' ')] == [f'{marker} V={value}']
            assert lines.count('DONE243') == 1
            measurements[name] = value
        assert all(native['log_sha256'] == ref['sha256'] for ref in row['outputs']['Emuera'])
    return {'inputs': input_paths, 'historical_markers': selected, 'win32_readback': measurements,
            'invocation_scope': row['comparison_scope'], 'equal_host_geometry_assessed': False}


def compare_saved_case(archive, cid, grp, row):
    base=f'evidence/{grp}/'
    inputs=[]
    for ref in row['inputs'] if isinstance(row['inputs'],list) else row['inputs'].values():
        path=ref.get('path') or base+ref['file']
        inputs.append(path)
        archive.load(path,ref['sha256'])
    assert inputs
    if grp == 'math254-original-historical':
        return compare_math254(archive, cid, row, inputs)
    out=row.get('outputs',{})
    lookup={}
    for refs in out.values():
        for ref in refs:
            path=base+ref['file']
            lookup[path]=archive.load(path,ref['sha256'])
    if grp == 'skip-call-classic-original-historical':
        lines = {name: split(raw) for name, raw in lookup.items()}
        if row['condition'] in {'CLIENTWIDTH_state', 'CLIENTHEIGHT_state'}:
            return compare_console_geometry(archive, cid, row, lines, inputs)
        return compare_inactive_console(row, lines, inputs)

    if grp=='strdata-188-historical':
        picked={}
        for condition, cases in row['compared_conditions'].items():
            window=[word for vals in cases.values() for word in vals]
            assert window
            checked_modes={}
            for side, refs in out.items():
                selected=[base+ref['file'] for ref in refs if ref['file'].startswith(condition+'/') and
                          ref['file'].endswith('emuera.log')]
                assert selected and all(observed(window,split(lookup[path])) for path in selected)
                checked_modes[side]=selected
            picked[condition]={'expected_lines':window,'logs':checked_modes}
        return {'inputs':inputs,'markers':picked,'invocation_scope':row['comparison_scope']}

    native={name:split(value) for name,value in lookup.items() if re.search(r'/native-0[12]/.+\.log$',name)}
    public={name:split(value) for name,value in lookup.items() if not re.search(r'/native-0[12]/',name)}
    assert len(native)>=2 and public, cid
    loaded={re.search(r'/(native-0[12])/',name).group(1):raw for name,raw in native.items()}
    preferred=next((raw for name,raw in public.items() if name.endswith('/emuera.log')),None)
    if preferred is None:
        preferred=next(raw for name,raw in public.items() if 'stdout' in name)
    if grp=='boundary241-original-historical':
        # OUTPUTLOG was taken before the failing operands. Stdout retained helper rows.
        preferred=next(raw for name,raw in public.items() if 'stdout' in name)
    loaded['py']=preferred
    expected=markers_by_mode(grp,row,loaded)
    if expected:
        if 'public-01' in expected:
            loaded['public-01']=preferred
        for mode, wanted in expected.items():
            assert observed(wanted,loaded[mode]), (cid,mode,wanted,loaded[mode])
        actual=expected
    elif grp=='getnum-222-historical':
        both=list(native.values())
        assert both[0]==both[1]
        assert any('SEARCHBOUND01.ERB\u306e29\u884c\u76ee' in line for line in both[0])
        diag=[line for name,raw in public.items() if 'stderr' in name for line in raw
              if ': E_VARIABLE: Unknown variable NOT_A_VAR222' in line]
        assert len(diag)==1 and 'ERB/SEARCHBOUND01.ERB:' in diag[0]
        actual={'native_stop':29,'public_diagnostic':diag[0]}
    elif grp=='boundary241-original-historical':
        mark=row['case_marker']
        nseq=[[line for line in raw if line.startswith(('CASE241',mark,'DONE241'))] for raw in native.values()]
        pseq=[line for line in preferred if line.startswith(('CASE241',mark,'DONE241'))]
        assert nseq[0] and nseq[0]==nseq[1] and pseq
        same=nseq[0]==pseq
        assert same == (row['historical_verdict']=='matched_scoped'), (cid,mark,nseq[0],pseq)
        stop = next((re.search(r'SEARCHBOUND01\.ERB\u306e(\d+)\u884c\u76ee',line) for line in
                     next(iter(native.values())) if '\u767a\u751f\u3057\u307e\u3057\u305f' in line),None)
        pubstop=next((line for name,raw in public.items() if 'stderr' in name
                      for line in raw if re.match(r'ERB/SEARCHBOUND01.ERB:\d+: E_',line)),None)
        if row['historical_verdict']=='matched_scoped' and stop:
            assert pubstop and f':{stop.group(1)}:' in pubstop
        actual={'native':nseq[0],'public':pseq,'native_stop_line':int(stop.group(1)) if stop else None,
                'public_error':pubstop}
    else:
        raise AssertionError((cid,grp,'No comparison was made'))
    return {'inputs':inputs,'markers':actual,'log_paths':list(lookup),'invocation_scope':row.get('comparison_scope',row.get('limitations'))}


def verify_paired_observations(root, selected, case_file):
    if not __debug__:
        raise ValueError('Paired observation checks require Python assertions')
    evidence = Evidence(root)
    groups = json.loads(evidence.load(case_file))
    survey = json.loads(evidence.load('results/survey.json'))
    verdicts = {row['case_id']: row['scenario_verdict'] for row in survey['main_scenarios']}
    results = {}
    for group, case_ids in groups.items():
        requested = set(case_ids) & selected if selected else case_ids
        if not requested:
            continue
        cases = json.loads(evidence.load(f'evidence/{group}/index.json'))['cases']
        for case_id in sorted(requested):
            row = cases[case_id]
            if case_id in results or row['historical_verdict'] != verdicts[case_id]:
                raise ValueError(f'Case provenance differs: {case_id}')
            try:
                detail = compare_saved_case(evidence, case_id, group, row)
            except (AssertionError, StopIteration, UnicodeError) as exc:
                raise ValueError(f'Paired observations failed for {case_id}') from exc
            results[case_id] = {'collection': group, 'verdict': verdicts[case_id], **detail}
    return results
