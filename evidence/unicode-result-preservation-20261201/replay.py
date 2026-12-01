"""Probe RESULT and RESULTS around the four saved Unicode extraction expressions."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

survey, lock, output, exe, old, new = (Path(x).resolve() for x in sys.argv[1:])
sys.path.insert(0, str(survey / "harness"))
from harness import check_lock, shared_lock, wait_for_native_absence
import native

def digest(data):
    return sha256(data).hexdigest()

case = "UNICODE_UNIT_REGEX_OBSERVER_INVALID_STRLENU_20261116"
source = survey / "evidence/paired-launch-replays-20261127/verified-followups" / case
config = (source / "emuera.config").read_bytes()
original = (source / "ERB/MAIN.ERB").read_bytes()
lines = original.decode("utf-8-sig").splitlines()
assert sum(line.startswith("STR:0 '= SUBSTRING") for line in lines) == 4
derived = []
number = 0
for line in lines:
    matched = line.startswith("STR:0 '= SUBSTRING")
    if matched:
        number += 1
        derived.extend((f"RESULT = {770 + number}", f'RESULTS:0 \'= "SENTINEL{number}"'))
    derived.append(line)
    if matched:
        derived.append(f"PRINTFORML EXTRACT_{number} RESULT={{RESULT}} RESULTS=[%RESULTS:0%]")
fixture = ("\r\n".join(derived) + "\r\n").encode("utf-8-sig")
arms = {
    "native": (exe, "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"),
    "public": (old, "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"),
    "candidate": (new, "ad38872c93fceb5461c29a8f17c7617cff48bc35725966bda20dd2f0da5fe081"),
}
assert all(digest(engine.read_bytes()) == sha for engine, sha in arms.values())
output.mkdir()
summary = {"historical_case":case, "historical_verdict_unchanged":"blocked", "corrected_fixture_sha256":digest(original),
           "fixture_sha256":digest(fixture), "config_sha256":digest(config), "runs":{}}
for arm,(engine,sha) in arms.items():
    run = output / arm
    (run / "ERB").mkdir(parents=True)
    (run / "CSV").mkdir()
    (run / "ERB/MAIN.ERB").write_bytes(fixture)
    (run / "emuera.config").write_bytes(config)
    started = datetime.now(timezone.utc).isoformat()
    if arm == "native":
        owned_exe = run / exe.name
        shutil.copyfile(exe, owned_exe)
        with shared_lock(lock) as token:
            assert not wait_for_native_absence()
            check_lock(lock, token)
            receipt = native.run(owned_exe, run, timeout=4)
            check_lock(lock, token)
            assert not wait_for_native_absence()
        receipt.pop("pid",None)
        raw = (run / "emuera.log").read_bytes()
        body = raw.decode("utf-16")
        assets = ("emuera.log",)
    else:
        proc = subprocess.run([sys.executable,"-I","-B",str(engine),"."],cwd=run,
                              input=b"",capture_output=True,timeout=20)
        (run/"stdout.bin").write_bytes(proc.stdout)
        (run/"stderr.bin").write_bytes(proc.stderr)
        receipt = {"exit_code":proc.returncode}
        assert proc.returncode == 0,proc.stderr
        body = proc.stdout.decode("ascii", errors="replace")
        assets = ("stdout.bin","stderr.bin")
    markers = [line.strip() for line in body.splitlines()
               if re.match(r"(?:EXTRACT_[1-4] RESULT=|SUBSTRINGU?_[12] LEN=|DONE_UNICODE_OBSERVER)",line.strip())]
    assert len(markers)==9 and markers[-1]=="DONE_UNICODE_OBSERVER", (arm,markers)
    summary["runs"][arm] = {"engine_sha256":sha,"started_utc":started,"receipt":receipt,
                            "observations":markers,"outputs":{name:digest((run/name).read_bytes()) for name in assets}}
    print(arm, markers, flush=True)
summary["same_selected_observations"] = all(r["observations"]==summary["runs"]["native"]["observations"]
                                            for r in summary["runs"].values())
(output/"readback.json").write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+"\n").encode())
assert summary["same_selected_observations"]
