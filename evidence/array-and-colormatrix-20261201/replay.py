"""Replay the 15 audit inputs against one of the recorded standalone engines."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pyz", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    engine = args.pyz.resolve(strict=True)
    out = args.output.resolve()
    data = json.loads((ROOT / "observations.json").read_bytes())
    pin = digest(engine.read_bytes())
    label = next((key for key, row in data["engines"].items()
                  if key != "GUI" and row["sha256"] == pin), None)
    if label is None:
        parser.error("Expected one of the recorded standalone engine SHA-256 values")
    out.mkdir(parents=True, exist_ok=False)
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith("PYEMUERA_") and k.upper() not in {"PYTHONHOME", "PYTHONPATH"}}
    results = {}
    for case in data["cases"]:
        key = case["id"]
        run = out / key
        game = run / "game"
        for rel, expected in case["fixture"].items():
            source = ROOT / "fixtures" / key / rel
            content = source.read_bytes()
            if digest(content) != expected:
                raise ValueError(f"Fixture hash mismatch for {key}/{rel}")
            dest = game / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        error_path = run / "error.json"
        command = [sys.executable, "-I", "-S", "-B", "-Xutf8", str(engine), str(game),
                   "--entry", "MATRIX_AUDIT", "--no-wait", "--renderer", "stream",
                   "--color", "never", "--max-steps", "10000", "--error-report", str(error_path),
                   "--session-report", str(run / "session.json")]
        proc = subprocess.run(command, cwd=run, input=b"", capture_output=True, env=env, timeout=60)
        (run / "stdout.bin").write_bytes(proc.stdout)
        (run / "stderr.bin").write_bytes(proc.stderr)
        lines = proc.stdout.decode("utf-8").splitlines()
        values = [[int(v) for v in line.split(",")[1:]] for line in lines if line.startswith("OBSERVED,")]
        error = json.loads(error_path.read_bytes()).get("error") if error_path.exists() else None
        if error:
            error = {field: error[field] for field in ("code", "message", "file", "line")}
        fields = dict(rc=proc.returncode, completed="PROBE_COMPLETED" in lines, values=values, error=error)
        expected = case["runs"][label]
        differences = [field for field in fields if fields[field] != expected[field]]
        results[key] = dict(actual=fields, differing_fields=differences)
        print(key, "DIFFERENT" if differences else "MATCH")
    summary = dict(engine_sha256=pin, build=label, cases=results)
    (out / "comparison.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return int(any(r["differing_fields"] for r in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
