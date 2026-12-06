"""Compare Native WMF observations to the same fixture in a JSONL v2 session."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import unittest
from zipfile import ZipFile


def read_observations(raw):
    records = {}
    current = None
    lines = raw.decode("utf-16").splitlines()
    if lines.count("WMF_UNITS_MATRIX_DONE") != 1:
        raise ValueError("Missing or duplicate WMF completion marker")
    for line in lines:
        if line.startswith("CASE="):
            name, result = line.removeprefix("CASE=").split(" RC=")
            if name in records or result not in ("0", "1"):
                raise ValueError(f"Invalid or repeated case: {name}")
            current = records[name] = {"return": int(result), "size": None, "colors": []}
        elif line.startswith("DIMS="):
            if current["size"] is not None:
                raise ValueError("Duplicate image dimensions")
            current["size"] = list(map(int, line[5:].split(",")))
        elif line.startswith("PIX="):
            value = int(line.removeprefix("PIX="))
            current["colors"].append(value & 0xFFFFFFFF)
    if not records:
        raise ValueError("No WMF observations")
    for record in records.values():
        size, colors = record["size"], record["colors"]
        if record["return"] == 1:
            if size is None or len(size) != 2 or min(size) <= 0 or len(colors) != size[0] * size[1]:
                raise ValueError("Image dimensions and pixel coverage disagree")
        elif size is not None or colors:
            raise ValueError("Rejected image has dimensions or pixels")
    return records


def digest(data):
    return sha256(data).hexdigest()


def main(engine, fixture, native_log, harness, output, *, compare=None):
    output.mkdir()
    source = output / "input"
    with ZipFile(fixture) as archive:
        if archive.testzip() is not None:
            raise ValueError("Damaged WMF fixture archive")
        for name in archive.namelist():
            if not (source / name).resolve().is_relative_to(source.resolve()):
                raise ValueError(f"Unsafe fixture member: {name}")
        archive.extractall(source)
    native = read_observations(native_log.read_bytes())
    resources = (source / "RESOURCES").iterdir()
    if set(native) != {path.name for path in resources if path.suffix.lower() in {".emf", ".wmf"}}:
        raise ValueError("Fixture images and Native observations disagree")
    os.environ["PYEMUERA_TEST_PYZ"] = str(engine)
    sys.path.insert(0, str(harness))
    import test_jsonl_v2_process as peer

    class RetainedGame:
        def __init__(self):
            self.name = output / "game"
            self.name.mkdir()

        def cleanup(self):
            pass

    peer.tempfile.TemporaryDirectory = RetainedGame
    test = unittest.TestCase()
    try:
        session = peer.Peer(test, source, width=1280)
        shutil.copytree(source / "RESOURCES", session.game / "RESOURCES")
        shutil.copyfile(source / "emuera.config", session.game / "emuera.config")
        assert session.attach()["ok"]
        assert session.event("session.ended")["reason"] == "normal"
        session.proc.stdin.close()
        assert session.proc.wait(timeout=10) == 0
        raw = (session.game / ".pyemuera/logs/emuera.log").read_bytes()
        (output / "outputlog.bin").write_bytes(raw)
        (output / "stderr.bin").write_bytes(session.proc.stderr.read())
    finally:
        assert test.doCleanups()

    observed = read_observations(raw)
    outcomes = {}
    for name, expected in native.items():
        actual = observed.get(name)
        same = actual == expected if compare is None else compare(name, native, observed)
        row = {"result": "match" if same else "difference",
               "image_sha256": digest((source / "RESOURCES" / name).read_bytes()),
               "expected_return": expected["return"], "expected_size": expected["size"]}
        if actual is not None:
            colors = actual["colors"]
            rgba = bytes(channel for color in colors for channel in
                         (color >> 16 & 255, color >> 8 & 255, color & 255, color >> 24))
            row.update(return_value=actual["return"], size=actual["size"], pixels=len(colors),
                       rgba_sha256=digest(rgba) if colors else None)
        outcomes[name] = row
    report = {
        "protocol": "pyemuera.jsonl.2", "platform": sys.platform, "python": sys.version,
        "engine_sha256": digest(engine.read_bytes()), "fixture_sha256": digest(fixture.read_bytes()),
        "native_log_sha256": digest(native_log.read_bytes()), "log_sha256": digest(raw),
        "matched": sum(row["result"] == "match" for row in outcomes.values()),
        "unexpected_cases": sorted(set(observed) - set(native)),
        "results": outcomes,
    }
    (output / "result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if report["matched"] != len(native) or report["unexpected_cases"]:
        raise AssertionError(f"WMF comparison failed. See {output / 'result.json'}")
    print(f"{sys.platform}: {len(native)} conditions, {sum(row['pixels'] for row in outcomes.values())} pixels")


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
