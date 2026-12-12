"""Replay the P6 diagnostic/input and wait/history follow-ups against saved Native evidence.

From Survey root, pass --followups ../plan02/followups.jsonl --engine ../PyEmuera.pyz
--output ../input/linux-cpython. Optionally reuse an existing same-host --main ../linux-cpython/main.
No desktop interaction. Exit 0 for scoped matches, 1 for alerts, 2 for incomplete runs.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
from threading import Timer
from zipfile import BadZipFile, ZipFile

from observe_350_input_fixtures import SCOPE, hashes, prepare
from replay_350_evidence import (NATIVE_SHA256, ROOT, check, encode, identity, read, read_rows, write_rows)
from replay_350_routes import digest, verified
from native_expectations import (NATIVE_STOP, NATIVE_UNEXPECTED_STOP, PYEMUERA_STOP, lines,
                                 pyemuera_diagnostics)
from native_replay import execute, read_adapter, stage


def signature(recipe):
    # The existing builtin adapter always uses -I -B -X utf8, including both LOOPCOND keys.
    return dict(files=hashes(recipe["files"]), arguments=recipe["arguments"],
                stdin_hex=recipe["stdin_hex"], empty_dirs=recipe["empty_dirs"])


def integer(engine, recipe, folder):
    """P35. Send 42 only to this child's integer wait and keep the corresponding output and exit."""
    folder.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as home:
        game = Path(home) / "game"
        stage(game, recipe)
        env = {k: v for k, v in os.environ.items() if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE"}}
        env.update(HOME=home, USERPROFILE=home, TMPDIR=home, TEMP=home, TMP=home)
        cmd = [sys.executable, "-I", "-B", "-X", "utf8", str(engine), *recipe["arguments"]]
        with (folder / "stderr.bin").open("xb") as err, (folder / "stdout.bin").open("xb") as out, \
                subprocess.Popen(cmd, cwd=game, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=err, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as child:
            timer = Timer(30, child.kill)
            timer.start()
            sent = False
            try:
                for line in child.stdout:
                    out.write(line)
                    msg = json.loads(line)
                    if msg.get("event") == "input_wait" and not sent and msg["input"]["kind"] == "integer":
                        params = dict(revision=msg["revision"], value=dict(type="integer", value=42))
                        req = dict(protocol=msg["protocol"], session=msg["session"], id="p35", method="input",
                                   params=params)
                        (folder / "request.json").write_bytes(encode(req))
                        child.stdin.write(encode(req) + b"\n")
                        child.stdin.flush()
                        sent = True
                    if msg.get("phase") in {"exited", "error"} or msg.get("ok") is False:
                        child.stdin.close()
                code = child.wait()
            finally:
                expired = timer.finished.is_set()
                timer.cancel()
                if child.poll() is None:
                    child.kill()
    streams = {}
    for channel in ("stdout", "stderr"):
        raw = (folder / (channel + ".bin")).read_bytes()
        streams[channel] = dict(sha256=digest(raw), size=len(raw))
    return dict(termination="timeout" if expired else "exit", exit_code=code, streams=streams)


def capture(engine, output, assignments, main=None):
    adapter = read_adapter(None, engine)
    reused = {}
    if main:
        summary = read(main / "summary.json")
        meta = summary["replay_inputs"]
        check(summary["engine_sha256"] == digest(engine.read_bytes()) and summary["mode"] == "compatibility"
              and summary["native_sha256"] == NATIVE_SHA256
              and meta["candidate_capture"] == "executed" and meta["candidate_adapter"] == "builtin-pyemuera"
              and meta["suite"] == "main" and meta["comparison_host"] == dict(
                  os=sys.platform, python=sys.implementation.name, python_version=list(sys.version_info[:3])),
              "Wrong main capture, engine or host")
        rows = read_rows(main / "cases.jsonl", "id")
        for cid, (_, probes) in assignments.items():
            runs = {v["condition_key"]: v["candidate_run"] for v in rows.get(cid, {}).get("conditions", [])}
            for probe in probes:
                if probe.recipe.get("python_flags") is not None and probe.key in runs:
                    key = identity(signature(probe.recipe))
                    _, receipt = reused.setdefault(key, (probe.key, runs[probe.key]))
                    check(receipt == runs[probe.key], "Different main receipts for one adapter input")
    unique = {identity(signature(p.recipe)): p for _, probes in assignments.values() for p in probes}

    def one(key):
        probe = unique[key]
        folder = output / "captures" / key
        row = dict(run_id=key, input=signature(probe.recipe))
        if key in reused:
            original_key, receipt = reused[key]
            folder.mkdir(parents=True)
            for name, ref in receipt.get("streams", {}).items():
                check(name in {"stdout", "stderr", "outputlog", "analysis_log"}, "Unexpected main stream")
                raw = (main / "captures" / original_key / "candidate" / (name + ".bin")).read_bytes()
                (folder / (name + ".bin")).write_bytes(verified(raw, ref["sha256"]))
            row.update(reused_main=original_key, candidate_run=receipt)
        elif probe.mode == "integer":
            row["candidate_run"] = integer(engine, probe.recipe, folder)
        else:
            row["candidate_run"] = execute(engine, adapter, probe.recipe, folder, 30)[0]
        return row

    # Record wait spans and the zero control without other probes running in this driver.
    clocks = [key for key, p in unique.items() if p.mode in ("await", "twait")]
    runs = [one(key) for key in clocks]
    # Do not overlap Windows PyPy's temporary game and subprocess cleanup.
    workers = 1 if sys.platform == "win32" and sys.implementation.name == "pypy" else 4
    with ThreadPoolExecutor(max_workers=workers) as pool:
        runs.extend(pool.map(one, [k for k in unique if k not in clocks]))
    write_rows(output / "runs.jsonl", runs)
    return {r["run_id"]: r for r in runs}


def begin(engine, path, output, main=None):
    pin = digest(engine.read_bytes())
    assignments = prepare(path)
    output.mkdir(parents=True)
    tempfile.tempdir = str(output)
    meta = dict(engine_sha256=pin, native_sha256=NATIVE_SHA256, followups_sha256=digest(path.read_bytes()),
                selection_sha256=SCOPE, os=sys.platform, python=sys.implementation.name,
                version=sys.version.split()[0], started_utc=datetime.now(timezone.utc).isoformat())
    (output / "environment.json").write_bytes(encode(meta) + b"\n")
    runs = capture(engine, output, assignments, main)
    check(digest(engine.read_bytes()) == pin, "Engine changed during capture")
    meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
    return assignments, runs, meta


THROW = re.compile(r"(.+\.ERB)の(\d+)行目でTHROWが発生しました")
CLOCK = re.compile(r"SURVEY_(AWAIT|TWAIT)_MS=(\d+)")


def stop_checks(cid, native, stdout, stderr, code):
    for i, line in enumerate(native):
        match = NATIVE_STOP.fullmatch(line) or NATIVE_UNEXPECTED_STOP.fullmatch(line) or THROW.fullmatch(line)
        if match:
            break
    else:
        return None
    expected = [match[1].casefold(), int(match[2])]
    diag = pyemuera_diagnostics(stderr, code, stdout)
    before = native[:i]
    tests = {}
    if cid.startswith("CSVNUM_"):
        # Only the CHARA30 warning moved to stderr. The two CSVCSTR logs wrap ORDER=123.
        errors = lines(stderr)
        tests["csv_warning"] = [errors[0].removeprefix("[PyEmuera warning] "), *errors[1:2]] == before[1:3]
        del before[1:3]
        if "CSVCSTR" in cid:
            check(before[6].endswith(" COUNT=3 OR") and before[7] == "DER=123", "Unrecorded line wrap")
            before[6:8] = [before[6] + before[7]]
    tests["before_stop"] = lines(stdout) == before + [""]
    if NATIVE_UNEXPECTED_STOP.fullmatch(line):
        tests["unicodebyte_stop"] = diag.get("unicodebyte_stop") == expected + native[i+1:i+3]
    else:
        reason = "THROW内容：" if THROW.fullmatch(line) else "エラー内容："
        check(native[i+2].startswith(reason), "Missing Native reason")
        tests["stop_location"] = diag.get("diagnostic") == expected
        tests["stop_reason"] = diag.get("diagnostic_message") == native[i+2].removeprefix(reason)
    return tests


def compare(cid, probe, raw, code, record):
    """Only Native fields determine compatibility. Check transport/termination separately."""
    mode = probe.mode
    out, err = (raw[c].decode("utf-8") for c in ("stdout", "stderr"))
    if mode == "integer":
        events = [json.loads(line) for line in out.splitlines()]
        requests = [e for e in events if e.get("event") == "input_wait"]
        end = [e for e in events if e.get("event") == "session" and e["phase"] == "exited"]
        valid = (len(requests) == 1 and requests[0]["input"]["kind"] == "integer" and
                 any(e.get("id") == "p35" and e.get("ok") for e in events) and
                 len(end) == 1 and end[0]["exit_reason"] == "quit" and not end[0]["error"])
        record["transport_ok"] = code == 0 and valid
        return {"input_and_printed_42": bool(end and lines(end[0]["output"])[-3:] == ["42", "42", ""])}
    record["transport_ok"] = code == 0
    if mode in {"debug", "crops"}:
        text = err if mode == "debug" else out
        return {mode: lines(text) == lines(probe.native.decode("utf-8"))}
    native = lines(probe.native.decode("utf-16"))
    if mode == "check":
        expected, = [row.split("\\")[-1] for row in native if row.startswith("警告Lv2:")]
        actual = [f"{Path(m[1]).name}:{m[2]}行目:{m[4]}" for row in lines(out)
                  if (m := PYEMUERA_STOP.fullmatch(row))]
        record["transport_ok"] = code == 2
        return {"analysis_location_and_reason_only": actual == [expected]}
    if mode == "declaration":
        record["transport_ok"] = code == (1 if any(s.startswith("警告Lv2:") for s in native) else 0)
        return {"load_or_restore": lines(out + err) == native}
    stops = stop_checks(cid, native, out, err, code)
    if stops:
        record["transport_ok"] = code == 1
        return stops

    # The original endpoint is before a trailing INPUT. CLI EOF is not a Native error.
    if cid in {"AWAITOMIT01", "FLOW255_AWAITOMIT01", "NOSKIPU01", "RENAMEEDGE01", "PARCOV01",
               "SELECTROLE284_CURRENT_PUBLIC"} or (cid == "PRINTW01" and not probe.target):
        faults = [m for row in lines(err) if (m := PYEMUERA_STOP.fullmatch(row))]
        record["transport_ok"] = code == 1 and len(faults) == 1 and faults[0][3] == "E_INPUT_EOF"
        if record["transport_ok"]:
            path, number = faults[0][1].replace("\\", "/"), int(faults[0][2])
            inputs = probe.recipe["files"].get(path, b"").splitlines()
            record["transport_ok"] = (0 < number <= len(inputs) and inputs[number-1] in (b"INPUT", b"INPUTS"))
        record["boundary"] = "before_trailing_input"
    if mode == "stdout":
        return {"stdout": lines(out) == native}
    if mode == "before_input":
        n = probe.target or len(native) - 1
        return {"before_input": out.replace("\r\n", "\n").startswith("\n".join(native[:n]) + "\n")}
    if "outputlog" not in raw:
        return {}
    log = raw["outputlog"]
    if mode == "history":
        if probe.target:
            prefix = b"\xff\xfe" + ("\r\n".join(native[:probe.target]) + "\r\n").encode("utf-16-le")
            return {"raw_history_through_target": log.startswith(prefix)}
        return {"raw_history": log == probe.native}
    check(mode in {"await", "twait"}, "Unknown comparison mode")
    actual = lines(log.decode("utf-16"))
    ref = CLOCK.fullmatch(native[1])
    now = CLOCK.fullmatch(actual[1]) if len(actual) >= 2 else None
    if not now or now[1] != ref[1]:
        return {"clock_marker": False}
    ms = int(now[2])
    record.update(native_ms=int(ref[2]), elapsed_ms=ms, duration_arg=probe.duration)
    # The interval includes ERB readback overhead. Never enforce exact wall-clock equality.
    if probe.duration is None:
        record["transport_ok"] &= out.endswith("> ")
    else:
        record["transport_ok"] &= lines(out)[-2:] == ["0", ""]
    return {"continuation": actual[:1] + actual[2:] == native[:1] + native[2:],
            "elapsed_at_least_requested": ms >= (probe.duration or 0)}


def evaluate(cid, probe, output, runs):
    key = identity(signature(probe.recipe))
    run = runs[key]["candidate_run"]
    result = dict(condition_key=probe.key, run_id=key, source=probe.source, mode=probe.mode,
                  original_python_flags=probe.recipe.get("python_flags"),
                  reference_sha256=digest(probe.native), target_line=probe.target or None)
    if run["termination"] == "exit":
        folder = output / "captures" / key
        raw = {name: verified((folder / (name + ".bin")).read_bytes(), ref["sha256"])
               for name, ref in run["streams"].items()}
        try:
            result["checks"] = compare(cid, probe, raw, run["exit_code"], result)
            if probe.mode == "integer" and result["transport_ok"]:
                request = (folder / "request.json").read_bytes()
                result["request_sha256"] = digest(request)
                sent = json.loads(request)
                result["transport_ok"] = (sent["method"] == "input" and sent["id"] == "p35" and
                                          sent["params"]["value"] == {"type": "integer", "value": 42})
        except (UnicodeError, json.JSONDecodeError) as exc:
            result["decode_error"] = type(exc).__name__
    if not result.get("checks") or run.get("exit_code") not in (0, 1, 2):
        result["outcome"] = "unobserved"
    elif not all(result["checks"].values()):
        result["outcome"] = "different_scoped"
    elif not result["transport_ok"]:
        result["outcome"] = "unobserved"
    else:
        result["outcome"] = "matched_scoped"
    return result


def summarize(output, assignments, runs, meta):
    rows = []
    for cid, (item, probes) in assignments.items():
        checks = [evaluate(cid, q, output, runs) for q in probes]
        outcomes = {c["outcome"] for c in checks}
        outcome = next(k for k in ("different_scoped", "unobserved", "matched_scoped") if k in outcomes)
        rows.append(dict(id=cid, route=item["route"], outcome=outcome, terminal_keys=item["terminal_keys"],
                         fixed_222="fixed_222" in item, checks=checks))

    zero = next(r["checks"][0] for r in rows if r["id"] == "AWAITZERO01")
    for row in rows:
        for obs in row["checks"]:
            if obs["mode"] == "await" and "elapsed_ms" in obs and "elapsed_ms" in zero:
                obs["elapsed_minus_zero_ms"] = obs["elapsed_ms"] - zero["elapsed_ms"]
                obs["native_minus_zero_ms"] = obs["native_ms"] - zero["native_ms"]
    check({c["run_id"] for row in rows for c in row["checks"]} == runs.keys(), "Incomplete run set")
    write_rows(output / "cases.jsonl", rows)
    sources = [ROOT / "tools" / name for name in ("observe_350_input.py", "observe_350_input_fixtures.py",
               "replay_350_evidence.py", "replay_350_routes.py")]
    sources.extend(ROOT / "harness/playlists" / name
                   for name in ("native_replay.py", "native_expectations.py", "main.py"))
    summary = dict(**meta, runtime=platform.python_implementation(), architecture=platform.machine(),
                   adapter_flags=["-I", "-B", "-X", "utf8"],
                   observers={p.name: digest(p.read_bytes()) for p in sources},
                   cases=len(rows), conditions=sum(len(r["checks"]) for r in rows),
                   runs=len(runs), reused_main=sum("reused_main" in r for r in runs.values()),
                   routes={k: Counter(r["outcome"] for r in rows if r["route"] == k)
                           for k in sorted({r["route"] for r in rows})},
                   outcomes=Counter(r["outcome"] for r in rows),
                   alerts=[r["id"] for r in rows if r["outcome"] != "matched_scoped"],
                   cases_sha256=digest((output / "cases.jsonl").read_bytes()),
                   runs_sha256=digest((output / "runs.jsonl").read_bytes()),
                   scope=["Saved Native follow-ups only. Terminal verdicts unchanged. No GUI or Native launch.",
                          "Transport, exit codes, JSONL and CLI EOF are candidate checks only.",
                          "LOOPCOND02 and LOOPCOND03 keep both source keys under the same UTF-8 adapter.",
                          "Clock spans include readback overhead. Compare continuation and minimum duration.",
                          "TWAITARGORDER01 covers marker order only. Method-style checks precede execution."])
    with (output / "summary.json").open("x", encoding="utf-8") as stream:
        print(json.dumps(summary, indent=2), file=stream)
    print(json.dumps(summary, indent=2))
    return int(bool(summary["alerts"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--followups", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--main", type=Path, help="Optional completed P6 main/ directory on this interpreter")
    args = parser.parse_args()
    output = args.output.resolve()
    engine = args.engine.resolve(strict=True)
    if not __debug__ or sys.platform not in ("linux", "win32") or output.exists() or output.is_relative_to(ROOT):
        parser.error("Use Windows/Linux without -O and a fresh output directory outside Survey")
    with ZipFile(engine) as z:
        check(engine.suffix.lower() == ".pyz" and
              b'__version__ = "3.5.0"' in z.read("pyemuera/__init__.py").splitlines(), "Expected PyEmuera 3.5.0")
    assignments, runs, meta = begin(engine, args.followups, output, args.main)
    return summarize(output, assignments, runs, meta)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, AssertionError, BadZipFile, subprocess.SubprocessError) as exc:
        print(f"Input replay incomplete ({type(exc).__name__}) {exc}", file=sys.stderr)
        raise SystemExit(2)
