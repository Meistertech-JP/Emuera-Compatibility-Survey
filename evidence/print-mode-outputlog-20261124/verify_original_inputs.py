"""Verify the PRINT A archive or replay its original inputs with pinned Windows pyz files."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_asset(asset):
    path = ROOT / asset["path"]
    data = path.read_bytes()
    if digest(data) != asset["sha256"]:
        raise ValueError(f"Hash mismatch: {asset['path']}")
    return data


def one_space_rows(lines):
    return [number for number, line in enumerate(lines, 1) if line == " "]


def replay(pyz, args, inputs, expected):
    with tempfile.TemporaryDirectory(prefix="print-a-") as temp:
        variant = Path(temp)
        for name, data in inputs.items():
            outfile = variant / name
            outfile.parent.mkdir(parents=True, exist_ok=True)
            outfile.write_bytes(data)
        result = subprocess.run(
            [sys.executable, "-I", str(pyz), *args],
            cwd=variant,
            input=b"",
            capture_output=True,
            timeout=15,
            check=False,
        )
        actual = {
            "exit": result.returncode,
            "stdout_sha256": digest(result.stdout),
            "stderr_sha256": digest(result.stderr),
        }
        logs = list((variant / ".pyemuera" / "logs").rglob("emuera.log"))
        if logs:
            log, = logs
            actual["outputlog_sha256"] = digest(log.read_bytes())
        if actual != expected:
            raise ValueError(f"Replay differs: {actual}")
        return result.stdout.decode("cp932").splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, help="PyEmuera 3.0.0 pyz")
    parser.add_argument("--candidate", type=Path, help="PyEmuera 3.1.0.dev1 pyz")
    args = parser.parse_args()
    record = json.loads((HERE / "f034-original-inputs.json").read_bytes())
    engines = {}
    for name in record["engines"]:
        pyz = getattr(args, name)
        if pyz:
            pyz = pyz.resolve()
            if digest(pyz.read_bytes()) != record["engines"][name]:
                parser.error(f"Unexpected SHA-256 for --{name}")
            engines[name] = pyz

    shared = {name: checked_asset(asset) for name, asset in record["shared_inputs"].items()}
    for case_id, case in record["cases"].items():
        inputs = {**shared, **{name: checked_asset(asset) for name, asset in case["erb"].items()}}
        space_rows = case["native_and_candidate_space_only_lines"]
        for archive in case["native_archived_outputs"]:
            lines = checked_asset(archive).decode(archive["encoding"]).splitlines()
            if one_space_rows(lines) != space_rows:
                raise ValueError(f"{case_id}: archived Native whitespace differs")
        for channel, asset in case["public_archived_streams"].items():
            if digest(checked_asset(asset)) != case["receipt"]["public"][f"{channel}_sha256"]:
                raise ValueError(f"{case_id}: archived 3.0.0 {channel} differs")
        for name, pyz in engines.items():
            lines = replay(pyz, case["arguments"], inputs, case["receipt"][name])
            if name == "candidate" and one_space_rows(lines) != space_rows:
                raise ValueError(f"{case_id}: candidate whitespace differs")
        print(f"{case_id}: PASS ({', '.join(['archive', *engines])})")


if __name__ == "__main__":
    main()
