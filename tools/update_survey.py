"""Rebuild or verify the offline survey from its checked-in records."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "survey_browser"))
import build_case_history
import build_survey_browser
import case_database
import file_set_manifest
from compatibility_records import load


def refresh(root, check):
    load(root)
    outputs = (
        ("docs/survey-browser.html", build_survey_browser.build(root)),
        ("compatibility/case-history.html", build_case_history.build(root, build_case_history.MAX_TEXT, True)),
    )
    for name, output in outputs:
        path = root / name
        if check:
            if path.read_bytes() != output:
                raise ValueError(f"stale generated file: {name}")
        else:
            staging = path.with_suffix(".html.tmp")
            staging.write_bytes(output)
            staging.replace(path)
    return [name for name, _ in outputs]


def refresh_manifest(root, check, tracked):
    relative = "manifests/public-file-set.json"
    manifest = root / relative
    roots = file_set_manifest.canonical_roots({"repo": str(root)})
    path, location = file_set_manifest.manifest_location(manifest, roots)
    if tracked:
        names = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).decode("utf-8").split("\0")
        entries = []
        for name in sorted(set(names) - {"", relative}):
            name = file_set_manifest.safe_relative(name)
            item = file_set_manifest.check_path_components(root / name)
            size, digest = file_set_manifest.file_hash(item, item.lstat())
            entries.append({"root": "repo", "path": name, "size": size, "sha256": digest})
    else:
        entries = file_set_manifest.inventory(roots, location)
    document = {"schema": file_set_manifest.SCHEMA, "roots": ["repo"],
                "manifest_location": location, "files": entries}
    file_set_manifest.validate_envelope(document, roots, location, path)
    raw = (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if check:
        if path.read_bytes() != raw:
            raise ValueError("stale public file manifest")
    else:
        staging = path.with_suffix(".json.tmp")
        staging.write_bytes(raw)
        staging.replace(path)
    return len(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--tracked", action="store_true", help="use the Git index as the release inventory")
    parser.add_argument("--database", type=Path, help="write a fresh search database")
    args = parser.parse_args()
    root = args.root.resolve()
    if args.database and args.database.resolve().is_relative_to(root):
        parser.error("Place the generated database outside the survey working tree")
    try:
        outputs = refresh(root, args.check)
        files = refresh_manifest(root, args.check, args.tracked)
        database = case_database.build_database(root, args.database) if args.database else None
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"survey: {exc}\n")
    print(json.dumps({"generated": outputs, "manifest_files": files, "database": database}))


if __name__ == "__main__":
    main()
