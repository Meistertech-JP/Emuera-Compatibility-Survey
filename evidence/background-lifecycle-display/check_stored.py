"""Validate the saved Native background phase logs and cropped PNGs."""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import struct
import sys
from zipfile import ZipFile

GROUP = "evidence/background-lifecycle-display"
PHASES = ("LIFECYCLE_LAYERED", "LIFECYCLE_REMOVED_RANGE", "LIFECYCLE_CLEARED")


def file_bytes(archive, record, relative=False):
    name = record["path"]
    path = PurePosixPath(name)
    assert not path.is_absolute() and ".." not in path.parts and "\\" not in name
    if relative:
        assert len(path.parts) == 1
        name = GROUP + "/" + name
    raw = archive.read(name)
    assert sha256(raw).hexdigest() == record["sha256"], name
    assert "size" not in record or len(raw) == record["size"], name
    return raw


def check(archive):
    data = json.loads(archive.read(GROUP + "/index.json"))
    typed = json.loads(archive.read("results/survey.json"))
    historical = {row["case_id"]: row["scenario_verdict"] for row in typed["main_scenarios"]}
    assert set(data["cases"]) == {"UIQUERY236_lifecycle-expr", "UIQUERY236_lifecycle-method"}
    dimensions = struct.pack(">II", 316, 76)
    count = 0
    for cid, record in data["cases"].items():
        assert historical[cid] == record["historical_verdict"] == "unverified"
        assert record["input_order"] == [0, 0, 0]
        original = file_bytes(archive, record["original_fixture"])
        file_bytes(archive, record["configuration"])
        derived = file_bytes(archive, record["derived_fixture"], relative=True)
        assert b"80,60)" in derived and b"0xFFFF0000" in derived and original != derived
        assert b"0xFFFF0000" not in original
        final_log = file_bytes(archive, record["final_log"], relative=True).decode("utf-16")
        assert "DONE236" in final_log.splitlines()
        captures = record["captures"]
        assert tuple(point["marker"] for point in captures) == PHASES
        for point in captures:
            marker = point["marker"]
            assert (b"PRINTL " + marker.encode() + b"\r\nOUTPUTLOG\r\nINPUT\r\n") in derived
            image = file_bytes(archive, point["crop"], relative=True)
            assert image[:24] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR" + dimensions
            log = file_bytes(archive, point["log"], relative=True).decode("utf-16")
            assert marker in log.splitlines()
            count += 1
        assert captures[-1]["red_pixels"] == 0
    return {"cases": len(data["cases"]), "crop_log_pairs": count}


if __name__ == "__main__":
    assert __debug__
    with ZipFile(Path(sys.argv[1])) as candidate:
        print(json.dumps(check(candidate)))
