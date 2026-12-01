import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser(description="Replay the STRLENSU ASCII-space comparison.")
for option in ('native', 'public', 'candidate', 'lock-dir', 'out'):
    parser.add_argument('--'+option, required=True, type=lambda path: Path(path).resolve(strict=True))
args = parser.parse_args()
root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'harness'))
import harness
import native

out = args.out / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True)
source = Path(__file__).with_name('probe.erb').read_bytes()
config = (root/'harness/fixtures/emuera.config').read_bytes()
assert sha256(config).hexdigest() == harness.CONFIG_SHA
exe = args.native.read_bytes()
assert sha256(exe).hexdigest() == harness.NATIVE_SHA
report = {'run_id':out.name, 'requirements':['REQ1759','REQ2534'],
          'fixture_sha256':sha256(source).hexdigest(),'config_sha256':harness.CONFIG_SHA,'engines':{}}
(out/'probe.erb').write_bytes(source)

def prepare(engine):
    base = out / engine
    (base/'ERB').mkdir(parents=True)
    (base/'CSV').mkdir()
    (base/'ERB/MAIN.ERB').write_bytes(source)
    (base/'emuera.config').write_bytes(config)
    return base

def save_receipt(engine, pin, base, path, codec, process):
    raw = path.read_bytes()
    markers = [s for s in raw.decode(codec).splitlines() if s.startswith('SPACE_')]
    report['engines'][engine] = {'engine_sha256':pin,'output':path.relative_to(out).as_posix(),
                                'encoding':codec,'output_sha256':sha256(raw).hexdigest(),
                                'process':process,'markers':markers}
    (out/'readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    assert (base/'ERB/MAIN.ERB').read_bytes() == source
    assert (base/'emuera.config').read_bytes() == config
    print(engine, markers, flush=True)

print(out,flush=True)
cwd = prepare('native')
image = cwd/'Emuera1824+v24.exe'
image.write_bytes(exe)
lock = args.lock_dir
with harness.shared_lock(lock) as token:
    assert not harness.wait_for_native_absence()
    harness.check_lock(lock, token)
    receipt=native.run(image,cwd,timeout=5)
    assert receipt['desktop_closed'] and not receipt['input_sent']
    assert not harness.wait_for_native_absence()
save_receipt('native',harness.NATIVE_SHA,cwd,cwd/'emuera.log','utf-16',receipt)
for engine, path, pin in [
    ('public',args.public,harness.PYZ_SHA),
    ('f034',args.candidate,
     'f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5'),
]:
    assert sha256(path.read_bytes()).hexdigest()==pin
    cwd=prepare(engine)
    run=subprocess.run([sys.executable,'-I','-B',str(path),'.'],cwd=cwd,
                       stdin=subprocess.DEVNULL,capture_output=True,timeout=20)
    (cwd/'stdout.bin').write_bytes(run.stdout)
    (cwd/'stderr.bin').write_bytes(run.stderr)
    save_receipt(engine,pin,cwd,cwd/'stdout.bin','cp932',
                 {'exit_code':run.returncode,'stderr_sha256':sha256(run.stderr).hexdigest()})
