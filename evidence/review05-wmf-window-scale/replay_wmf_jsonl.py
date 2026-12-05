"""Run the preserved WMF ERB fixture through the published JSONL v2 engine."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import unittest
from zipfile import ZipFile


def main(engine, fixtures, harness, output):
    output.mkdir()
    original = output / 'input'
    with ZipFile(fixtures) as archive:
        assert archive.testzip() is None
        for name in archive.namelist():
            assert (original / name).resolve().is_relative_to(original)
        archive.extractall(original)
    os.environ['PYEMUERA_TEST_PYZ'] = str(engine)
    sys.path.insert(0, str(harness))
    import test_jsonl_v2_process as peer

    class RetainedGame:
        def __init__(self):
            self.name = output / 'game'
            self.name.mkdir()

        def cleanup(self):
            # The run directory contains the final log and the staged inputs.
            pass

    peer.tempfile.TemporaryDirectory = RetainedGame
    case = unittest.TestCase()
    try:
        host = peer.Peer(case, original, width=1280)
        shutil.copytree(original / 'RESOURCES', host.game / 'RESOURCES')
        shutil.copyfile(original / 'emuera.config', host.game / 'emuera.config')
        assert host.attach()['ok']
        assert host.event('session.ended')['reason'] == 'normal'
        host.proc.stdin.close()
        assert host.proc.wait(timeout=10) == 0
        log = host.game / '.pyemuera/logs/emuera.log'
        raw = log.read_bytes()
        (output / 'outputlog.bin').write_bytes(raw)
        (output / 'stderr.bin').write_bytes(host.proc.stderr.read())
    finally:
        assert case.doCleanups()

    expected = ('691cf51b8ec6aa779219be1a0067787697ee0c8ba39189af50091f28f8124980', '123c9ab583373399b6f177620c05abb6f438295cfab867ff235a3d5ab046f3e5', '1991abf5c4a5249bb3982a266e17188a32a00a5bc9f36793b7ccdfa50f24e3e3', '95c31eb9c47668a56578626e97d2499e2235c47526d833e508e7beb4c69c4886', '898c4bdcd1c7f2fb8bbe16290adf4dfc33f304d7aaa31dfa9094b1115b69feb6', 'bbd146895f7cc8869ce6f1819579d8a007807f455c014028cad2273e609c4240', 'e2cb0544d45281fb5e4eaa37be9d7b2fd7f5e5d5e603976ffedfc43f82190e62', '40adbdfa44da2c55b7c94f34066509e07a5e116e9d5b6ed62c635e016b255c19', 'e4c837b62368acd26654ddabcd3f346506d6250104dbc4f88c1f354f22ceb334')
    results = {}
    for line in raw.decode('utf-16').splitlines():
        if line.startswith('VECTOR='):
            ordinal, rc = line.removeprefix('VECTOR=').split(' RC=')
            index = int(ordinal)
            results[index] = {'rc': int(rc), 'values': []}
        elif line.startswith('DIMS='):
            results[index]['dimensions'] = list(map(int, line[5:].split(',')))
        elif line.startswith('PIX='):
            results[index]['values'].extend(map(int, line[4:].split()))
    assert 'VECTOR_MATRIX_DONE' in raw.decode('utf-16').splitlines()
    assert len(results) == len(expected)
    for index, pin in enumerate(expected):
        record = results[index]
        values = record.pop('values')
        rgba = b''.join(struct.pack('4B', value >> 16 & 255, value >> 8 & 255,
                                  value & 255, value >> 24 & 255) for value in values)
        assert record['rc'] == 1 and record['dimensions'] == [11, 10] and len(values) == 110
        record['rgba_sha256'] = sha256(rgba).hexdigest()
        assert record['rgba_sha256'] == pin, record
        (output / f'{index}.rgba').write_bytes(rgba)
    report = {'engine_sha256': sha256(engine.read_bytes()).hexdigest(),
              'fixture_zip_sha256': sha256(fixtures.read_bytes()).hexdigest(),
              'python': sys.version, 'os': sys.platform, 'protocol': 'pyemuera.jsonl.2',
              'log_sha256': sha256(raw).hexdigest(), 'cases': results}
    (output / 'result.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
