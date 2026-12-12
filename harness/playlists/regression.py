"""Replay the exact formal release suite associated with an official PyEmuera zipapp."""
import argparse
from contextlib import ExitStack
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "harness/fixtures/regression"
INVENTORIES = ROOT / "cases/regression-inventories"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def load(path, expected=None):
    data = path.read_bytes()
    if expected is not None and digest(data) != expected:
        raise ValueError("Wrong SHA-256 for " + path.name)
    return data

def dump(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())

def select(engine, index, source_sha=None, *, inventories=None):
    inventories = INVENTORIES if inventories is None else inventories
    sha = digest(engine.read_bytes())
    entry = index["engines"].get(sha)
    if entry is None:
        raise ValueError("Unknown engine SHA-256 " + sha + ". Supported engines: "
                         + ", ".join(v["version"] + " " + h for h, v in index["engines"].items()))
    entry = entry.get("previous_sources", {}).get(source_sha, entry)
    inv = json.loads(load(inventories / entry["inventory"], entry["inventory_sha256"]))
    if source_sha is not None and inv["source_zip_sha256"] != source_sha:
        raise ValueError("Unknown source ZIP SHA-256 for this zipapp: " + source_sha)
    ids = inv["test_ids"]
    if (inv["engine_sha256"] != sha or inv["version"] != entry["version"] or
            entry["count"] != len(ids) or ids != sorted(set(ids))):
        raise ValueError("Release inventory is inconsistent")
    return inv

def safe_child(root, name):
    parts = PurePosixPath(name).parts
    if not parts or name != "/".join(parts) or "\\" in name or ":" in name or ".." in parts or parts[0] == "/":
        raise ValueError("Invalid archive path: " + name)
    return root.joinpath(*parts)

def prepare(engine, inventory, index, stage, *, fixtures=None):
    fixtures = ASSETS if fixtures is None else fixtures
    layout = json.loads(load(ASSETS / "layout.json", index["layout_sha256"]))
    archives = {"object": ASSETS / "objects.zip", "survey": ROOT / "cases/regression-baseline.zip",
                "engine": engine}
    load(archives["object"], index["objects_sha256"])
    load(archives["survey"], index["survey_baseline_sha256"])
    with ExitStack() as stack:
        zipped = {k: stack.enter_context(ZipFile(p)) for k, p in archives.items()}
        entry = index["engines"][inventory["engine_sha256"]]
        entry = entry.get("previous_sources", {}).get(inventory["source_zip_sha256"], entry)
        if "fixture" in entry:
            data = load(safe_child(fixtures, entry["fixture"]), entry["fixture_sha256"])
            zipped["candidate"] = stack.enter_context(ZipFile(io.BytesIO(data)))
            candidate = json.loads(zipped["candidate"].read("layout.json"))
            members, sources = candidate["members"], candidate["sources"]
        else:
            members = {**layout["common"], **layout["versions"][inventory["version"]]}
            sources = layout["sources"]
        for name, required in members.items():
            if name == "PyEmuera.pyz":
                data = load(engine, inventory["engine_sha256"])
            else:
                kind, key = sources.get(required, ("object", required))
                data = load(safe_child(ASSETS, key)) if kind == "notice" else zipped[kind].read(key)
            if digest(data) != required:
                raise ValueError("Different release member: " + name)
            target = safe_child(stage, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        for name in zipped["engine"].namelist():
            if name.startswith("pyemuera/") and name.endswith(".py"):
                load(safe_child(stage, name), digest(zipped["engine"].read(name)))
    load(stage / inventory["runner"], inventory["runner_sha256"])
    return len(members)


def compare_source_tree(stage, source_zip, source_sha):
    """Compare all restored paths and bytes against the pinned source ZIP."""
    expected = {}
    folded = set()
    with ZipFile(io.BytesIO(load(source_zip, source_sha))) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            name = info.filename
            safe_child(stage, name)
            if name.casefold() in folded:
                raise ValueError("Duplicate or colliding source ZIP member: " + name)
            folded.add(name.casefold())
            expected[name] = digest(archive.read(info))
    paths = {p.relative_to(stage).as_posix(): p for p in stage.rglob("*") if p.is_file()}
    if paths.keys() != expected.keys():
        raise ValueError("Restored and source ZIP file lists differ")
    for name, path in paths.items():
        load(path, expected[name])
    return len(paths)

def run(engine, inv, index, output):
    stage = output / "stage"
    temp = output / "tmp"
    temp.mkdir(parents=True)
    count = prepare(engine, inv, index, stage)
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith(("PYEMUERA_", "PYTHON"))
           and k.upper() not in ("DEEPL_AUTH_KEY", "OPENAI_API_KEY")}
    env.update(TMP=str(temp), TEMP=str(temp), TMPDIR=str(temp), PYTHONUTF8="1",
               PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")
    pyz = stage / "PyEmuera.pyz"
    raw = output / "official.json"
    command = [sys.executable, "-B", "-S", "-X", "utf8", str(stage/inv["runner"]),
               "--pyz", str(pyz), "--suite", "release", "--out", str(raw)]
    print(f"Running PyEmuera {inv['version']} release ({inv['count']} IDs)", flush=True)
    with (output/"runner.stdout").open("wb") as stdout, (output/"runner.stderr").open("wb") as stderr:
        rc = subprocess.run(command, cwd=stage, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, env=env).returncode
    if not raw.is_file():
        raise ValueError(f"Official runner ended with {rc} before writing results (see {output/'runner.stderr'})")
    r = json.loads(raw.read_bytes())
    expected = set(inv["test_ids"])
    if (r["pyz_sha256"] != inv["engine_sha256"] or r["version"] != inv["version"] or
            r["suite"] != "release" or r["testsRun"] != len(expected) or
            len(r["test_ids"]) != len(expected) or set(r["test_ids"]) != expected or
            set(r["results"]) != expected or r["scope_manifest_sha256"] != inv["scope_manifest_sha256"] or
            r.get("release_additions_sha256") != inv["release_additions_sha256"] or
            Path(r["origin"]).resolve() != (pyz / "pyemuera/__init__.py").resolve()):
        raise ValueError("Official result does not match its version-specific release inventory")
    load(pyz, inv["engine_sha256"])
    load(engine, inv["engine_sha256"])
    with (output/"cases.jsonl").open("w", encoding="utf8", newline="\n") as stream:
        for test_id in inv["test_ids"]:
            stream.write(json.dumps({"test_id": test_id, **r["results"][test_id]}, ensure_ascii=False)+"\n")
    summary = {"schema":"pyemuera.release-replay.v1", "version":inv["version"], "engine_sha256":inv["engine_sha256"],
               "suite":"release", "test_count":len(expected), "release_source_zip_sha256":inv["source_zip_sha256"],
               "runner_sha256":inv["runner_sha256"], "restored_source_members":count, "outcome_counts":r["outcome_counts"],
               "skips":{k:v["reason"] for k,v in r["results"].items() if v["outcome"]=="SKIP"},
               "official_exit":rc, "elapsed_seconds":r["elapsed_seconds"], "python":r["python"],
               "official_results":"official.json", "case_results":"cases.jsonl"}
    dump(output/"summary.json", summary)
    print(json.dumps(summary["outcome_counts"]), flush=True)
    return r, rc

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="new directory; existing paths are refused")
    parser.add_argument("--source-sha256", help="explicit source revision for --engine (default: distributed source)")
    parser.add_argument("--source-zip", type=Path, help="with --restore-only, verify all restored bytes against this source ZIP")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--restore-only", action="store_true", help="restore the registered source tree and stop before running tests")
    options.add_argument("--baseline", type=Path, help="optional second pinned pyz (runs its own release suite)")
    args = parser.parse_args()
    if args.source_zip and not args.restore_only:
        parser.error("--source-zip requires --restore-only")
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or later is required")
    index = json.loads(load(INVENTORIES/"index.json"))
    engine = args.engine.resolve(strict=True)
    inv = select(engine, index, args.source_sha256)
    baseline = args.baseline.resolve(strict=True) if args.baseline else None
    other = select(baseline, index) if baseline else None
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    if args.restore_only:
        count = prepare(engine, inv, index, output / "stage")
        restored = {"engine_sha256": inv["engine_sha256"], "source_zip_sha256": inv["source_zip_sha256"],
                    "restored_source_members": count, "formal_ids": inv["count"]}
        if args.source_zip:
            verified = compare_source_tree(output / "stage", args.source_zip, inv["source_zip_sha256"])
            restored["source_zip_members_verified"] = verified
        dump(output / "restoration.json", restored)
        return 0
    current, status = run(engine, inv, index, output)
    if other:
        if other["source_zip_sha256"] == inv["source_zip_sha256"] and other["engine_sha256"] == inv["engine_sha256"]:
            previous, prev_status = current, status
        else:
            previous, prev_status = run(baseline, other, index, output/"baseline")
        a, b = previous["results"], current["results"]
        dump(output/"comparison.json", {"baseline_sha256":other["engine_sha256"], "engine_sha256":inv["engine_sha256"],
             "baseline_source_zip_sha256":other["source_zip_sha256"], "source_zip_sha256":inv["source_zip_sha256"],
             "only_baseline":sorted(a.keys()-b.keys()), "only_engine":sorted(b.keys()-a.keys()),
             "common_count":len(a.keys() & b.keys()), "changed_outcomes":{
                 k: {"baseline":a[k]["outcome"], "engine":b[k]["outcome"]} for k in sorted(a.keys() & b.keys())
                 if a[k]["outcome"] != b[k]["outcome"]}})
        status = status or prev_status
    return status

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(str(exc))
