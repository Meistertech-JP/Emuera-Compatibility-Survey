"""Capture the archived DISPLAYLINES202 input through the real reference Tk GUI."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile


def capture(product, engine, inputs, output):
    sys.path.insert(0, str(product))
    import tkinter as tk
    from tools.reference_gui.client import Client
    from tools.reference_gui.wire import Pipe, engine_command

    output.mkdir()
    os.environ['PYEMUERA_CONFIG_HOME'] = str(output / 'settings')
    game = output / 'game'
    game.mkdir()
    (game / 'CSV').mkdir()
    (game / 'ERB').mkdir()
    with ZipFile(inputs) as fixture:
        assert fixture.testzip() is None
        for name in ('ERB/SEARCHBOUND01.ERB', 'emuera.config'):
            (game / name).write_bytes(fixture.read(name))
        native = fixture.read('native.bin').decode('utf-16').replace('\r\n', '\n').split('\n')
    config = (game / 'emuera.config').read_bytes().decode('cp932')
    assert 'ウィンドウ幅:760' in config and 'フォントサイズ:18' in config

    root = tk.Tk()
    root.withdraw()
    if sys.platform == 'win32':
        root.attributes('-disabled', True)
    x = root.winfo_screenwidth() + 200
    path = game / '.pyemuera/logs/emuera.log'
    display_width = 757
    log = None
    with (output / 'wire.jsonl').open('xb') as trace:
        pipe = Pipe(engine_command(engine) + [str(game), '--jsonl-api', '--jsonl-version', '2'], trace)
        try:
            client = Client(root, pipe, engine=engine)
            # Native uses the configured 760px window, minus the 3px TEXTRENDERER margin.
            root.geometry(f'{display_width + client.canvas_scroll.winfo_reqwidth()}x720+{x}+10')
            root.deiconify()
            deadline = time.monotonic() + 25
            while time.monotonic() < deadline:
                root.update()
                if path.exists() and client.status.get() == 'error':
                    log = path.read_bytes()
                    break
                time.sleep(0.008)
            if log is None:
                raise RuntimeError(f'No original log and terminal diagnostic: {client.status.get()}')
            viewport = client.host.viewport()
            tk_font = client.host.font({'family': 'ＭＳ ゴシック', 'size_px': 18})
            assert root.winfo_viewable() and viewport['width'] == display_width
            result = {
                'engine_sha256': sha256(engine.read_bytes()).hexdigest(), 'python': sys.version,
                'window_system': root.tk.call('tk', 'windowingsystem'),
                'tk': root.tk.call('info', 'patchlevel'), 'font': tk_font.actual('family'),
                'font_measures': {value: tk_font.measure(value) for value in ('-', 'a', 'ab', 'x1/2', 'x{ZZ202H(1)}')},
                'dpi': viewport['dpi'], 'viewport_width': viewport['width'],
                'log_sha256': sha256(log).hexdigest(), 'cases': {},
            }
            actual = log.decode('utf-16').replace('\r\n', '\n').split('\n')
            for number in (13, 14, 15, 17, 18):
                marker = f'C202_{number:02d}'
                a, b = ([part[part.index(marker + '_BEGIN'):part.index(marker + '_END') + 1]]
                        for part in (native, actual))
                expected, observed = a[0], b[0]
                result['cases'][marker] = {'native': expected, 'actual': observed, 'matched': expected == observed}
            (output / 'outputlog.bin').write_bytes(log)
            ended = [row['message'] for row in map(json.loads, (output / 'wire.jsonl').read_bytes().splitlines())
                     if row['message'].get('event') == 'session.ended']
            assert len(ended) == 1 and ended[0]['error']['file'] == 'ERB/SEARCHBOUND01.ERB'
            assert ended[0]['error']['line'] == 300 and 'DRAWLINE' in ended[0]['error']['diagnostic_message']
            (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        finally:
            pipe.close()
            root.destroy()
    return result


if __name__ == '__main__':
    result = capture(*(Path(arg).resolve() for arg in sys.argv[1:]))
    print(json.dumps({key: value['matched'] for key, value in result['cases'].items()}))
