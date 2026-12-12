"""P6 Survey replay on this host. Keep Native, recorded 3.2.0 and follow-ups separate."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import BadZipFile, ZipFile

from check_350_inheritance import ROOT, check, read
from replay_350_evidence import NATIVE_SHA256, baseline, followups, write_rows
from replay_350_routes import LOGS, additional_checks


def replay(suite, cases, selected, args, pin, out):
    folder = out / suite
    cmd = [sys.executable, "-B", "-X", "utf8", str(ROOT / "tools/replay_survey.py"), suite,
           "--mode", "compatibility", "--engine", str(args.engine), "--output", str(folder),
           "--jobs", str(args.jobs), "--timeout", str(args.timeout)]
    if args.case:
        for cid in sorted(selected):
            cmd.extend(["--case", cid])
    # This CLI returns 1 even for a recorded, unresolved terminal observation.
    code = subprocess.run(cmd, cwd=out, stdin=subprocess.DEVNULL).returncode
    if code not in (0, 1):
        raise RuntimeError(f"{suite} driver exited with {code}")
    summary = read(folder / "summary.json")
    return cases.compare(folder, selected, pin, summary, code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="Frozen PyEmuera 3.5.0 zipapp")
    parser.add_argument("--output", required=True, type=Path, help="New directory outside the Survey")
    parser.add_argument("--case", action="append", default=[], help="One ID from any playlist. Repeatable")
    parser.add_argument("--plan", action="store_true", help="Validate and list routes without starting an engine")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    host = {"win32": "windows", "linux": "linux"}.get(sys.platform)
    if not __debug__ or not host or not 1 <= args.jobs <= 16 or not 0 < args.timeout <= 120:
        parser.error("Use Windows/Linux without -O, 1..16 jobs and 0 < timeout <= 120")
    out = args.output.resolve()
    if out.is_relative_to(ROOT) or out.exists():
        parser.error("Choose a new result directory outside the Survey")
    pin = None
    if args.engine:
        args.engine = args.engine.resolve(strict=True)
        pin = sha256(args.engine.read_bytes()).hexdigest()
        with ZipFile(args.engine) as z:
            if args.engine.suffix.lower() != ".pyz" or b'__version__ = "3.5.0"' not in z.read("pyemuera/__init__.py").splitlines():
                parser.error("Expected PyEmuera 3.5.0, check the build before replay")
    elif not args.plan:
        parser.error("Specify --engine or --plan")

    inventory = check()
    suites = baseline(host)
    requested = set(args.case)
    unknown = requested.difference(*(s.records for s in suites.values()))
    if unknown:
        parser.error("Unknown ID(s) " + ", ".join(sorted(unknown)))
    selection = {k: set(s.records) & requested if requested else set(s.records) for k, s in suites.items()}
    routes = followups(host, suites["main"].records, selection["main"])
    automatic = {*LOGS, "successor", "called_operator", "clock_interval", "p37", "twait_zero", "skip_collision"}
    for row in routes:
        route = row["route"]
        if route in automatic:
            row["action"] = "separate_check"
        elif route == "terminal":
            row["action"] = "terminal"
        elif route == "terminal_and_scope_review":
            row["action"] = "check_observation_coverage"
        else:
            row["action"] = "confirm_additional_condition"
    out.mkdir(parents=True)
    write_rows(out / "followups.jsonl", routes)
    report = dict(platform=host, python=sys.implementation.name, python_version=sys.version,
                  engine_sha256=pin, native_sha256=NATIVE_SHA256, plan_only=args.plan, subset=sorted(requested), product_regression="separate",
                  inventory=inventory, route_counts=Counter(r["route"] for r in routes),
                  actions=Counter(r["action"] for r in routes), playlists={})
    # Only this process and its children see the private scratch environment.
    scratch = out / "tmp"
    scratch.mkdir()
    tempfile.tempdir = str(scratch)
    os.environ.update({k: str(scratch) for k in ("TMP", "TEMP", "TMPDIR", "HOME", "USERPROFILE")})
    alerts = False
    for suite, cases in suites.items():
        selected = selection[suite]
        info = report["playlists"][suite] = dict(selected=len(selected), saved=cases.source)
        if selected and not args.plan:
            info.update(replay(suite, cases, selected, args, pin, out))
            alerts |= bool(info["native_alerts"] or info["version_changes"])
    if not args.plan:
        checks = additional_checks(args.engine, host, routes, out, args.timeout)
        write_rows(out / "additional.jsonl", checks)
        if {r["id"] for r in checks} != {r["id"] for r in routes if r["route"] in automatic}:
            raise ValueError("Incomplete additional checks")
        report["additional"] = Counter(r["outcome"] for r in checks)
        alerts |= any(r["outcome"] != "matched_scoped" for r in checks)
        if sha256(args.engine.read_bytes()).hexdigest() != pin:
            raise ValueError("Engine changed during replay")
    report["review_required"] = True  # No transfer of GUI, state or formal verdicts.
    report["comparison_alerts"] = alerts
    (out / "summary.json").write_bytes(json.dumps(report, ensure_ascii=False, indent=2).encode() + b"\n")
    print(out / "summary.json")
    return int(alerts)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, RuntimeError, AssertionError, BadZipFile, OSError, subprocess.SubprocessError) as exc:
        print(f"Replay incomplete ({type(exc).__name__}) {exc}", file=sys.stderr)
        raise SystemExit(2)
