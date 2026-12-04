"""Verify the saved two-engine observations and input hashes with the Python standard library."""
import hashlib
import json
from pathlib import Path
import zipfile
from collections import Counter

ROOT = Path(__file__).resolve().parent
def digest(b):
    return hashlib.sha256(b).hexdigest()

def check(test, message):
    if not test:
        raise ValueError(message)

def main():
    with (ROOT / 'sha256.txt').open(encoding='ascii') as f:
        for line in f:
            h, name = line.strip().split('  ', 1)
            check(digest((ROOT/name).read_bytes()) == h, name)
    summary = json.loads((ROOT/'summary.json').read_bytes())
    rows = [json.loads(line) for line in (ROOT/'cases.jsonl').read_bytes().splitlines()]
    ids = {row['case_id'] for row in rows}
    check(len(ids) == len(rows) == summary['case_ids'] == 114, 'case count')
    register = ROOT.parents[2]/'results/survey.json'
    if register.exists():
        original = json.loads(register.read_bytes())
        check({r['case_id'] for r in original['grammar_cases']} == ids, 'original grammar register')
    stops = Counter()
    used = set()
    with zipfile.ZipFile(ROOT/'captures.zip') as z:
        def member(path, h, size):
            used.add(path)
            b = z.read(path)
            check(len(b) == size and digest(b) == h, path)
            return b
        def raw(ref):
            return member(ref['member'], ref['sha256'], ref['size'])
        for row in rows:
            files = {name: member('inputs/'+v['sha256'], v['sha256'], v['size']) for name,v in row['files'].items()}
            observations = row['observations']
            check(set(observations) == set(summary['engines']), row['case_id'])
            signatures = []
            for ver in ('3.1.0', '3.2.0'):
                o = observations[ver]
                so, se = (raw(o['streams'][ch]) for ch in ('stdout','stderr'))
                logs = [raw(r) for r in o['outputlog_snapshots']]
                last = raw(o['outputlog_latest']) if o['outputlog_latest'] else None
                check(not o['timeout'], row['case_id'])
                d = o['diagnostic']
                if d:
                    check(o['exit_code'] == 1, row['case_id'])
                    loc = f"{d['file']}:{d['line']}: {d['code']}: ".encode('ascii')
                    check(loc in se, row['case_id'])
                    data = files[d['file']]
                    try: source = data.decode('utf-8-sig')
                    except UnicodeDecodeError: source = data.decode('cp932')
                    check(source.splitlines()[d['line']-1] == d['source_line'], row['case_id'])
                    if ver == '3.2.0': stops[d['code']] += 1
                else:
                    check(o['exit_code'] == 0 and o['case_output_lines'] > 0, row['case_id'])
                signatures.append((o['exit_code'], so, se, logs, last, d, o['last_case_output']))
            check(signatures[0] == signatures[1] and all(row['comparison'].values()), row['case_id'])
        check(used == set(z.namelist()) and len(used) == len(z.namelist()), 'ZIP membership')
    check(stops == summary['diagnostics_per_engine'], 'error counts')
    print(f'{len(ids)} case pairs, {2*len(ids)} executions, {len(used)} ZIP members verified')
if __name__ == '__main__':
    main()
