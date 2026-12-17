"""Check the published ledger independently of game fixtures or binaries."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent
pins = json.loads((root / 'run-conditions.json').read_text(encoding='utf-8'))
for line in (root / 'SHA256SUMS').read_text(encoding='utf-8').splitlines():
    digest, name = line.split('  ', 1)
    if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
        raise ValueError(f'Hash mismatch: {name}')
with (root / 'case-results.csv').open(encoding='utf-8', newline='') as f:
    rows = list(csv.DictReader(f))
keys = {(x['suite'], x['id']) for x in rows}
if len(rows) != len(keys) or len(keys) != pins['case_space']:
    raise ValueError('Unexpected number of cases or duplicate (suite, id)')
counts = Counter(x['outcome'] for x in rows)
if counts != pins['counts'] or Counter(x['suite'] for x in rows) != pins['suites']:
    raise ValueError('Published counts do not match the ledger')
with (root / 'windows-gui.csv').open(encoding='utf-8', newline='') as f:
    gui = list(csv.DictReader(f))
if len(gui) != 10 or len({x['condition_key'] for x in gui}) != len(gui):
    raise ValueError('Windows GUI records are incomplete or duplicated')
if any((x['suite'], x['id']) not in keys for x in gui):
    raise ValueError('Unknown case ID in Windows GUI notes')
print(json.dumps({'cases':len(rows), 'outcomes':dict(counts), 'windows_gui_separate':len(gui)}, indent=2))
