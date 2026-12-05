"""Observe metafile pixels from ERB and a mapped Tk client using a frozen pyz."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from struct import iter_unpack
import sys
import tempfile
import time
import unittest
from zipfile import ZipFile


def decode_results(log, names):
    results = {}
    done = False
    for line in log.decode('utf-16').splitlines():
        if match := re.fullmatch(r'VECTOR=(\d+) RC=(-?\d+)', line):
            row = {'rc': int(match[2]), 'argb': []}
            results[names[int(match[1])]] = row
        elif match := re.fullmatch(r'DIMS=(\d+),(\d+)', line):
            row['size'] = [int(match[1]), int(match[2])]
        elif line.startswith('PIX='):
            row['argb'].extend(int(value) & 0xffffffff for value in line[4:].split())
        elif line == 'VECTOR_MATRIX_DONE':
            done = True
    assert list(results) == names and done
    for row in results.values():
        assert row['rc'] == 1 and len(row['argb']) == row['size'][0] * row['size'][1], row['rc']
    return results


def structural_checks(results):
    checks = {}
    for name, row in results.items():
        width, height = row['size']
        values = row['argb']
        if 'opaque-box' in name:
            expected = [0xff2030c0 if 2 <= x < 18 and 4 <= y < 13 else 0
                        for y in range(height) for x in range(width)]
            checks[name] = {'explicit_opaque_rect': values == expected}
        elif 'color-clip' in name:
            x0, x1 = (14, 20) if name.endswith('.emf') else (12, 19)
            blue = {(i % width, i // width) for i, color in enumerate(values) if color == 0xff0000ff}
            before_box = [(0, 0), (5, 0), (6, 0)] if name.endswith('.emf') else [(0, 26), (11, 33), (12, 26)]
            geom = [values[y * width + x] for x, y in before_box]
            checks[name] = {'all_named_colors_present': {0xffff0000, 0xff0000ff, 0xff00a000} <= set(values),
                            'overlay_confined_to_rect': bool(blue) and all(x0 <= x < x1 and 4 <= y < 20 for x, y in blue),
                            'later_vector_geometry': geom == [0xff000000, 0xff000000, 0]}
        elif 'rotation' in name:
            points = [(i % width, i // width) for i, color in enumerate(values) if color == 0xffff0000]
            checks[name] = {'rotated_up_and_left': bool(points) and min(y for _, y in points) <= 16
                            and max(y for _, y in points) < 28 and min(x for x, _ in points) < 25}
        elif 'japanese' in name:
            points = [i for i, color in enumerate(values) if color == 0xff406000]
            checks[name] = {'distinct_ink_in_all_three_cells': all(any(lo <= i % width <= hi for i in points)
                                                                   for lo, hi in ((3, 16), (17, 30), (31, 44)))}
        elif name == 'setbkmode-transparent.wmf':
            checks[name] = {'glyph_without_white_cell': any(values) and 0xffffffff not in values and 0 in values}
        else:
            checks[name] = {'opaque_cell_and_glyph': any(pixel not in (0, 0xffffffff) for pixel in values)
                            and 0xffffffff in values and 0 in values}
    return checks


def erbs(graphics):
    from test_jsonl_v2_process import Peer

    case = unittest.TestCase()
    try:
        host = Peer(case, graphics, width=1280)
        for file in (graphics / 'RESOURCES').iterdir():
            dest = host.game / 'RESOURCES' / file.name
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(file.read_bytes())
        (host.game / 'emuera.config').write_bytes((graphics / 'emuera.config').read_bytes())
        assert host.attach()['ok']
        event = host.until(lambda message: message.get('event') in ('diagnostic', 'session.ended'))
        if event['event'] == 'diagnostic':
            raise RuntimeError({k: event[k] for k in ('code', 'message', 'file', 'line') if k in event})
        host.proc.stdin.close()
        assert host.proc.wait(timeout=10) == 0
        return (host.game / '.pyemuera/logs/emuera.log').read_bytes()
    finally:
        assert case.doCleanups()


def visual(engine, game, names, expected):
    import tkinter as tk
    from tools.reference_gui.client import Client
    from tools.reference_gui.wire import Pipe, engine_command

    source = ['@SYSTEM_TITLE']
    for index, name in enumerate(names, 7):
        source.extend([f'A=GCREATEFROMFILE({index},"{name}")', f'PRINTFORML LOAD={index}:{{A}}',
                       f'A=SPRITECREATE("fixture{index}",{index})',
                       f'HTML_PRINT "<img src=\'fixture{index}\'>"', 'PRINTL'])
    source.extend(['INPUT', 'PRINTFORML OBSERVED={RESULT}', 'INPUT', 'QUIT'])
    (game / 'ERB/TITLE.ERB').write_text('\n'.join(source) + '\n', encoding='utf-8-sig')
    root = tk.Tk()
    root.geometry('840x700')
    pipe = Pipe(engine_command(engine) + [str(game), '--jsonl-api', '--jsonl-version', '2'])
    app = Client(root, pipe)

    def wait(predicate):
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            root.update()
            if app.runtime_failed or app.status.get().startswith('Runtime error'):
                raise RuntimeError(app.status.get())
            if predicate():
                return
            time.sleep(.01)
        raise TimeoutError('Tk text image and input checkpoint')

    images = {}
    try:
        def displayed():
            if not (root.winfo_ismapped() and app.input and app.pictures and not app.frames):
                return False
            for index, name in enumerate(names, 7):
                image = next((pair for key, pair in app.pictures.raw.items() if key[0] == f'g:{index}'), None)
                if image:
                    meta, pixels = image
                    assert [meta['width'], meta['height']] == expected[name]['size']
                    rgba = [(a << 24) | (r << 16) | (g << 8) | b for r, g, b, a in iter_unpack('4B', pixels)]
                    assert rgba == expected[name]['argb'], name
                    images[name] = sha256(pixels).hexdigest()
            return len(images) == len(names)

        wait(displayed)
        count = sum(app.canvas.type(item) == 'image' for item in app.canvas.find_all())
        assert count >= len(names), count
        previous = app.input['input_id']
        app.submit(value={'type': 'integer', 'value': '23'})
        wait(lambda: app.input and app.input['input_id'] != previous and not app.frames
             and 'OBSERVED=23' in {node.get('text') for node in app.nodes.values()})
        app.request('shutdown')
        wait(lambda: pipe.proc.poll() is not None)
        assert pipe.proc.returncode == 0
        return {'window_mapped': True, 'image_nodes': count, 'asset_sha256': images,
                'input_returned': 23, 'window_system': root.tk.call('tk', 'windowingsystem'),
                'tcl_patchlevel': root.tk.call('info', 'patchlevel')}
    finally:
        pipe.close()
        root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('engine', type=Path)
    parser.add_argument('fixture', type=Path)
    parser.add_argument('conditions', type=Path)
    parser.add_argument('native', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--gui', action='store_true')
    parser.add_argument('--native-only', action='store_true')
    args = parser.parse_args()
    sys.path[:0] = [str(args.engine.resolve()), str(args.source.resolve()), str(args.source.resolve() / 'tests')]
    os.environ['PYEMUERA_TEST_PYZ'] = str(args.engine.resolve())
    from pyemuera.graphics_file import _copy_png_for_native, decode_portable, read_bitmap

    args.output.mkdir()
    names = json.loads(args.conditions.read_bytes())
    native = json.loads(args.native.read_bytes())['cases']
    with tempfile.TemporaryDirectory(dir=args.output) as temp:
        graphics = Path(temp).resolve()
        with ZipFile(args.fixture) as z:
            for name in z.namelist():
                assert name in {'CSV/GameBase.csv', 'ERB/TITLE.ERB', 'emuera.config',
                                *(f'RESOURCES/{n}' for n in names)}
            z.extractall(graphics)
        log = erbs(graphics)
        (args.output / 'outputlog.bin').write_bytes(log)
        results = decode_results(log, names)
        for name, row in results.items():
            original = native[name]
            assert row['rc'] == original['rc'] and row['size'] == original['size'], name
            raw = (graphics / 'RESOURCES' / name).read_bytes()
            assert sha256(raw).hexdigest() == original['file_sha256'], name
            counts = Counter(pixel >> 24 for pixel in row['argb'])
            row['alpha_counts'] = dict(counts)
            row['native_differing_pixels'] = sum(p != (q & 0xffffffff) for p, q in zip(row['argb'], original['argb']))
            if not args.native_only:
                portable = decode_portable(raw)
                assert [portable.width, portable.height] == row['size'], name
                row['portable_import_argb'] = [((a << 24) | (r << 16) | (g << 8) | b)
                                               for r, g, b, a in iter_unpack('4B', _copy_png_for_native(portable).bytes_rgba())]
            imported = read_bitmap(graphics / 'RESOURCES' / name, extended=True)
            assert row['argb'] == [imported.color(x, y) for y in range(imported.height)
                                   for x in range(imported.width)], name
        report = {'engine_sha256': sha256(args.engine.read_bytes()).hexdigest(), 'os': sys.platform,
                  'python': sys.version, 'result': results, 'structural_checks': structural_checks(results)}
        (args.output / 'observed.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
        assert all(all(row.values()) for row in report['structural_checks'].values()), report['structural_checks']
        if args.gui:
            result = visual(args.engine.resolve(), graphics, names, results)
            (args.output / 'gui.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())


if __name__ == '__main__':
    main()
