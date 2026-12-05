"""Run the preserved TIFF ERB fixture through the published JSONL v2 engine."""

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

    expected = (
        '8119780d0ee1cad92109572b331b004b7435f6bea5269021e0c30c416d66987c',
        'eb0c80744bc63cb45d0ea09992dcf6c5be7481d6794d2a95c646542ae494026c',
    )
    results = {}
    for line in raw.decode('utf-16').splitlines():
        if line.startswith('TIFF_BEGIN='):
            index = int(line.split('=')[1])
            results[index] = {'values': []}
        elif line.startswith('TIFF='):
            results[index]['rc'] = int(line.split(' RC=')[1])
        elif line.startswith('DIMS='):
            results[index]['dimensions'] = list(map(int, line[5:].split(',')))
        elif line.startswith('PIX='):
            results[index]['values'].extend(map(int, line[4:].split()))
    assert 'TIFF_MATRIX_DONE' in raw.decode('utf-16').splitlines()
    assert len(results) == len(expected)
    for index, pin in enumerate(expected):
        record = results[index]
        values = record.pop('values')
        rgba = b''.join(struct.pack('4B', value >> 16 & 255, value >> 8 & 255,
                                  value & 255, value >> 24 & 255) for value in values)
        assert record['rc'] == 1 and record['dimensions'] == [16, 16] and len(values) == 256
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
