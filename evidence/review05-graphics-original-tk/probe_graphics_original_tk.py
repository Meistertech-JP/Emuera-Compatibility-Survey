"""Run original case-scoped graphics fixtures in the reference Tk host."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def capture(game, engine, engine_sha):
    import tkinter as tk
    from tools.reference_gui.client import Client
    from tools.reference_gui.wire import Pipe, engine_command

    root = tk.Tk()
    root.withdraw()
    if sys.platform == 'win32':
        root.attributes('-disabled', True)
    trace = BytesIO()
    pipe = None
    try:
        pipe = Pipe(engine_command(engine) + [str(game), '--jsonl-api', '--jsonl-version', '2'], trace)
        client = Client(root, pipe, engine=engine)
        screen_edge = root.winfo_screenwidth() + 200
        root.geometry(f'{757 + client.canvas_scroll.winfo_reqwidth()}x720+{screen_edge}+10')
        root.deiconify()
        deadline = time.monotonic() + 12
        records = []
        previous = 0
        ended = None
        while time.monotonic() < deadline:
            root.update()
            with pipe.trace_lock:
                raw = trace.getvalue()
            for encoded in raw[previous:].splitlines():
                record = json.loads(encoded)['message']
                if record.get('event') == 'session.ended':
                    ended = record
            previous = len(raw)
            if ended is not None:
                break
            if client.input:
                raise RuntimeError(f'Unexpected input request: {client.input.get("kind")}')
            time.sleep(.005)
        records.extend(json.loads(line)['message'] for line in raw.splitlines())
        log_path = game / '.pyemuera/logs/emuera.log'
        log = log_path.read_bytes() if log_path.exists() else b''
        facts = dict(engine_sha256=engine_sha, window_system=root.tk.call('tk','windowingsystem'),
                     viewable=bool(root.winfo_viewable()), viewport=client.host.viewport(),
                     ended=ended, timed_out=ended is None,
                     frame_count=sum(x.get('event')=='frame.present' for x in records),
                     log_sha256=sha256(log).hexdigest())
        return facts, raw, log
    finally:
        if pipe is not None:
            pipe.close()
        root.destroy()


def worker(product, engine, game, result):
    sys.path.insert(0, str(product))
    os.environ['PYEMUERA_CONFIG_HOME'] = str(game.parent/'settings')
    facts, wire, log = capture(game, engine, sha256(engine.read_bytes()).hexdigest())
    (game.parent/'wire.jsonl').write_bytes(wire)
    (game.parent/'outputlog.bin').write_bytes(log)
    result.write_text(json.dumps(facts, ensure_ascii=False), encoding='utf-8')


def main(product, engine, fixtures_path, output):
    engine_sha = sha256(engine.read_bytes()).hexdigest()
    output.mkdir()
    receipts = {}
    with ZipFile(fixtures_path) as fixtures, ZipFile(output/'raw.zip','x') as evidence:
        plan = json.loads(fixtures.read('index.json'))
        assert engine_sha == plan['engine_sha256']
        for case, src in sorted(plan['cases'].items()):
            game = output / 'fixtures' / case / 'game'
            (game/'CSV').mkdir(parents=True)
            (game/'ERB').mkdir()
            for name, info in src.items():
                target = game / name
                assert target.resolve().is_relative_to(game)
                content = fixtures.read(info['member'])
                assert sha256(content).hexdigest() == info['sha256']
                target.write_bytes(content)
            result = game.parent/'result.json'
            run = subprocess.run([sys.executable, '-B', __file__, '--case', str(product), str(engine),
                                  str(game), str(result)], capture_output=True, timeout=22)
            if run.returncode or not result.is_file():
                receipts[case] = dict(worker_returncode=run.returncode)
                evidence.writestr(ZipInfo(f'{case}/worker-stderr.txt'),run.stderr,compress_type=ZIP_DEFLATED)
                continue
            receipts[case] = json.loads(result.read_bytes())
            for name in ('wire.jsonl','outputlog.bin'):
                evidence.writestr(ZipInfo(f'{case}/{name}'),(game.parent/name).read_bytes(),compress_type=ZIP_DEFLATED)
    (output/'report.json').write_text(json.dumps(receipts,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'cases':len(receipts),'ended':sum(bool(x.get('ended')) for x in receipts.values()),
                      'available_logs':sum(x.get('log_sha256',sha256(b'').hexdigest())!=sha256(b'').hexdigest() for x in receipts.values())}))


if __name__=='__main__':
    if sys.argv[1]=='--case':
        worker(*(Path(arg).resolve() for arg in sys.argv[2:]))
    else:
        main(*(Path(arg).resolve() for arg in sys.argv[1:]))
