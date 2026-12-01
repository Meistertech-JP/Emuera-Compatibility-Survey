"""Reproduce the pinned STRLENSU space and mixed-input observations."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

import harness
import native


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence/boundary-observations/strlensu"


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked(path, expected):
    raw = path.read_bytes()
    require(digest(raw) == expected, f"SHA-256 mismatch: {path.name}")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("condition", choices=("space", "mixed-method"))
    parser.add_argument("engine", choices=("native", "public", "f034"))
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lock-dir", type=Path, help="Existing shared lock directory for Native")
    args = parser.parse_args()

    folder = EVIDENCE if args.condition == "space" else EVIDENCE / args.condition
    record = json.loads((folder / "readback.json").read_bytes())
    expected = record["engines"][args.engine]
    binary = args.binary.resolve(strict=True)
    out = args.out.resolve()
    require(not out.is_relative_to(ROOT), "Choose an output directory outside the survey")
    require(out.parent.is_dir() and not out.exists(), "Choose a fresh output directory with an existing parent")
    checked(binary, expected["engine_sha256"])
    fixture = checked(folder / "probe.erb", record["fixture_sha256"])
    config = ROOT / "harness/fixtures/emuera.config"
    checked(config, record["config_sha256"])
    archived = checked(folder / expected["output"], expected["output_sha256"])

    if args.engine == "native":
        require(os.name == "nt" and args.lock_dir is not None, "Native requires Windows and --lock-dir")
        with harness.shared_lock(args.lock_dir) as nonce:
            require(not harness.wait_for_native_absence(), "Another Native Emuera process is running")
            harness.prepare_side(out, fixture, config, binary)
            (out / "ERB/SEARCHBOUND01.ERB").rename(out / "ERB/MAIN.ERB")
            launch = out / "Emuera1824+v24.exe"
            checked(launch, expected["engine_sha256"])
            harness.check_lock(args.lock_dir, nonce)
            process = native.run(launch, out, timeout=5)
            require(not harness.wait_for_native_absence(), "Native Emuera process remains after cleanup")
            harness.check_lock(args.lock_dir, nonce)
        raw = harness.bounded_read(out / "emuera.log")
        process_ok = process["desktop_closed"] and not process["input_sent"]
        stderr_ok = None
    else:
        archived_error = checked(folder / args.engine / "stderr.bin", expected["process"]["stderr_sha256"])
        harness.prepare_side(out, fixture, config)
        (out / "ERB/SEARCHBOUND01.ERB").rename(out / "ERB/MAIN.ERB")
        env = {key: value for key, value in os.environ.items()
               if key not in {"PYTHONPATH", "PYTHONHOME", "PYTHONUTF8", "PYTHONIOENCODING"}}
        run = subprocess.run([sys.executable, "-I", "-B", str(binary), "."], cwd=out,
                             input=b"", capture_output=True, timeout=30, env=env, check=False)
        raw = run.stdout
        (out / "stdout.bin").write_bytes(raw)
        (out / "stderr.bin").write_bytes(run.stderr)
        process = {"exit_code": run.returncode}
        process_ok = run.returncode == expected["process"]["exit_code"]
        stderr_ok = run.stderr == archived_error

    prefix = "SPACE_" if args.condition == "space" else "MIXED_"
    markers = [line for line in raw.decode(expected["encoding"]).splitlines() if line.startswith(prefix)]
    result = {
        "condition": args.condition,
        "engine": args.engine,
        "engine_sha256": expected["engine_sha256"],
        "fixture_sha256": record["fixture_sha256"],
        "config_sha256": record["config_sha256"],
        "process": process,
        "markers": markers,
        "markers_match": markers == expected["markers"],
        "output_bytes_match": raw == archived,
        "stderr_bytes_match": stderr_ok,
    }
    result["matches_recorded_scope"] = (
        result["markers_match"] and process_ok and result["output_bytes_match"] and stderr_ok is not False
    )
    (out / "comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    return 0 if result["matches_recorded_scope"] else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        raise SystemExit(str(exc))
