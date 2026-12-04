"""Register, list and restore two distinct zipapps that both report 3.2.0."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "harness/fixtures/regression"), str(ROOT / "harness/playlists"), str(ROOT / "tools")]
import add_candidate
import build_assets
import regression
import replay_survey


def archive(members):
    buf = io.BytesIO()
    with ZipFile(buf, "w") as output:
        for name, data in members.items():
            output.writestr(name, data)
    return buf.getvalue()


class BuildIdentityTests(unittest.TestCase):
    def test_two_builds_and_existing_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "harness/fixtures/regression"
            books = root / "cases/regression-inventories"
            assets.mkdir(parents=True)
            books.mkdir(parents=True)
            sha = lambda data: hashlib.sha256(data).hexdigest()
            old = b"an older build"
            first = {"version": "3.2.0", "count": 1, "inventory": "old.json"}
            layout = json.dumps({"versions": {"3.2.0": {}}, "common": {}, "sources": {}}).encode()
            (assets / "layout.json").write_bytes(layout)
            (assets / "objects.zip").write_bytes(archive({sha(b"reused"): b"reused"}))
            base = archive({})
            (root / "cases/regression-baseline.zip").write_bytes(base)
            index = {"engines": {sha(old): first}, "layout_sha256": sha(layout),
                     "objects_sha256": sha((assets / "objects.zip").read_bytes()), "survey_baseline_sha256": sha(base)}
            index_path = books / "index.json"
            index_path.write_text(json.dumps(index), encoding="utf8")
            pyz = archive({"pyemuera/version.py": b"from pyz", "__main__.py": b""})
            engine = root / "PyEmuera.pyz"
            engine.write_bytes(pyz)
            files = {"PyEmuera.pyz": pyz, build_assets.RUNNER: b"reused", "pyemuera/version.py": b"from pyz",
                     build_assets.SCOPE: b'{"release_ids":["tests.old"],"characterization_ids":["tests.other"]}',
                     build_assets.ADDED: b'["tests.new"]'}
            source = root / "source.zip"
            source.write_bytes(archive(files))
            for name in ["cases", "syntax", "supplemental-items", "supplemental-modes"]:
                (root / "cases" / (name + ".jsonl")).write_bytes(b"{}\n")
            with patch.multiple(build_assets, HERE=assets, INVENTORIES=books), patch.multiple(
                    regression, ROOT=root, ASSETS=assets, INVENTORIES=books), patch.object(replay_survey, "ROOT", root):
                with self.assertRaisesRegex(ValueError, "source and runtime differ"):
                    add_candidate.register(source, sha(source.read_bytes()), sha(old))
                self.assertEqual(json.loads(index_path.read_bytes()), index)
                add_candidate.register(source, sha(source.read_bytes()), sha(pyz))
                add_candidate.register(source, sha(source.read_bytes()), sha(pyz))
                current = json.loads(index_path.read_bytes())
                self.assertEqual(current["engines"][sha(old)], first)
                counts = replay_survey.list_playlists()["regression"]
                self.assertEqual(counts, {"3.2.0@" + sha(old): 1, "3.2.0@" + sha(pyz): 2})
                inv = regression.select(engine, current)
                self.assertEqual(inv["test_ids"], ["tests.new", "tests.old"])
                stage = root / "stage"
                self.assertEqual(regression.prepare(engine, inv, current, stage), len(files))
                self.assertEqual({p.relative_to(stage).as_posix(): p.read_bytes()
                                  for p in stage.rglob("*") if p.is_file()}, files)
                original_sha = inv["source_zip_sha256"]
                initial_entry = current["engines"][sha(pyz)]
                files["reference_gui.py"] = b"corrected hover priority"
                files["tests/test_hover.py"] = b"overlap case"
                files[build_assets.ADDED] = b'["tests.new","tests.hover"]'
                source.write_bytes(archive(files))
                new_sha = sha(source.read_bytes())
                with self.assertRaisesRegex(ValueError, "current source SHA"):
                    add_candidate.register(source, new_sha, sha(pyz))
                add_candidate.register(source, new_sha, sha(pyz), supersedes=original_sha)
                add_candidate.register(source, new_sha, sha(pyz))
                updated = json.loads(index_path.read_bytes())
                selected = regression.select(engine, updated)
                self.assertEqual(selected["test_ids"], ["tests.hover", "tests.new", "tests.old"])
                self.assertEqual(selected["source_zip_sha256"], new_sha)
                self.assertEqual(updated["engines"][sha(pyz)]["previous_sources"][original_sha], initial_entry)
                self.assertEqual(sha((books / initial_entry["inventory"]).read_bytes()), initial_entry["inventory_sha256"])
                previous = regression.select(engine, updated, original_sha)
                self.assertEqual(previous, inv)
                historical_stage = root / "historical"
                regression.prepare(engine, previous, updated, historical_stage)
                self.assertFalse((historical_stage / "reference_gui.py").exists())
                with self.assertRaisesRegex(ValueError, "Unknown source"):
                    regression.select(engine, updated, "0" * 64)
                release = root / "distribution"
                regression.prepare(engine, selected, updated, release)
                self.assertEqual({p.relative_to(release).as_posix(): p.read_bytes()
                                  for p in release.rglob("*") if p.is_file()}, files)
                files[build_assets.ADDED] = b'["tests.hover"]'
                source.write_bytes(archive(files))
                with self.assertRaisesRegex(ValueError, "remove formal IDs"):
                    add_candidate.register(source, sha(source.read_bytes()), sha(pyz), supersedes=new_sha)
                self.assertEqual(json.loads(index_path.read_bytes()), updated)



if __name__ == "__main__":
    unittest.main()
