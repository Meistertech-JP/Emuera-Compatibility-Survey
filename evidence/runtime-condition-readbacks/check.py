"""Check original runtime condition readbacks from an extracted survey archive."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys

ROOT = Path(sys.argv[1]).resolve(strict=True)
GROUP = 'evidence/runtime-condition-readbacks/'
assert __debug__


def read(path):
    name = PurePosixPath(path)
    assert not name.is_absolute() and '..' not in name.parts and '\\' not in path and ':' not in path
    resolved = (ROOT / name).resolve(strict=True)
    assert resolved.is_relative_to(ROOT)
    return resolved.read_bytes()


def digest(raw):
    return sha256(raw).hexdigest()


registry = {r['case_id']: r['scenario_verdict'] for r in json.loads(read('results/survey.json'))['main_scenarios']}
assert len(registry) == 2898
index = json.loads(read(GROUP + 'index.json'))
assert len(index['cases']) == 107
checked = {}
for cid, row in index['cases'].items():
    assert row['historical_verdict'] == registry[cid]
    refs = row['files']
    assert len(refs) == len({ref['path'] for ref in refs})
    assert any(ref['path'].startswith(GROUP + 'streams/') for ref in refs)
    assert any(not ref['path'].startswith(GROUP) for ref in refs)
    assert refs[0]['path'] == f'{GROUP}cases/{cid}.json'
    detail = json.loads(read(refs[0]['path']))
    assert list(detail['cases']) == [cid]
    assert detail['cases'][cid]['historical_verdict'] == registry[cid]
    assert detail['survey_sha256'] == index['baseline_survey_sha256']
    for ref in refs:
        path = ref['path']
        if path not in checked:
            raw = read(path)
            checked[path] = (digest(raw), len(raw))
        assert checked[path] == (ref['sha256'], ref['bytes']), path
print(f'107 observations with {len(checked)} distinct verified evidence files')
