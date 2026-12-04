import argparse
from hashlib import sha256
import json, re
from pathlib import Path
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4
from zipfile import ZipFile

parser = argparse.ArgumentParser(description='Compare graphics pixel readback with a saved Emuera log.')
parser.add_argument('run', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--family', choices=('TIFF', 'JPEG', 'ICO', 'JPEG-MATRIX', 'METAFILE',
                                         'BMP-MATRIX', 'METAFILE-VECTOR'), default='TIFF')
args = parser.parse_args()
here = args.run
# These fixtures reuse the matrix probe's recorded markers.
marker = {'ICO': 'TIFF', 'JPEG-MATRIX': 'TIFF', 'METAFILE': 'TIFF',
          'BMP-MATRIX': 'TIFF', 'METAFILE-VECTOR': 'VECTOR'}.get(args.family, args.family)
label = marker + '='
done = marker + ('_VERTICAL_DONE' if args.family == 'JPEG' else '_MATRIX_DONE')
game = here/'game'
with ZipFile(here/'input/fixture.zip') as archive:
    archive.extractall(game)
def selected(data):
    return [line for line in data.decode('utf-16').splitlines()
            if line.startswith((label, 'DIMS=', 'PIX=')) or line == done]
def by_case(lines):
    cases = {}
    assert lines[-1] == done
    for line in lines[:-1]:
        if line.startswith(label):
            i = int(re.fullmatch(label + r'(\d+) RC=-?\d+', line)[1])
            cases[i] = [line]
        else:
            cases[i].append(line)
    return cases
engine = here/'input/PyEmuera.pyz'
os.environ["PYEMUERA_TEST_PYZ"] = str(engine)
from test_jsonl_v2_process import Peer

def fixture_dir(suffix=None, prefix=None, dir=None):
    parent = Path(dir or here)
    dest = parent / ((prefix or "") + uuid4().hex + (suffix or ""))
    dest.mkdir()
    return str(dest)

context = unittest.TestCase()
try:
    with patch.object(tempfile, "mkdtemp", fixture_dir):
        peer = Peer(context, game, width=760)
    shutil.copytree(game/"RESOURCES", peer.game/"RESOURCES")
    shutil.copyfile(game/"emuera.config", peer.game/"emuera.config")
    assert peer.attach()["ok"]
    assert peer.event("session.ended")["reason"] == "normal"
    actual = by_case(selected((peer.game/".pyemuera/logs/emuera.log").read_bytes()))
finally:
    context.doCleanups()
expected = by_case(selected((here/'input/native.bin').read_bytes()))
assert expected
checked = [i for i in expected if expected[i] == actual.get(i)]
different = sorted((expected.keys() | actual.keys()) - set(checked))
receipt={'engine_sha256':sha256(engine.read_bytes()).hexdigest(),'native_log_sha256':
         sha256((here/'input/native.bin').read_bytes()).hexdigest(),'python':sys.version,
         'matched_cases':checked,'different_cases':different,
         'actual':actual,'expected':expected}
args.output.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print(f'Exact matching {args.family} cases: {len(checked)}/{len(expected)}')
raise SystemExit(bool(different))
