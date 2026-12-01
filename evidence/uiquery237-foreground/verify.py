"""Check the three preserved foreground observations without desktop access."""
from hashlib import sha256
import json
from pathlib import Path

here=Path(__file__).resolve().parent
root=here.parents[1]
doc=json.loads((here/'index.json').read_bytes())
assert doc['input_desktop_restored'] and len(doc['cases'])==3
for name,row in doc['cases'].items():
    for ref in row['files']:
        p=(root/ref['path']).resolve()
        assert p.is_relative_to(root)
        data=p.read_bytes()
        if len(data)!=ref['bytes'] or sha256(data).hexdigest()!=ref['sha256']:
            raise ValueError(ref['path'])
    log=(root/row['emuera_log']['path']).read_bytes().decode('utf-16').splitlines()
    expected=[f'OBS237 S={i} V=1 A=0 R=1' if '_isactive_' in name else f'OBS237 S={i} V=0 A={i} R=0'
              for i in (1,2)]
    assert [x for x in log if x.startswith('OBS237 ')]==expected==row['observations']
    assert 'DONE237' in log
    assert row['native']['exit_code'] is None and row['native']['forced_after_log']
    assert row['candidate']['console_foreground_before_engine'] and row['candidate']['foreground_count']>0
    assert row['candidate']['exit_code']==0
print('PASS: 3 foreground cases, 6 expected observations')
