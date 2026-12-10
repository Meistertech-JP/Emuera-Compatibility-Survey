"""Compare Emuera's ERB readback, the visible Tk images, and optional GDI+ controls."""
import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
PIN = 'ddd26405d09404313fde42609b26e1d9477763cd5b41e73a6a7be99aa7cd93ea'
NATIVE_LOG = '0f58447438f2048a3d145a7cdc8b2c1ea940ec83534948358f0c077d286876df'
IDS = ('1829', '1830', '1831')


def write(path, data):
    path.write_text(json.dumps(data, indent=2)+'\n', encoding='utf-8')


def read_native(raw):
    values = {}
    for line in raw.decode('utf-16').splitlines():
        if match := re.fullmatch(r'VECTOR=(\d+) RC=1', line):
            key = 'poly-' + match[1] + '.emf'
            assert key not in values
            values[key] = {'rc': 1, 'argb': []}
        elif line.startswith('DIMS='):
            values[key]['size'] = list(map(int, line[5:].split(',')))
        elif line.startswith('PIX='):
            values[key]['argb'].extend(int(pixel) & 0xffffffff for pixel in line[4:].split())
    assert list(values) == ['poly-' + i + '.emf' for i in IDS]
    assert all(v['size'] == [32,31] and len(v['argb']) == 992 for v in values.values())
    return values


def corpus_results(path):
    from pyemuera.graphics_file import decode_portable
    counts = {}
    seen = set()
    with ZipFile(path) as archive, archive.open('conditions.jsonl') as stream:
        for line in stream:
            row = json.loads(line)
            key = row['group'], row['id']
            assert key not in seen
            seen.add(key)
            raw = base64.b64decode(row['emf_base64'], validate=True)
            assert sha256(raw).hexdigest() == row['fixture_sha256']
            canvas = decode_portable(raw)
            assert (canvas.width, canvas.height) == (row['width'], row['height'])
            group = counts.setdefault(row['group'], {'conditions': 0, 'pixels': 0, 'different': []})
            group['conditions'] += 1
            group['pixels'] += canvas.width * canvas.height
            if sha256(canvas.bytes_rgba()).hexdigest() != row['gdiplus_rgba_sha256']:
                group['different'].append(row['id'])
    assert len(seen) == 8197
    return counts


def read_photos(app, names, expected):
    mounted = {app.canvas.itemcget(item, 'image') for item in app.canvas.find_all()
               if app.canvas.type(item) == 'image' and app.canvas.itemcget(item, 'state') != 'hidden'}
    output = {}
    for index, name in enumerate(names, 7):
        images = [photo for (asset, crop, width, height), photo in app.pictures.images.items()
                  if asset[0] == f'g:{index}' and str(photo) in mounted]
        assert len(images) == 1, (name, list(app.pictures.images), mounted)
        photo = images[0]
        width, height = photo.width(), photo.height()
        source_w, source_h = expected[name]['size']
        rgba = bytearray()
        for y in range(height):
            for x in range(width):
                rgb = photo.get(x,y)
                if isinstance(rgb, str):
                    rgb = tuple(map(int, rgb.split()))
                color = bytes((*rgb, 0 if photo.transparency_get(x,y) else 255))
                argb = expected[name]['argb'][(y*source_h//height)*source_w + x*source_w//width]
                assert color == bytes(((argb>>16)&255, (argb>>8)&255, argb&255, argb>>24)), (name,x,y)
                rgba.extend(color)
        output[name] = {'size':[width,height], 'pixels':width*height, 'rgba_sha256':sha256(rgba).hexdigest()}
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('engine', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--controls', action='store_true')
    args = parser.parse_args()
    engine, source = args.engine.resolve(), args.source.resolve()
    assert sha256(engine.read_bytes()).hexdigest() == PIN
    sys.path[:0] = [str(engine), str(source), str(source/'tests'), str(HERE)]
    from tk_probe import erbs, visual
    from pyemuera.graphics_file import decode_portable
    os.environ['PYEMUERA_TEST_PYZ'] = str(engine)
    result = args.output.resolve()
    result.mkdir()
    standalone_log = HERE/'native-outputlog.bin'
    if standalone_log.is_file():
        oracle = standalone_log.read_bytes()
    else:
        with ZipFile(HERE/'readbacks.zip') as archive:
            oracle = archive.read('native/outputlog.bin')
    assert sha256(oracle).hexdigest() == NATIVE_LOG
    expected = read_native(oracle)
    with TemporaryDirectory(dir=result) as temp, ZipFile(HERE/'fixture.zip') as fixture:
        game = Path(temp)
        assert set(fixture.namelist()) == {'CSV/GameBase.csv', 'ERB/TITLE.ERB', 'emuera.config',
                                            *('RESOURCES/'+name for name in expected)}
        fixture.extractall(game)
        observed = erbs(game)
        (result/'outputlog.bin').write_bytes(observed)
        assert observed == oracle
        for name, row in expected.items():
            canvas = decode_portable(fixture.read('RESOURCES/'+name))
            assert (canvas.width,canvas.height) == tuple(row['size'])
            assert [canvas.color(x,y) for y in range(canvas.height) for x in range(canvas.width)] == row['argb']
        gui = visual(engine, game, list(expected), expected, read_photos)
    report = {'engine_sha256': PIN, 'python': sys.version, 'host': sys.platform,
              'implementation': platform.python_implementation(), 'native_match': True,
              'outputlog_sha256': sha256(observed).hexdigest(), 'result': expected, 'gui': gui}
    if args.controls:
        report['gdi_controls'] = corpus_results(HERE/'controls.zip')
    write(result/'observed.json', report)
    assert all(not item['different'] for item in report.get('gdi_controls', {}).values())
    print(report['host'],report['implementation'],gui,flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        if len(sys.argv) >= 4 and Path(sys.argv[3]).is_dir():
            (Path(sys.argv[3])/'failure.log').write_text(traceback.format_exc(), encoding='utf-8')
        raise
