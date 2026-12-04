"""Replay the supplemental CLI modes against the archived observations (Python standard library)."""
import argparse
from collections import Counter
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import zipfile


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "harness/fixtures/supplemental"
CHANNELS = ("exit_code", "stdout", "stderr", "analysis_log", "emuera_log", "outputlog_snapshots")


def jsonl(path):
    return [json.loads(line) for line in path.read_bytes().splitlines() if line.strip()]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inside(root, relative):
    path = (root / relative).resolve()
    path.relative_to(root)
    return path


def stored_observation(mode, archives, stack):
    observations = mode["observations"]
    reference = observations["versions"][observations["expected_version"]]

    def read(ref):
        if ref is None:
            return None
        path = inside(ROOT, ref["path"])
        if path not in archives:
            archives[path] = stack.enter_context(zipfile.ZipFile(path))
        raw = archives[path].read(ref["member"])
        if sha(raw) != ref["sha256"]:
            raise ValueError(f"Invalid evidence digest for {mode['id']} in {path.name}")
        text = raw.decode(ref["encoding"]).replace("\r\n", "\n")
        return text.replace("{game}\\ERB\\MAIN.ERB", "{game}/ERB/MAIN.ERB")

    return {
        "exit_code": reference["exit_code"],
        "stdout": read(reference["stdout"]),
        "stderr": read(reference["stderr"]),
        "analysis_log": read(reference["analysis_log"]),
        "emuera_log": read(reference["emuera_log"]),
        "outputlog_snapshots": [read(ref) for ref in reference["outputlog_snapshots"]],
    }


def stage(fixture, game):
    root = inside(ROOT, fixture["root"])
    root.relative_to(FIXTURES)
    game.mkdir(parents=True)
    for directory in fixture["empty_directories"]:
        inside(game, directory).mkdir(parents=True, exist_ok=True)
    for entry in fixture["files"]:
        source = inside(ROOT, entry["path"])
        source.relative_to(root)
        raw = source.read_bytes()
        if len(raw) != entry["bytes"] or sha(raw) != entry["sha256"]:
            raise ValueError(f"Input mismatch: {entry['path']}")
        target = inside(game, entry["destination"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)


def run(engine, mode, folder, env):
    fixture = mode["fixture"]
    game = folder / "game"
    stage(fixture, game)
    args = [s.replace("{game}", str(game)) for s in fixture["arguments"]]
    # Path formatting in analysis output follows the spelling of the command argument.
    args = [os.path.normpath(s) if os.path.isabs(s) else s for s in args]
    if engine.suffix.lower() in (".py", ".pyz"):
        flags = fixture["python_flags"]
        if engine.suffix.lower() == ".py":
            flags = [s for s in flags if s != "-I"]  # Source launchers import sibling modules.
        command = [sys.executable, *flags, "-X", "utf8", str(engine), *args]
    else:
        command = [str(engine), *args]

    timed_out = False
    start = time.monotonic()
    with (folder/"stdout.bin").open("wb") as stdout, (folder/"stderr.bin").open("wb") as stderr:
        with subprocess.Popen(command, cwd=game, env=env, stdin=subprocess.PIPE,
                              stdout=stdout, stderr=stderr) as process:
            try:
                process.communicate(bytes.fromhex(fixture["stdin_hex"]), timeout=fixture["timeout_seconds"])
            except subprocess.TimeoutExpired:
                timed_out = True
                process.kill()
                process.communicate()
    elapsed = round(time.monotonic() - start, 4)
    decode_errors = []

    def read(path, encoding):
        if not path.exists():
            return None
        raw = path.read_bytes()
        try:
            text = raw.decode(encoding)
        except UnicodeError:
            decode_errors.append(path.relative_to(folder).as_posix())
            return None
        script = game / "ERB/MAIN.ERB"
        for spelling in (str(script), script.as_posix()):
            text = text.replace(spelling, "{game}/ERB/MAIN.ERB")
        return text.replace(str(game), "{game}").replace(game.as_posix(), "{game}").replace("\r\n", "\n")

    logs = game / ".pyemuera/logs"
    observed = {
        "exit_code": process.returncode,
        "stdout": read(folder/"stdout.bin", "utf-8"),
        "stderr": read(folder/"stderr.bin", "utf-8"),
        "analysis_log": read(game/"Analysis.log", "utf-16"),
        "emuera_log": read(logs/"emuera.log", "utf-16"),
        "outputlog_snapshots": [read(p, "utf-8") for p in sorted(logs.glob("output-*.txt"))],
    }
    return dict(observed=observed, seconds=elapsed, timeout=timed_out, decoding_errors=decode_errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version-comparison", action="store_true", required=True,
                        help="Explicitly use the implementation-specific recorded expectations")
    parser.add_argument("--engine", required=True, type=Path, help="Engine executable or Python zipapp")
    parser.add_argument("--output", required=True, type=Path, help="New directory for staged games, raw logs and results")
    parser.add_argument("--baseline", type=Path, help="Second engine to run against the same inputs and expected results")
    args = parser.parse_args()
    engines = {"engine": args.engine.resolve()}
    if args.baseline:
        engines["baseline"] = args.baseline.resolve()
    for path in engines.values():
        if not path.is_file():
            parser.error(f"Engine file does not exist: {path}")

    modes = jsonl(ROOT/"cases/supplemental-modes.jsonl")
    items = jsonl(ROOT/"cases/supplemental-items.jsonl")
    ids = [mode["id"] for mode in modes]
    if len(set(ids)) != len(ids) or any(not cid or Path(cid).name != cid or cid in (".", "..") for cid in ids):
        raise ValueError("Invalid or duplicate mode ID")
    output = args.output.resolve()
    try:
        output.mkdir(exist_ok=False, parents=True)
    except FileExistsError:
        parser.error("Choose a new output directory")
    temp = output / "temp"
    temp.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYEMUERA_")}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))

    summary = {
        "engines": {k: {"filename": p.name, "sha256": sha(p.read_bytes())} for k, p in engines.items()},
        "items": len(items),
        "non_executable_items": [r["id"] for r in items if not r["fixture"]["mode_ids"]],
        "modes": len(modes),
        "expected_matches": dict.fromkeys(engines, 0),
        "pair_matches": 0 if args.baseline else None,
        "exit_counts": {role: Counter() for role in engines},
        "failed_mode_ids": [],
    }
    begin = time.monotonic()
    with ExitStack() as stack, (output/"results.jsonl").open("w", encoding="utf-8") as stream:
        archives = {}
        for mode in modes:
            cid = mode["id"]
            expected = stored_observation(mode, archives, stack)
            row = {"id": cid, "runs": {}}
            passed = True
            for role, path in engines.items():
                record = run(path, mode, output/role/cid, env)
                observed = record["observed"]
                differences = [key for key in CHANNELS if observed[key] != expected[key]]
                record["different_from_expected"] = differences
                record["matched_expected"] = not (differences or record["decoding_errors"] or record["timeout"])
                record["raw_directory"] = f"{role}/{cid}"
                row["runs"][role] = record
                summary["expected_matches"][role] += int(record["matched_expected"])
                summary["exit_counts"][role][observed["exit_code"]] += 1
                passed = passed and record["matched_expected"]
            if args.baseline:
                first, second = row["runs"]["engine"], row["runs"]["baseline"]
                row["pair_differences"] = [k for k in CHANNELS if first["observed"][k] != second["observed"][k]]
                row["pair_matched"] = not (row["pair_differences"] or first["timeout"] or second["timeout"]
                                           or first["decoding_errors"] or second["decoding_errors"])
                summary["pair_matches"] += int(row["pair_matched"])
                passed = passed and row["pair_matched"]
            if not passed:
                summary["failed_mode_ids"].append(cid)
                row["expected"] = expected
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
            stream.flush()
    summary["elapsed_seconds"] = round(time.monotonic() - begin, 3)
    (output/"summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("modes", "expected_matches", "pair_matches", "failed_mode_ids")}))
    return 1 if summary["failed_mode_ids"] else 0


if __name__ == "__main__":
    sys.exit(main())
