"""Replay the original PRINTVKW and PRINTVDW fixtures on Windows."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

PUBLIC = "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"
CANDIDATE = "f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5"


def digest(data):
    return sha256(data).hexdigest()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("pyz", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("The original CLI capture uses Windows and CP932.")
    pyz = args.pyz.resolve(strict=True)
    engine = digest(pyz.read_bytes())
    if engine not in (PUBLIC, CANDIDATE):
        parser.error("Expected public 3.0.0 or the fixed f034 candidate.")

    directory = Path(__file__).resolve().parent
    root = directory.parent.parent
    index = (directory / "index.json").read_bytes()
    replay = runpy.run_path(str(root / "evidence/scoped-cli-current-103/replay.py"))["replay"]
    receipt = {"pyz_sha256": engine, "index_sha256": digest(index), "python": sys.version, "cases": {}}
    captures = {}
    with TemporaryDirectory() as scratch:
        for case, row in json.loads(index)["cases"].items():
            baseline = row["original_fixture_capture"]
            files = {}
            for name in ("fixture.erb", "emuera.config", "native-history.bin"):
                ref = baseline["refs"][name]
                data = (root / ref["path"]).read_bytes()
                if digest(data) != ref["sha256"]:
                    raise ValueError(f"{case}: stored evidence hash mismatch for {name}")
                files[name] = data
            start, after, prefault, effect = baseline["markers_in_order"]
            native = files["native-history.bin"].decode("utf-16").splitlines()
            native_blank = native[native.index(start) + 1]
            if native_blank != " ":
                raise ValueError(f"{case}: unexpected archived Native wait line")
            inputs = {f"ERB/{case}.ERB": files["fixture.erb"], "emuera.config": files["emuera.config"]}
            receipt["cases"][case] = {}
            for mode, stdin in (("enter", b"\n"), ("eof", b"")):
                code, streams, _, began, ended = replay(case, inputs, (".",), stdin, pyz, False, scratch, False)
                out = streams["stdout"].decode("cp932").splitlines()
                error = streams["stderr"].decode("cp932").splitlines()
                expected_blank = native_blank if engine == CANDIDATE else baseline["cli_stdout_after_empty_print_line"]
                expected_line = ["Now Loading...", start, expected_blank]
                if mode == "enter":
                    expected_line += ["> " + after, prefault, effect]
                    diagnostic = f"ERB/{case}.ERB:7: E_ARITH: 0による除算が行なわれました"
                else:
                    expected_line.append("> ")
                    diagnostic = f"ERB/{case}.ERB:4: E_INPUT_EOF:"
                passed = code == 1 and out == expected_line and bool(error) and error[0].startswith(diagnostic)
                receipt["cases"][case][mode] = {
                    "passed": passed, "exit_code": code, "stdin_hex": stdin.hex(),
                    "stdout_lines": out, "stderr_lines": error, "native_wait_line": native_blank,
                    "input_sha256": {name: digest(data) for name, data in inputs.items()},
                    "capture_sha256": {name: digest(data) for name, data in streams.items()},
                    "started_utc": began, "finished_utc": ended,
                }
                captures.update({f"{case}/{mode}/{name}.bin": data for name, data in streams.items()})
    with ZipFile(args.output, "x", ZIP_DEFLATED) as archive:
        archive.writestr("result.json", json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
        for path, data in captures.items():
            archive.writestr(path, data)
    return int(not all(row["passed"] for runs in receipt["cases"].values() for row in runs.values()))


if __name__ == "__main__":
    raise SystemExit(main())
