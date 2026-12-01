import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser(description="Replay the REQ1539 character-save comparison.")
for opt in ("native", "public", "candidate", "lock-dir", "out"):
    parser.add_argument("--" + opt, required=True, type=lambda value: Path(value).resolve(strict=True))
parser.add_argument("--header-only", action="store_true", help="Reuse the archived intact saves and change only their first byte")
args = parser.parse_args()
survey = Path(__file__).resolve().parents[3]
output = args.out
sys.path.insert(0, str(survey / "harness"))
import harness
import native

def sha(data):
    return hashlib.sha256(data).hexdigest()

out = output / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
out.mkdir(parents=True)
name = "req1539_own"
basename = f"chara_{name}.dat"
history = survey / "evidence/charquery-corrupt-original-historical/index.json"
reference = json.loads(history.read_bytes())["cases"]["CHARQUERY_CORRUPT_METHOD_20261116_FIND"]
inputs = {}
for key, rec in reference["inputs"].items():
    if key.startswith("csv/") or key == "emuera.config":
        raw = (survey / rec["path"]).read_bytes()
        assert sha(raw) == rec["sha256"], key
        inputs[key] = raw
exe = args.native.read_bytes()
assert sha(exe) == harness.NATIVE_SHA
public = args.public
candidate = args.candidate
engines = {
    "native": (None, harness.NATIVE_SHA),
    "public": (public, harness.PYZ_SHA),
    "f034": (candidate, "f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5"),
}
for path, pin in engines.values():
    if path is not None:
        assert sha(path.read_bytes()) == pin
result = {"requirement": "REQ1539", "run_id": out.name, "engines": {}}
(out / "save.erb").write_bytes(Path(__file__).with_name("save.erb").read_bytes())
(out / "probe.erb").write_bytes(Path(__file__).with_name("probe.erb").read_bytes())

def run(label, condition, erb_name, files=None, nonce=None):
    path, pin = engines[label]
    game = out / label / condition
    game.mkdir(parents=True)
    resources = dict(inputs)
    resources["ERB/MAIN.ERB"] = (out / erb_name).read_bytes()
    resources.update(files or {})
    for filename, raw in resources.items():
        target = game / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    log_path = game / "emuera.log"
    if path is None:
        image = game / "Emuera1824+v24.exe"
        image.write_bytes(exe)
        harness.check_lock(lock, nonce)
        assert not harness.wait_for_native_absence()
        proc = native.run(image, game, timeout=5)
        assert proc["desktop_closed"] and not proc["input_sent"]
        assert not harness.wait_for_native_absence()
        log = log_path.read_bytes().decode("utf-16") if log_path.is_file() else ""
    else:
        cli = subprocess.run([sys.executable, "-I", "-B", str(path), "."], cwd=game,
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=15)
        (game / "stdout.bin").write_bytes(cli.stdout)
        (game / "stderr.bin").write_bytes(cli.stderr)
        proc = {"exit_code": cli.returncode, "stderr_sha256": sha(cli.stderr),
                "stdout_sha256": sha(cli.stdout)}
        log = cli.stdout.decode("cp932")
    assert all(sha((game / key).read_bytes()) == sha(raw) for key, raw in resources.items())
    markers = [line.lstrip("\ufeff") for line in log.splitlines()
               if line.lstrip("\ufeff").startswith("R1539_")]
    print(label, condition, proc, markers, flush=True)
    return game, {"engine_sha256": pin, "process": proc, "markers": markers,
                  "inputs_sha256": {key: sha(raw) for key, raw in resources.items()},
                  "output_log_sha256": sha(log_path.read_bytes()) if log_path.is_file() else None}

def measure(label, nonce=None):
    result["engines"][label] = evidence = {}
    game, evidence["generate"] = run(label, "generate", "save.erb", nonce=nonce)
    saved, = game.rglob(basename)
    valid = saved.read_bytes()
    assert len(valid) > 8
    location = saved.relative_to(game).as_posix()
    evidence["character_save"] = {"relative_path": location, "bytes": len(valid),
                                    "sha256": sha(valid)}
    _, evidence["intact"] = run(label, "intact", "probe.erb", {location: valid}, nonce)
    corrupted = b"REQ1539 deliberate invalid header\r\n"
    _, evidence["corrupt"] = run(label, "corrupt", "probe.erb", {location: corrupted}, nonce)
    (out / "readback.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

def measure_header_corruption(label, nonce=None):
    baseline = json.loads(Path(__file__).with_name("readback.json").read_bytes())
    original = baseline["engines"][label]
    location = original["character_save"]["relative_path"]
    member = baseline["assets"][label]["intact"][location]
    intact = (survey / member).read_bytes()
    assert sha(intact) == original["character_save"]["sha256"]
    assert intact.startswith(bytes.fromhex("894552410d0a1a0a"))
    damaged = bytes((intact[0] ^ 0xff,)) + intact[1:]
    _, current = run(label, "header-corrupt", "probe.erb", {location: damaged}, nonce)
    assert current["markers"][:2] == original["intact"]["markers"][:2]
    assert current["markers"][2].startswith("R1539_CHECK=4|")
    assert current["markers"][3:] == ["R1539_DONE"]
    result["engines"][label] = {"intact_source": original["character_save"], "header_corrupt": current}
    (out / "header-corruption.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


measure_run = measure_header_corruption if args.header_only else measure
print(out, flush=True)
lock = args.lock_dir
with harness.shared_lock(lock) as nonce:
    measure_run("native", nonce)
for label in ("public", "f034"):
    measure_run(label)
