"""Replay the array-range cases against fixed native observations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


ENGINE_SHA = {
    "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "current": "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff",
}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return sha256(data).hexdigest()


def run_case(case_id, files, engines, out):
    target = out / case_id
    target.mkdir()
    native = files["Emuera1824+v24 OUTPUTLOG"]
    (target / "native-archived.log").write_bytes(native)
    expected_values = [
        line for line in native.decode("utf-16").splitlines() if line.startswith("VALUE=")
    ]
    assert len(expected_values) == 1 and b"INPUT" in files["ERB"]
    cases = {}
    for side, engine in engines.items():
        folder = target / side
        erb = folder / "ERB" / (case_id + ".ERB")
        erb.parent.mkdir(parents=True)
        (folder / "CSV").mkdir()
        erb.write_bytes(files["ERB"])
        cfg = folder / "emuera.config"
        cfg.write_bytes(files["Emuera1824+v24 config"])
        args = [sys.executable, "-I", "-X", "utf8", engine, ".", "--layout", "raw", "--encoding", "auto"]
        stdin = b"0\n"
        started = stamp()
        result = subprocess.run(args, cwd=folder, input=stdin, capture_output=True, timeout=30)
        ended = stamp()
        (folder / "stdout.bin").write_bytes(result.stdout)
        (folder / "stderr.bin").write_bytes(result.stderr)
        log = folder / ".pyemuera/logs/emuera.log"
        observed = log.read_bytes() if log.is_file() else None
        lines = result.stdout.decode("utf-8").splitlines()
        cases[side] = {
            "start_utc": started,
            "end_utc": ended,
            "argv_options": args[-4:],
            "stdin_hex": stdin.hex(),
            "engine_sha256": ENGINE_SHA[side],
            "fixture_sha256": digest(erb.read_bytes()),
            "config_sha256": digest(cfg.read_bytes()),
            "exit": result.returncode,
            "values": [line for line in lines if line.startswith("VALUE=")],
            "completion_marker": "DONE" in lines,
            "native_outputlog_equal": observed == native,
            "outputlog_sha256": digest(observed) if observed is not None else None,
            "stdout_sha256": digest(result.stdout),
            "stderr_sha256": digest(result.stderr),
            "archived_public_stdout_equal": result.stdout == files["PyEmuera 3.0.0 stdout"] if side == "public" else None,
            "archived_public_stderr_equal": result.stderr == files["PyEmuera 3.0.0 stderr"] if side == "public" else None,
        }
    return {"native_outputlog_sha256": digest(native), "native_values": expected_values, "runs": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("survey", "public", "current", "out"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    opts = parser.parse_args()
    engines = {side: getattr(opts, side) for side in ENGINE_SHA}
    assert all(digest(p.read_bytes()) == ENGINE_SHA[side] for side, p in engines.items())
    survey_sha = digest(opts.survey.read_bytes())
    index_path = "evidence/case-linked-array-corrupt-outputs/index.json"
    work = {}
    with ZipFile(opts.survey) as archive:
        rows = json.loads(archive.read(index_path))["cases"]
        manifest = {item["path"]: item for item in json.loads(archive.read("manifests/public-file-set.json"))["files"]}
        for case_id, row in rows.items():
            if case_id == "LOADGLOBAL_CORRUPT_TRUNCATION_20261115":
                continue
            files = {}
            for ref in row["files"]:
                raw = archive.read(ref["path"])
                member = manifest[ref["path"]]
                assert len(raw) == ref["bytes"] == member["size"]
                assert digest(raw) == ref["sha256"] == member["sha256"]
                assert ref["label"] not in files
                files[ref["label"]] = raw
            work[case_id] = files
    assert len(work) == 20
    opts.out.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            case_id: pool.submit(run_case, case_id, files, engines, opts.out)
            for case_id, files in work.items()
        }
        results = {case_id: future.result() for case_id, future in futures.items()}
    rows = list(results.values())
    counts = {
        "cases": len(rows),
        "public_reproduced_both_streams": sum(
            row["runs"]["public"]["exit"] == 1
            and row["runs"]["public"]["archived_public_stdout_equal"]
            and row["runs"]["public"]["archived_public_stderr_equal"]
            for row in rows
        ),
        "current_matches_native_and_completes": sum(
            row["runs"]["current"]["values"] == row["native_values"]
            and row["runs"]["current"]["native_outputlog_equal"]
            and row["runs"]["current"]["completion_marker"]
            and row["runs"]["current"]["exit"] == 0
            for row in rows
        ),
    }
    report = {
        "survey_sha256": survey_sha,
        "survey_index": index_path,
        "python_version": sys.version,
        "scope": "Archived Native OUTPUTLOG, two new CLI launches per case on shared ERB and recorded Native config; no new Native run.",
        "counts": counts,
        "cases": results,
    }
    (opts.out / "readback.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(counts))
    return int(any(count != len(rows) for count in counts.values()))


if __name__ == "__main__":
    raise SystemExit(main())
