"""Run ERB and inspect a mapped Tk client using the product source ZIP."""
from hashlib import sha256
from struct import iter_unpack
import time
import unittest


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


def visual(engine, game, names, expected, read_photos):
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
        samples = read_photos(app, names, expected)
        previous = app.input['input_id']
        app.submit(value={'type': 'integer', 'value': '23'})
        wait(lambda: app.input and app.input['input_id'] != previous and not app.frames
             and 'OBSERVED=23' in {node.get('text') for node in app.nodes.values()})
        app.request('shutdown')
        wait(lambda: pipe.proc.poll() is not None)
        assert pipe.proc.returncode == 0
        return {'window_mapped': True, 'image_nodes': count, 'asset_sha256': images, 'tk_pixels': samples,
                'input_returned': 23, 'window_system': root.tk.call('tk', 'windowingsystem'),
                'tcl_patchlevel': root.tk.call('info', 'patchlevel')}
    finally:
        pipe.close()
        root.destroy()
