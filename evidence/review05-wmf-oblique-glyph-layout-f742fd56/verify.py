"""Read Native glyph positions and compare them with the fixed PyEmuera build."""
import argparse
from contextlib import ExitStack
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
from math import floor
from pathlib import Path
from struct import pack, unpack_from
import sys
from unittest.mock import patch
from zipfile import ZipFile


ENGINE = '15eca211905795ea83ad9b5cbb8303e1ded576e5d428d9fb68b5cb41b92fd3e3'
HERE = Path(__file__).resolve().parent
P = c.c_void_p
CALLBACK = c.WINFUNCTYPE(c.c_int, c.c_int, c.c_uint, c.c_uint, P, P)
gdi = c.WinDLL('gdi32', use_last_error=True)


def bind(symbol, result, *arguments):
    function = getattr(gdi, symbol)
    function.argtypes = arguments
    function.restype = result
    return function


class Transform(c.Structure):
    _fields_ = [(n, c.c_float) for n in ('a', 'b', 'c', 'd', 'x', 'y')]


create_dc = bind('CreateCompatibleDC', P, P)
delete_dc = bind('DeleteDC', w.BOOL, P)
select = bind('SelectObject', P, P, P)
delete = bind('DeleteObject', w.BOOL, P)
create_dib = bind('CreateDIBSection', P, P, P, c.c_uint, P, P, c.c_uint)
save = bind('SaveDC', c.c_int, P)
restore = bind('RestoreDC', w.BOOL, P, c.c_int)
begin = bind('BeginPath', w.BOOL, P)
end = bind('EndPath', w.BOOL, P)
abort = bind('AbortPath', w.BOOL, P)
get_path = bind('GetPath', c.c_int, P, P, P, c.c_int)
get_transform = bind('GetTransform', w.BOOL, P, c.c_uint, P)
set_transform = bind('SetWorldTransform', w.BOOL, P, P)
logical_to_device = bind('LPtoDP', w.BOOL, P, P, c.c_int)
set_mapping = bind('SetMapMode', c.c_int, P, c.c_int)
set_graphics_mode = bind('SetGraphicsMode', c.c_int, P, c.c_int)
set_window = bind('SetWindowOrgEx', w.BOOL, P, c.c_int, c.c_int, P)
set_viewport = bind('SetViewportOrgEx', w.BOOL, P, c.c_int, c.c_int, P)
get_font = bind('GetTextFaceW', c.c_int, P, c.c_int, P)


def trace(path, dimensions):
    from pyemuera.raster_windows import Rect, library, status
    api = library()
    api.GdipCreateMetafileFromFile.argtypes = [c.c_wchar_p, P]
    api.GdipEnumerateMetafileDestRectI.argtypes = [P, P, P, CALLBACK, P, P]
    api.GdipPlayMetafileRecord.argtypes = [P, c.c_int, c.c_uint, c.c_uint, P]
    api.GdipCreateFromHDC.argtypes = [P, P]
    width, height = dimensions
    traces, failures = [], []
    with ExitStack() as stack:
        source = P()
        status(api.GdipCreateMetafileFromFile(str(path), c.byref(source)))
        stack.callback(api.GdipDisposeImage, source)
        dc = create_dc(None)
        assert dc
        stack.callback(delete_dc, dc)
        size = (width+24)*(height+24)*4
        info = c.create_string_buffer(pack('<IiiHHIIiiII', 40, width+24, -height-24, 1, 32, 0, size, 0, 0, 0, 0))
        bits = P()
        dib = create_dib(dc, info, 0, c.byref(bits), None, 0)
        assert dib and bits
        stack.callback(delete, dib)
        old = select(dc, dib)
        assert old
        stack.callback(select, dc, old)
        graphics = P()
        status(api.GdipCreateFromHDC(dc, c.byref(graphics)))
        stack.callback(api.GdipDeleteGraphics, graphics)

        @CALLBACK
        def play(kind, flags, length, record, context):
            try:
                if kind != 84:
                    status(api.GdipPlayMetafileRecord(source, kind, flags, length, record))
                    return 1
                matrix = (c.c_float * 6)()
                name = c.create_unicode_buffer(80)
                assert get_transform(dc, 0x203, matrix) and get_font(dc, len(name), name)
                assert name.value == 'Arial', name.value
                reference = w.POINT(*unpack_from('<ii', c.string_at(record, length), 28))
                assert logical_to_device(dc, c.byref(reference), 1)
                saved = save(dc)
                assert saved
                try:
                    assert begin(dc)
                    status(api.GdipPlayMetafileRecord(source, kind, flags, length, record))
                    assert end(dc)
                    count = get_path(dc, None, None, 0)
                    assert 0 < count < 4096
                    points, types = (w.POINT * count)(), (c.c_ubyte * count)()
                    assert set_mapping(dc, 1) and set_graphics_mode(dc, 2)
                    assert set_window(dc, 0, 0, None) and set_viewport(dc, 0, 0, None)
                    assert set_transform(dc, c.byref(Transform(1/16, 0, 0, 1/16, 0, 0)))
                    assert get_path(dc, points, types, count) == count
                    traces.append((list(matrix), (reference.x-12, reference.y-12),
                                   [(p.x, p.y, kind) for p,kind in zip(points,types,strict=True)]))
                finally:
                    abort(dc)
                    assert restore(dc, saved)
                return 1
            except Exception as exc:
                failures.append(exc)
                return 0

        result = api.GdipEnumerateMetafileDestRectI(graphics, source, c.byref(Rect(12,12,width,height)), play, None, None)
        if failures:
            raise failures[0]
        status(result)
    assert len(traces) == 1
    return traces[0]


def product_text(raw, device_masks=None):
    from pyemuera import image_metafile, metafile_text
    load = metafile_text._load_font
    paint = metafile_text._paint
    by_mask, positions = {}, []

    class Font:
        def __init__(self, font):
            self.font = font

        def __getattr__(self, name):
            return getattr(self.font, name)

        def glyph(self, character):
            glyph = self.font.glyph(character)
            by_mask[id(glyph.coverage)] = (character, glyph)
            return glyph

    def record(canvas, color, origin, _size, axes, coverage=None, *, aliased=False):
        character, glyph = by_mask[id(coverage)]
        xx, xy, yx, yy = axes
        x = origin[0] - xx*glyph.left + xy*glyph.top
        y = origin[1] - yx*glyph.left + yy*glyph.top
        positions.append((character, floor(x+.5), floor(y+.5)))
        if device_masks is not None:
            anchor, size, mask = device_masks[character]
            paint(canvas, color, (x-anchor[0], y-anchor[1]), size, (1,0,0,1), mask, aliased=aliased)

    with patch.object(metafile_text, '_load_font', lambda *a, **k: Font(load(*a, **k))), \
         patch.object(metafile_text, '_paint', record):
        bitmap = image_metafile.decode_metafile(raw)
    return positions, bitmap


def compare(spec, directory):
    from pyemuera.raster_windows import decode
    results = []
    for case in spec['cases']:
        name, dimensions = case['id'], case['dimensions']
        original = (directory/f'{name}.wmf').read_bytes()
        native = decode(original, canvas=True)
        assert [native.width, native.height] == dimensions
        assert sha256(native.bytes_rgba()).hexdigest() == case['native_rgba_sha256']
        composed = bytearray(native.width * native.height * 4)
        rows = []
        positions, _ = product_text(original)
        device_masks = {}
        assert [ch for ch,_,_ in positions] == ['A', 'B']
        for character, x, y in positions:
            stem = f'{name}-{character}'
            before, _, actual = trace(directory/f'{stem}-split.emf', dimensions)
            center_path = directory/f'{stem}-center.emf'
            after, center, control = trace(center_path, dimensions)
            assert before == after and len(actual) == len(control)
            transform = {(u-a,v-b) for (u,v,_),(a,b,_) in zip(actual,control,strict=True)}
            assert [k for _,_,k in actual] == [k for _,_,k in control]
            assert transform == {((x-center[0])*16,(y-center[1])*16)}, (stem, transform)
            dx, dy = next(iter(transform))
            raster = decode(center_path.read_bytes(), canvas=True).bytes_rgba()
            device_masks[character] = (center,dimensions,raster[3::4])
            for index in range(native.width*native.height):
                rgba = raster[index*4:index*4+4]
                if rgba[3]:
                    col, row = index%native.width + x-center[0], index//native.width + y-center[1]
                    assert 0 <= col < native.width and 0 <= row < native.height
                    target = (row*native.width+col)*4
                    composed[target:target+4] = rgba
            rows.append({'character':character, 'native_baseline':[center[0]+dx//16,center[1]+dy//16],
                         'portable_baseline':[x,y], 'outline_points':len(actual)})
        assert composed == native.bytes_rgba(), name
        _, retested = product_text(original, device_masks)
        mask_delta = sum(a != b for a,b in zip(iter_pixels(retested.bytes_rgba()),iter_pixels(native.bytes_rgba()),strict=True))
        if name in ('04', '16'):
            assert mask_delta == 0, (name, mask_delta)
        results.append({'id': name, 'dimensions':dimensions, 'glyph_positions':rows,
                        'composed_rgba_sha256':sha256(composed).hexdigest(),
                        'pixels_different_with_native_masks_at_unchanged_subpixel_positions':mask_delta})
    return results


def iter_pixels(data):
    return (data[n:n+4] for n in range(0,len(data),4))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('engine', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    assert sha256(args.engine.read_bytes()).hexdigest() == ENGINE
    sys.path.insert(0, str(args.engine.resolve()))
    args.output.mkdir()
    directory = args.output.resolve()
    spec = json.loads((HERE/'inputs.json').read_bytes())
    with ZipFile(HERE/'inputs.zip') as archive:
        assert set(archive.namelist()) == set(spec['members'])
        for name, pin in spec['members'].items():
            assert Path(name).name == name
            raw = archive.read(name)
            assert sha256(raw).hexdigest() == pin
            (directory/name).write_bytes(raw)
    output = {'engine_sha256':ENGINE, 'interpreter':sys.implementation.name,
              'python':sys.version, 'platform':sys.platform, 'cases':compare(spec,directory)}
    (directory/'result.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(f"{len(output['cases'])} frames: glyph positions and composed RGBA match")


if __name__ == '__main__':
    main()
