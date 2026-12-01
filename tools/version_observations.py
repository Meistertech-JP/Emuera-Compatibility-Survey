#!/usr/bin/env python3
"""Version-aware case/run index over published Emuera compatibility evidence.

The index in compatibility/runs.jsonl binds each recorded case/run of the
published version-specific evidence collections to its recorded engine identity,
original paths, and source pointers. The historical import is replayed by
import_legacy_version_observations.py. Register new version observations through
compatibility/records.jsonl.

Usage:
  python -B tools/version_observations.py validate
  python -B tools/version_observations.py dump --case CASE_ID
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import stat
import sys

ROW_SCHEMA = "emuera-compatibility-run-index/1"
ENGINES_SCHEMA = "emuera-compatibility-engines/1"
INDEX_REL = "compatibility/runs.jsonl"
ENGINES_REL = "compatibility/engines.json"

NATIVE = "Emuera1824+v24"
PY300 = "PyEmuera 3.0.0"
PY310 = "PyEmuera 3.1.0.dev1"
NATIVE_SHA = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
PY300_SHA = "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"

FRESH_RUN = "fresh_run"
ARCHIVED_OBSERVATION = "archived_observation"
SAVED_PROJECTION = "saved_projection"
VM_REPLAY = "vm_replay"
SAVED_RUN = "saved_run"
RECORDED_VALUE = "recorded_value"

ROW_KEYS = (
    "row_schema", "row_id", "case_id", "collection", "side",
    "recorded_as", "engine", "engine_kind", "engine_sha256", "engine_label",
    "evidence_path", "source_pointer", "original_paths", "pointers",
    "scope", "historical_verdict", "details",
)


class IndexError_(Exception):
    """Raised when the run index or its evidence is inconsistent."""


def demand(condition, message):
    if not condition:
        raise IndexError_(message)


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise IndexError_("duplicate JSON key: %s" % key)
        result[key] = value
    return result


def _reject_constant(_):
    raise IndexError_("non-finite JSON value")


def _loads(data):
    return json.loads(data, object_pairs_hook=_pairs, parse_constant=_reject_constant)


def _safe_path(root, relative):
    """Resolve a repo-relative path, rejecting links and escapes."""
    demand(isinstance(relative, str) and relative, "unsafe path")
    parts = relative.replace("\\", "/").split("/")
    demand(all(p not in ("", ".", "..") for p in parts), "unsafe path: %s" % relative)
    path = root
    for part in [None, *parts]:
        if part is not None:
            path = path / part
        try:
            info = path.lstat()
        except FileNotFoundError:
            return None
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) &
                getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
            raise IndexError_("link or reparse point: %s" % relative)
    if not path.resolve().is_relative_to(root.resolve()):
        raise IndexError_("path escapes root: %s" % relative)
    return path


def _digest_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_pointer(data, pointer):
    demand(isinstance(pointer, str) and pointer.startswith("/"), "bad JSON pointer")
    value = data
    for raw in pointer[1:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            demand(token.isdigit(), "list index expected in pointer: %s" % pointer)
            index = int(token)
            demand(0 <= index < len(value), "pointer out of range: %s" % pointer)
            value = value[index]
        elif isinstance(value, dict):
            demand(token in value, "missing pointer key: %s" % pointer)
            value = value[token]
        else:
            raise IndexError_("pointer traverses a scalar: %s" % pointer)
    return value


def load_engines(root):
    path = _safe_path(root, ENGINES_REL)
    demand(path is not None, "missing %s" % ENGINES_REL)
    engines = _loads(path.read_bytes())
    demand(engines.get("schema") == ENGINES_SCHEMA, "engine schema mismatch")
    table = {}
    for engine in engines["engines"]:
        for build in engine["builds"]:
            demand(build["sha256"] not in table, "duplicate engine sha256")
            table[build["sha256"]] = engine["engine"]
    return engines, table


def _read_rows(root, index_path=None):
    path = index_path or _safe_path(root, INDEX_REL)
    demand(path is not None, "missing %s" % INDEX_REL)
    text = path.read_text(encoding="utf-8")
    demand(text.endswith("\n"), "index must end with a newline")
    lines = text[:-1].split("\n")
    demand(lines, "index is empty")
    rows = []
    for number, line in enumerate(lines, start=1):
        demand(line, "blank JSONL line %d" % number)
        row = _loads(line.encode("utf-8"))
        demand(isinstance(row, dict), "row %d is not an object" % number)
        demand(tuple(row) == ROW_KEYS, "row %d has unexpected keys" % number)
        demand(row["row_schema"] == ROW_SCHEMA, "row %d schema mismatch" % number)
        for key in ("row_id", "case_id", "collection", "side", "recorded_as",
                    "engine", "engine_kind", "evidence_path", "source_pointer"):
            demand(isinstance(row[key], str) and row[key], "row %d bad %s" % (number, key))
        demand(isinstance(row["pointers"], list), "row %d pointers not a list" % number)
        rows.append(row)
    return rows


def iter_runs(root, verify_hashes=False):
    """Yield one dict per recorded case/run from compatibility/runs.jsonl.

    Each dict carries case_id, engine (a string such as "PyEmuera 3.1.0.dev1"),
    evidence_path, original_paths, pointers, and the collection-specific
    details. Pointer paths are checked to exist under root; pass
    verify_hashes=True to also verify every recorded SHA-256 and byte count.
    """
    root = Path(root)
    for row in _read_rows(root):
        for pointer in row["pointers"]:
            path = _safe_path(root, pointer["path"])
            demand(path is not None, "%s: missing pointer %s" % (row["row_id"], pointer["path"]))
            if verify_hashes and pointer.get("sha256"):
                demand(_digest_file(path) == pointer["sha256"],
                       "%s: sha mismatch for %s" % (row["row_id"], pointer["path"]))
            if verify_hashes and pointer.get("bytes") is not None:
                demand(path.stat().st_size == pointer["bytes"],
                       "%s: size mismatch for %s" % (row["row_id"], pointer["path"]))
        yield row


def validate(root, verify_hashes=True, index_path=None):
    root = Path(root)
    engines, table = load_engines(root)
    rows = _read_rows(root, index_path)
    counts = {}
    seen = set()
    source_cache = {}
    for row in rows:
        demand(row["row_id"] not in seen, "duplicate row_id: %s" % row["row_id"])
        seen.add(row["row_id"])
        counts[row["collection"]] = counts.get(row["collection"], 0) + 1
        demand(row["engine"] in {e["engine"] for e in engines["engines"]},
               "%s: unknown engine %s" % (row["row_id"], row["engine"]))
        if row["engine_sha256"]:
            demand(table.get(row["engine_sha256"]) == row["engine"],
                   "%s: engine sha not in table for %s" % (row["row_id"], row["engine"]))
        for relative in (row["evidence_path"], *row["original_paths"]):
            path = _safe_path(root, relative)
            demand(path is not None, "%s: missing %s" % (row["row_id"], relative))
        if row["evidence_path"] not in source_cache:
            source_path = _safe_path(root, row["evidence_path"])
            source_cache[row["evidence_path"]] = _loads(source_path.read_bytes())
        _json_pointer(source_cache[row["evidence_path"]], row["source_pointer"])
        for pointer in row["pointers"]:
            path = _safe_path(root, pointer["path"])
            demand(path is not None,
                   "%s: missing pointer %s" % (row["row_id"], pointer["path"]))
            if verify_hashes and pointer.get("sha256"):
                actual = _digest_file(path)
                demand(actual == pointer["sha256"],
                       "%s: sha mismatch for %s" % (row["row_id"], pointer["path"]))
            if pointer.get("bytes") is not None:
                demand(path.stat().st_size == pointer["bytes"],
                       "%s: size mismatch for %s" % (row["row_id"], pointer["path"]))
            if pointer.get("json_pointer"):
                target = _loads(path.read_bytes())
                _json_pointer(target, pointer["json_pointer"])
    return {"rows": len(rows), "collections": counts}


def _main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("validate", "dump", "regenerate"))
    parser.add_argument("--root", default=".", help="repository root (default: cwd)")
    parser.add_argument("--case", help="dump: filter by case_id substring")
    parser.add_argument("--engine", help="dump: filter by engine")
    parser.add_argument("--collection", help="dump: filter by collection substring")
    parser.add_argument("--limit", type=int, default=0, help="dump: stop after N rows")
    parser.add_argument("--no-hash-verify", action="store_true",
                        help="skip SHA-256 verification of pointer files")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if args.command == "regenerate":
        from import_legacy_version_observations import replay_import
        counts = replay_import(root)
        for name, count in counts:
            print("%-40s %5d" % (name, count))
        print("total %d rows" % sum(count for _, count in counts))
        summary = validate(root, verify_hashes=not args.no_hash_verify)
        print("validated %d rows over %d collections" % (
            summary["rows"], len(summary["collections"])))
        return 0
    if args.command == "validate":
        summary = validate(root, verify_hashes=not args.no_hash_verify)
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    emitted = 0
    for row in iter_runs(root, verify_hashes=not args.no_hash_verify):
        if args.case and args.case not in row["case_id"]:
            continue
        if args.engine and row["engine"] != args.engine:
            continue
        if args.collection and args.collection not in row["collection"]:
            continue
        print(json.dumps(row, ensure_ascii=False, indent=2, sort_keys=True))
        emitted += 1
        if args.limit and emitted >= args.limit:
            break
    return 0


if __name__ == "__main__":
    try:
        sys.exit(_main())
    except IndexError_ as error:
        print("version_observations: %s" % error, file=sys.stderr)
        sys.exit(2)
