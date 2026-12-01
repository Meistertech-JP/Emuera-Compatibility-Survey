"""Compare 23 invocation-only cases from fixed survey inputs on three engines."""
from argparse import ArgumentParser
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
from subprocess import TimeoutExpired
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from hashlib import file_digest, sha256
import os
from pathlib import PurePosixPath
import re
import subprocess

EVIDENCE = "evidence/shared-run-readback-20261127"

def sha(raw):
    return sha256(raw).hexdigest()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def file_hash(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def lines(raw):
    for encoding in ("utf-16",) if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "cp932"):
        try:
            return raw.decode(encoding).splitlines()
        except UnicodeError:
            pass
    raise ValueError("Unrecognized observation encoding")


def observe(pyz, flags, inputs, fresh):
    with TemporaryDirectory(dir=fresh) as tmp:
        root = Path(tmp)
        (root / "CSV").mkdir()
        for name, raw in inputs.items():
            rel = PurePosixPath(name)
            require(not rel.is_absolute() and ".." not in rel.parts and not re.search(r"[:\\]", name), name)
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        env = dict(os.environ)
        for key in ("PYTHONPATH", "PYTHONIOENCODING", "PYTHONUTF8"):
            env.pop(key, None)
        return subprocess.run([sys.executable, *flags, str(pyz), "--debug", "."], cwd=root, env=env,
                              input=b"", capture_output=True, timeout=45)


def asset_group(mode, collection, read):
    assets = {}
    for row in mode["assets"]:
        if row["status"] == "included" and row["role"] in ("fixture", "config", "stdout", "stderr", "history"):
            location = f"evidence/{collection}/{row['path']}"
            raw = read(location, row["sha256"])
            require(len(raw) == row["size"] and row["role"] not in assets, location)
            assets[row["role"]] = raw
    return assets


def select(mode, markers):
    if not markers:
        return [row for row in mode if row.strip() and "Now Loading" not in row]
    return [row for row in mode if any(row.startswith(marker + " ") for marker in markers)]


PINS = {
    "native": "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964",
    "release": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "candidate": "4f6dad82316f79f63569fad823b6a615c799374609e1b105cdff8fe05b0e68b5",
}


def utc():
    return datetime.now(timezone.utc).isoformat()


def read_archive(archive):
    manifest = {r["path"]: (r["size"], r["sha256"]) for r in
                json.loads(archive.read("manifests/public-file-set.json"))["files"]}
    def read(path, pin=None):
        raw = archive.read(path)
        require(manifest[path] == (len(raw), sha(raw)) and (pin is None or pin == sha(raw)), path)
        return raw
    return read


def run_batch(identifier, cases, book, read, args, scratch, native, guard):
    collection, ordinal = identifier.split("/")
    batch = book["batches"][identifier]
    original = json.loads(read(batch["source"], batch["source_sha256"]))["batches"][int(ordinal)]
    native_modes = [m for m in batch["modes"] if m["receipt_kind"] == "native_probe"]
    [historical_cli] = [m for m in batch["modes"] if m["receipt_kind"] == "public_invocation"]
    require(historical_cli["args_after_python"] == ["-I", "<PyEmuera-3.0.0.pyz>", "--debug", "."], identifier)
    inputs = {n: read(row["path"], row["sha256"]) for n, row in native_modes[0]["inputs"].items()}
    pins = {n: sha(raw) for n, raw in inputs.items()}
    require(set(inputs) == {"emuera.config", "ERB/SEARCHBOUND01.ERB"}, identifier)
    out = args.out / identifier.replace("/", "-")
    out.mkdir()
    game = scratch / out.name
    (game / "ERB").mkdir(parents=True)
    (game / "CSV").mkdir()
    for name, raw in inputs.items():
        (out / name.replace("/", "__")).write_bytes(raw)
        (game / name).write_bytes(raw)
    exe = game / args.native.name
    exe.write_bytes(args.native.read_bytes())
    saved_native = []
    for mode in original["modes"]:
        data = asset_group(mode, collection, read)
        require(data["config"] == inputs["emuera.config"] and data["fixture"] == inputs["ERB/SEARCHBOUND01.ERB"], identifier)
        if mode["mode"] == historical_cli["mode"]:
            saved_cli = data
        if mode["mode"] in {m["mode"] for m in native_modes}:
            saved_native.append(data["history"])
    require(len(saved_native) == len(native_modes) and all(raw == saved_native[0] for raw in saved_native), identifier)
    require(all(m["engine_sha256"] == PINS["native"] and {n: x["sha256"] for n, x in m["inputs"].items()} == pins for m in native_modes), identifier)
    guard()
    began = utc()
    process = native.run(exe, game, timeout=5)
    ended = utc()
    guard()
    require(process["desktop_closed"] and not process["input_sent"], identifier)
    require(all((game / name).read_bytes() == raw for name, raw in inputs.items()), identifier)
    raw = (game / "emuera.log").read_bytes()
    (out / "native.log").write_bytes(raw)
    native_lines = lines(raw)
    streams = {"native": native_lines, "saved_native": lines(saved_native[0])}
    records = {"native": {"started_utc": began, "finished_utc": ended, "process": process,
                          "log_sha256": sha(raw), "saved_sha256": sha(saved_native[0]),
                          "byte_match": raw == saved_native[0]}}
    for side in ("release", "candidate"):
        start = utc()
        result = observe(getattr(args, side), ["-I"], inputs, scratch)
        records[side] = {"started_utc": start, "finished_utc": utc(), "exit_code": result.returncode,
                         "stdout_sha256": sha(result.stdout), "stderr_sha256": sha(result.stderr)}
        (out / f"{side}.stdout").write_bytes(result.stdout)
        (out / f"{side}.stderr").write_bytes(result.stderr)
        streams[side] = lines(result.stdout)
        if side == "release":
            require(result.returncode == historical_cli["exit_code"] and result.stdout == saved_cli["stdout"]
                    and result.stderr == saved_cli["stderr"], f"{identifier}: archived CLI streams")
    observations = {}
    for cid, ref in cases.items():
        row = original["cases"][int(ref["case_pointer"].rsplit("/", 1)[1])]
        require((row["case_id"], row["verdict"]) == (cid, ref["verdict"]), cid)
        if cid.startswith("SPRITEABSENT_"):
            chosen = {side: [line for line in content if line.startswith("AFTER=") or line == "DONE"]
                      for side, content in streams.items()}
            require(chosen["native"] == ["AFTER=0", "DONE"], cid)
            scope = "Missing resource return value and continuation"
        else:
            markers = [entry["marker"] if isinstance(entry, dict) else entry for entry in row["conditions"]]
            chosen = {side: select(content, markers) for side, content in streams.items()}
            require(markers and len(chosen["native"]) == len(markers), cid)
            scope = "Selected numeric result and evaluation-order markers"
        require(chosen["native"] == chosen["saved_native"] == chosen["candidate"], cid)
        observations[cid] = {"historical_verdict": row["verdict"], "observation_scope": scope,
                             "markers": chosen, "release_match": chosen["release"] == chosen["native"]}
    print(identifier, len(cases), records["native"]["byte_match"], flush=True)
    return {"input_sha256": pins, "source_index": batch["source"], "source_batch_pointer": batch["pointer"],
            "original_cli_invocation_sha256": historical_cli["source_receipt_sha256"],
            "original_cli_input_hashes_recorded": False, "original_cli_streams_and_exit_match": True,
            "run_directory": out.name, "runs": records, "cases": observations}


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("survey", "native", "release", "candidate", "lock", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--survey-sha256", required=True)
    parser.add_argument("--candidate-sha256", default=PINS["candidate"])
    args = parser.parse_args()
    engine_pins = {**PINS, "candidate": args.candidate_sha256.lower()}
    for name, expected in {"survey": args.survey_sha256.lower(), **engine_pins}.items():
        actual = getattr(args, name).resolve(strict=True)
        require(actual.is_file() and file_hash(actual) == expected, name)
        setattr(args, name, actual)
    args.lock = args.lock.resolve(strict=True)
    args.out = args.out.resolve()
    args.out.mkdir()
    results = {}
    with ZipFile(args.survey) as archive, TemporaryDirectory(prefix="survey-invocation-") as temp:
        read = read_archive(archive)
        scratch = Path(temp)
        harness = scratch / "harness"
        harness.mkdir()
        for name in ("harness.py", "native.py", "validator.py", "audit.py", "core.py"):
            (harness / name).write_bytes(read(f"harness/{name}"))
        sys.path.insert(0, str(harness))
        from harness import check_lock, shared_lock, wait_for_native_absence
        import native
        sys.path.pop(0)
        book = json.loads(read(f"{EVIDENCE}/grouped-launch-index.json"))
        index = json.loads(read(f"{EVIDENCE}/index.json"))
        groups = defaultdict(dict)
        for cid, entry in index["cases"].items():
            if entry["source_scope"] == "archived_invocation_without_input_hashes":
                ref = book["cases"][cid]
                groups[ref["batch"]][cid] = ref
        require(len(groups) == 11 and sum(map(len, groups.values())) == 23, "case inventory")
        with shared_lock(args.lock) as nonce:
            def guard():
                check_lock(args.lock, nonce)
                for attempt in range(3):
                    try:
                        occupied = wait_for_native_absence()
                    except TimeoutExpired:
                        if attempt == 2:
                            raise
                        print("Native process query timed out; retrying before taking any action.", flush=True)
                        continue
                    require(not occupied, "Another Emuera process is active.")
                    break
            for ident, group in groups.items():
                results[ident] = run_batch(ident, group, book, read, args, scratch, native, guard)
    all_cases = [case for batch in results.values() for case in batch["cases"].values()]
    receipt = {"survey_sha256": args.survey_sha256.lower(), "engine_sha256": engine_pins, "python": sys.version, "platform": sys.platform,
               "run_id": args.out.name, "scope": "Fresh three-engine runs with retained Native fixture and config. The archived CLI invocation does not bind its actual input hashes.",
               "counts": {"cases": len(all_cases), "batches": len(results),
                          "native_raw_log_matches": sum(b["runs"]["native"]["byte_match"] for b in results.values()),
                          "release_marker_matches": sum(c["release_match"] for c in all_cases),
                          "candidate_marker_matches": len(all_cases)}, "batches": results}
    (args.out / "readback.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8", newline="\n")
    print(receipt["counts"])


if __name__ == "__main__":
    main()


