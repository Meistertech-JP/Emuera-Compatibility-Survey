"""Verify three fixed CASE289 post-fatal observations and optionally replay both pyz files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

GROUP = "evidence/case289-current-03"
INDEX = GROUP + "/index.json"
HELPER = "evidence/case289-exact-replays-188/replay.py"
PINS = {
    "3.0.0": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "3.1.0.dev1": "3db83247711c749795022a324c2d2237a882604450758be67b4cffd7f7c1b10b",
}


def digest(raw):
    return sha256(raw).hexdigest()


def verify(archive, engines=None):
    top = json.loads(archive.read(INDEX))
    fixture_helper = archive.read(HELPER)
    assert digest(fixture_helper) == top["replay_sha256"]
    verdicts = {row["case_id"]: row["scenario_verdict"]
                for row in json.loads(archive.read("results/survey.json"))["main_scenarios"]}
    assert len(top["cases"]) == 3
    replays = 0
    for case, row in top["cases"].items():
        assert row["historical_verdict"] == verdicts[case]
        values = row["selected_values"]
        source = row["fault_statement"]
        found = {}
        for ref in row["files"]:
            raw = archive.read(ref["path"])
            assert len(raw) == ref["bytes"] and digest(raw) == ref["sha256"], ref["path"]
            assert ref["label"] not in found
            found[ref["label"]] = raw
        for name, pin in row["inputs"].items():
            assert digest(found[name]) == pin
        expected_line = 21 if "READONLY" in case else 20
        assert row["fault_line"] == expected_line
        native = [found[tag].decode("utf-8-sig").splitlines() for tag in row["native_queries"]]
        assert len(native) == (4 if "SERIALIZATION" in case else 2)
        for lines in native:
            assert source in lines and any(line.startswith(f"REVIEW.ERBの{expected_line}行目") for line in lines)
            assert any("|".join(f"{key}={value}" for key, value in values.items()) in line for line in lines)
            assert "エラー内容：" + row["native_diagnostic_body"] in lines
        assert set(row["runs"]) == set(PINS)
        for version, recorded in row["runs"].items():
            assert recorded["engine_sha256"] == PINS[version]
            raw = found["PyEmuera " + version]
            assert digest(raw) == recorded["stdout_sha256"]
            parsed = json.loads(raw)
            assert parsed["selected_post_error_values"] == values and parsed["matches_supported_native_values"]
            assert parsed["diagnostic"]["line"] == expected_line and parsed["diagnostic"]["file"] == "REVIEW.ERB"
            assert parsed["diagnostic"]["code"] == ("E_READONLY" if "READONLY" in case else "E_REFERENCE")
            if version == "3.1.0.dev1":
                assert parsed["diagnostic"]["message"] == row["native_diagnostic_body"]
            assert "CASE289 PREFATAL_READY" in parsed["console"] and "REVIEW DONE" not in parsed["console"]
            if engines and version in engines:
                engine = engines[version]
                assert digest(engine.read_bytes()) == PINS[version]
                with TemporaryDirectory(prefix="case289-replay-") as temp:
                    root = Path(temp)
                    script = root / "observer.py"
                    script.write_bytes(fixture_helper)
                    for name in row["inputs"]:
                        destination = root / name
                        assert destination.resolve().is_relative_to(root.resolve())
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        destination.write_bytes(found[name])
                    result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(script), str(engine),
                                             str(root), json.dumps(values)], timeout=30, check=True, capture_output=True)
                assert json.loads(result.stdout) == parsed
                replays += 1
    return {"case_count": 3, "cli_vm_replays": replays}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    for key in ("public", "candidate"):
        parser.add_argument("--" + key, type=lambda path: Path(path).resolve(strict=True))
    args = parser.parse_args()
    engines = {k: v for k, v in zip(PINS, (args.public, args.candidate), strict=True) if v}
    with ZipFile(args.archive) as archive:
        print(json.dumps(verify(archive, engines)))

