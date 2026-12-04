"""Rebuild the release test assets from the two named official source ZIPs."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INVENTORIES = ROOT / "cases/regression-inventories"
SOURCES = {
    "3.1.0": ("0ed9d302943f85d6b09d87e3a9087ddd44a346082c7b8583c8cadd0c3fbf20b6",
              "0774be7754c861ad67930548a8cbb3746b7a41dfa7b12a362f9928b770ac9d1c"),
    "3.2.0": ("16ad19e0537d03708159fe96b97581b17a641c95075df2c0573cf72bef37fa5f",
              "2e06e83a32eb12425c58f04f552d41ec2a02de3eb7ada7079168f59616d32bca"),
}
BASELINE_SHA = "19100abc1316c3240e0657ce6c2f3d803ca6a6cd4712e2a32254d36ecc7d360c"
SCOPE = "tests/fixtures/public_suite/test-scope-native56-v2.json"
ADDED = "tests/fixtures/public_suite/release-3.2.0-additions.json"
RUNNER = "tools/run_final_tests_r47.py"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode())

def build(source_paths):
    blobs = {}
    external = {}
    layouts = {}
    engines = {}
    baseline = ROOT / "cases/regression-baseline.zip"
    if sha(baseline.read_bytes()) != BASELINE_SHA:
        raise ValueError("Different Survey regression baseline")
    with ZipFile(baseline) as archive:
        for name in archive.namelist():
            if name != "index.json":
                external[sha(archive.read(name))] = ["survey", name]
    for (version, (source_sha, engine_sha)), path in zip(SOURCES.items(), source_paths, strict=True):
        if sha(path.read_bytes()) != source_sha:
            raise ValueError("Wrong source archive for " + version)
        with ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        if sha(files["PyEmuera.pyz"]) != engine_sha:
            raise ValueError("Source/runtime mismatch")
        with ZipFile(io.BytesIO(files["PyEmuera.pyz"])) as engine:
            for name in engine.namelist():
                if name in files and engine.read(name) == files[name]:
                    external.setdefault(sha(files[name]), ["engine", name])
        members = {name: sha(data) for name, data in files.items()}
        layouts[version] = members
        for name, data in files.items():
            digest = members[name]
            if name == "PyEmuera.pyz":
                continue
            if name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "THIRD_PARTY_MS_NLS_NOTICE_ja.md") or name.startswith("licenses/"):
                if external.get(digest, [None])[0] != "notice":
                    rel = "notices/" + version + "/" + name
                    target = HERE / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                    external[digest] = ["notice", rel]
            blobs.setdefault(digest, data)
        scope = json.loads(files[SCOPE])
        additions = json.loads(files.get(ADDED, b"[]"))
        ids = sorted(scope["release_ids"] + additions)
        if len(set(ids)) != len(ids) or set(scope["characterization_ids"]) & set(ids):
            raise ValueError("Overlapping release ID sets")
        inventory = {"schema": "pyemuera.release-inventory.v1", "version": version,
                     "engine_sha256": engine_sha, "source_zip_sha256": source_sha,
                     "suite": "release", "runner": RUNNER, "runner_sha256": members[RUNNER],
                     "scope_manifest_sha256": members[SCOPE], "release_additions_sha256": members.get(ADDED),
                     "count": len(ids), "characterization_excluded": len(scope["characterization_ids"]), "test_ids": ids}
        out = INVENTORIES / (version + ".json")
        dump(out, inventory)
        engines[engine_sha] = {"version": version, "count": len(ids), "inventory": out.name, "inventory_sha256": sha(out.read_bytes())}
    # A shared digest can occur in only one runtime. Use the engine reference only
    # when it is available in every version whose stage contains that digest.
    for version, path in zip(SOURCES, source_paths, strict=True):
        with ZipFile(path) as z, ZipFile(io.BytesIO(z.read("PyEmuera.pyz"))) as engine:
            for digest in set(layouts[version].values()):
                if digest in external and external[digest][0] == "engine":
                    name = external[digest][1]
                    if name not in engine.namelist() or sha(engine.read(name)) != digest:
                        del external[digest]
    with ZipFile(HERE/"objects.zip", "w") as archive:
        for digest in sorted(blobs.keys() - external.keys()):
            info = ZipInfo(digest)
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, blobs[digest])
    first, second = layouts.values()
    shared = {k: v for k, v in first.items() if second.get(k) == v}
    dump(HERE/"layout.json", {"common": shared, "versions": {
        v: {k: h for k, h in layout.items() if k not in shared} for v, layout in layouts.items()},
        "sources": {k: external[k] for k in sorted(blobs.keys() & external.keys())}})
    index = INVENTORIES / "index.json"
    if index.is_file():
        registered = json.loads(index.read_bytes())["engines"]
        engines.update({pin: row for pin, row in registered.items() if pin not in engines})
    dump(index, {"schema": "pyemuera.release-inventories.v1", "engines": engines,
         "objects_sha256": sha((HERE/"objects.zip").read_bytes()), "layout_sha256": sha((HERE/"layout.json").read_bytes()),
         "survey_baseline_sha256": BASELINE_SHA})
    print({v["version"]: v["count"] for v in engines.values()}, "stored objects", len(blobs.keys() - external.keys()))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_31", type=Path)
    parser.add_argument("source_32", type=Path)
    args = parser.parse_args()
    build((args.source_31, args.source_32))
