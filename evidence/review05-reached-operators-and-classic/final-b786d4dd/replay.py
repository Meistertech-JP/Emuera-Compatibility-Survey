"""Compare five explicitly called operators and the P37 live clock with saved Native logs."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


ENGINE = "ddd26405d09404313fde42609b26e1d9477763cd5b41e73a6a7be99aa7cd93ea"
NATIVE = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"


def digest(data):
    return sha256(data).hexdigest()


def markers(text):
    return [s for s in text.splitlines() if s.startswith(("REVIEW ", "PROBE "))]


def operator_selection(native, stdout, stderr):
    location, = re.findall(r"^(.+\.ERB)の(\d+)行目でエラーが発生しました:", native, re.M)
    reason, = re.findall(r"^エラー内容：([^\r\n]+)", native, re.M)
    diagnostic, = re.findall(r"^ERB/([^/:]+):(\d+): E_[A-Z_]+: ([^\r\n]+)", stderr, re.M)
    selected = markers(stdout)
    if diagnostic != (*location, reason) or markers(native) != selected or selected[-1:] != ["PROBE BEFORE CALL"]:
        raise ValueError("Operator markers, stop location or reason differs from Native")
    return dict(marker_lines=selected, stop_file="ERB/" + location[0], stop_line=int(location[1]),
                reason=reason, continued_after_call=False)


def run(evidence, engine, destination):
    operators = evidence / "review05-reached-operators-and-classic"
    clock = evidence / "review05-live-clock-intervals"
    sys.path.insert(0, str(clock))
    from verify_intervals import compare_log

    if digest(engine.read_bytes()) != ENGINE:
        raise ValueError("Unexpected PyEmuera archive")
    report = dict(engine_sha256=ENGINE, native_sha256=NATIVE, platform=sys.platform,
                  python=sys.implementation.name, python_version=list(sys.version_info[:3]), cases={})
    output = {}
    groups = sorted(operators.glob("*-uncalled"))
    if len(groups) != 5:
        raise ValueError("Expected the five retained reached-operator fixtures")
    with TemporaryDirectory(dir=destination.parent) as temp:
        for name in [group.name for group in groups] + ["P37"]:
            game = Path(temp) / name
            if name == "P37":
                source = evidence / "p37-clock-replay-evidence-197/inputs"
                inputs = [(source / "P37.replay.ERB", "ERB/P37.ERB"), (source / "emuera.config", "emuera.config")]
                native = json.loads((clock / "P37/native-01.json").read_bytes())
                native_log = evidence.parent / native["raw"]["path"]
            else:
                fixture = operators / name / "fixture"
                inputs = [(p, p.relative_to(fixture).as_posix()) for p in sorted(fixture.rglob("*")) if p.is_file()]
                native = json.loads((operators / name / "native.json").read_bytes())
                native_log = operators / name / "native.log"
            raw = native_log.read_bytes()
            if native["engine_sha256"] != NATIVE:
                raise ValueError("Unexpected Native engine")
            pins = {}
            for path, relative in inputs:
                target = game / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                pins[relative] = digest(target.read_bytes())
            (game / "CSV").mkdir()
            start = datetime.now().isoformat()
            proc = subprocess.run([sys.executable, "-B", str(engine), "."], cwd=game, input=b"",
                                  capture_output=True, timeout=90, env=dict(os.environ, PYTHONUTF8="1"))
            window = [start, datetime.now().isoformat()]
            saved = {"stdout.bin": proc.stdout, "stderr.bin": proc.stderr}
            if name == "P37":
                if digest(raw) != native["raw"]["sha256"] or proc.returncode != 0:
                    raise ValueError("Invalid P37 source or candidate exit")
                reference, contract = compare_log(raw, "P37", native["local_start_and_end"])
                if reference != native["values_inside_window"] or contract != native["contract"]:
                    raise ValueError("Saved Native clock receipt is inconsistent")
                log, = (game / ".pyemuera/logs").rglob("*.log")
                saved["outputlog.bin"] = log.read_bytes()
                observed, fields = compare_log(saved["outputlog.bin"], "P37", window)
                if fields != contract:
                    raise ValueError("P37 value slots differ from Native")
                selection = dict(local_interval=window, clock_fields=fields, values=observed)
            else:
                selection = operator_selection(raw.decode("utf-16"), proc.stdout.decode("utf-8"),
                                               proc.stderr.decode("utf-8"))
                if selection != native["selected"] or proc.returncode != 1:
                    raise ValueError("Invalid candidate stop or selected fields: " + name)
            for stream, body in saved.items():
                output[name + "/" + stream] = body
            report["cases"][name] = dict(input_sha256=pins, native_log=native_log.relative_to(evidence.parent).as_posix(),
                                         native_log_sha256=digest(raw), exit_code=proc.returncode,
                                         streams={k: digest(v) for k, v in saved.items()}, selected=selection)
    output["results.json"] = (json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode()
    with ZipFile(destination, "x", ZIP_DEFLATED) as archive:
        for key, body in sorted(output.items()):
            archive.writestr(key, body)
    print(f"{report['platform']} {report['python']}: {len(report['cases'])} matched")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("engine", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    run(args.evidence.resolve(), args.engine.resolve(), args.destination.resolve())
