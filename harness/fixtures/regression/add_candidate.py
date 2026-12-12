"""Register the formal IDs and source bytes from a pinned 3.2.0 candidate."""
import argparse
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import build_assets as assets


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode()


def install(path, raw):
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"Existing registration differs: {path.name}")
    else:
        with path.open("xb") as f:
            f.write(raw)


def source_delta(raw, index, engine_sha, *, member_names=None):
    layout_raw = (assets.HERE / "layout.json").read_bytes()
    if assets.sha(layout_raw) != index["layout_sha256"]:
        raise ValueError("Historical layout differs")
    old_sources = json.loads(layout_raw)["sources"]
    object_raw = (assets.HERE / "objects.zip").read_bytes()
    if assets.sha(object_raw) != index["objects_sha256"]:
        raise ValueError("Historical object archive differs")
    delta = io.BytesIO()
    members, sources, new_objects = {}, {}, {}
    with ZipFile(io.BytesIO(object_raw)) as objects:
        available = set(objects.namelist())
    with ZipFile(io.BytesIO(raw)) as archive:
        pyz = archive.read("PyEmuera.pyz")
        if assets.sha(pyz) != engine_sha:
            raise ValueError("Product source and runtime differ")
        with ZipFile(io.BytesIO(pyz)) as engine:
            embedded = {assets.sha(engine.read(name)): name for name in engine.namelist()}
        for name in archive.namelist() if member_names is None else member_names:
            if name in members:
                raise ValueError(f"Duplicate member: {name}")
            data = archive.read(name)
            pin = members[name] = assets.sha(data)
            if name == "PyEmuera.pyz":
                continue
            ref = old_sources.get(pin)
            if ref and ref[0] in ("survey", "notice"):
                sources[pin] = ref
            elif pin in embedded:
                sources[pin] = ["engine", embedded[pin]]
            elif pin not in available:
                new_objects[pin] = data
                sources[pin] = ["candidate", pin]
    with ZipFile(delta, "w") as zipped:
        entries = {"layout.json": encoded({"members": members, "sources": sources}), **new_objects}
        for name in sorted(entries):
            info = ZipInfo(name)
            info.compress_type = ZIP_DEFLATED
            zipped.writestr(info, entries[name])
    return members, delta.getvalue()


def register(source, source_sha, engine_sha, supersedes=None):
    if not all(re.fullmatch(r"[0-9a-f]{64}", h) for h in (source_sha, engine_sha)):
        raise ValueError("Expected complete lower-case SHA-256 values")
    index_path = assets.INVENTORIES / "index.json"
    original = index_path.read_bytes()
    index = json.loads(original)
    raw = source.read_bytes()
    if assets.sha(raw) != source_sha:
        raise ValueError("Wrong product source ZIP SHA-256")
    members, delta = source_delta(raw, index, engine_sha)
    with ZipFile(io.BytesIO(raw)) as archive:
        scope = json.loads(archive.read(assets.SCOPE))
        ids = sorted(scope["release_ids"] + json.loads(archive.read(assets.ADDED)))
        if len(set(ids)) != len(ids) or set(ids) & set(scope["characterization_ids"]):
            raise ValueError("Overlapping formal ID sets")
    stem = "3.2.0-" + engine_sha
    previous = index["engines"].get(engine_sha)
    history = {}
    if previous:
        registered_raw = (assets.INVENTORIES / previous["inventory"]).read_bytes()
        if assets.sha(registered_raw) != previous["inventory_sha256"]:
            raise ValueError("Registered inventory digest differs")
        registered = json.loads(registered_raw)
        active_sha = registered["source_zip_sha256"]
        history = dict(previous.get("previous_sources", {}))
        if source_sha != active_sha:
            if supersedes != active_sha or source_sha in history:
                raise ValueError("Specify the current source SHA to advance its registration")
            if set(registered["test_ids"]).difference(ids):
                raise ValueError("A newer source for the same zipapp would remove formal IDs")
            history[active_sha] = {k: v for k, v in previous.items() if k != "previous_sources"}
        if history:
            stem = "3.2.0-source-" + source_sha
    elif supersedes:
        raise ValueError("No existing registration to supersede")
    fixture = stem + ".zip"
    inventory = stem + ".json"
    contents = encoded({
        "schema": "pyemuera.release-inventory.v1", "version": "3.2.0",
        "engine_sha256": engine_sha, "source_zip_sha256": source_sha, "suite": "release",
        "runner": assets.RUNNER, "runner_sha256": members[assets.RUNNER],
        "scope_manifest_sha256": members[assets.SCOPE], "release_additions_sha256": members[assets.ADDED],
        "count": len(ids), "characterization_excluded": len(scope["characterization_ids"]), "test_ids": ids,
    })
    entry = {"version": "3.2.0", "count": len(ids), "inventory": inventory,
             "inventory_sha256": assets.sha(contents), "fixture": fixture,
             "fixture_sha256": assets.sha(delta)}
    if history:
        entry["previous_sources"] = history
    if previous and source_sha == active_sha and previous != entry:
        raise ValueError("Engine already has a different registration")
    install(assets.HERE / fixture, delta)
    install(assets.INVENTORIES / inventory, contents)
    if index["engines"].get(engine_sha) != entry:
        index["engines"][engine_sha] = entry
        if index_path.read_bytes() != original:
            raise ValueError("Inventory index changed during registration")
        stage = index_path.with_suffix(".tmp")
        with stage.open("xb") as f:
            f.write(encoded(index))
        stage.replace(index_path)
    return entry


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--pyz-sha256", required=True)
    parser.add_argument("--supersedes", help="current source ZIP SHA when updating the same pyz")
    args = parser.parse_args()
    print(json.dumps(register(args.source, args.source_sha256, args.pyz_sha256, args.supersedes), indent=2))
