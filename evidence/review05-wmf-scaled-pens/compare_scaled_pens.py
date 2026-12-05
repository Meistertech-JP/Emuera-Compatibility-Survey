"""Scope the render verdict for each WMF pen case against Native ERB readback."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from replay_rectangles import read_observations


def main(engine, fixture, native_path, output):
    sys.path.insert(0, str(engine))
    from pyemuera.errors import Unsupported
    from pyemuera.graphics_file import decode_portable

    native_log = native_path.read_bytes()
    rows = read_observations(native_log)
    evidence = {}
    with ZipFile(fixture) as archive:
        assert archive.testzip() is None
        names = {name.removeprefix("RESOURCES/") for name in archive.namelist() if name.endswith(".wmf")}
        assert names == rows.keys()
        for name, expected in rows.items():
            original = archive.read(f"RESOURCES/{name}")
            pixels = bytes(channel for color in expected["colors"] for channel in
                           (color >> 16 & 255, color >> 8 & 255, color & 255, color >> 24))
            record = {
                "fixture_wmf_sha256": sha256(original).hexdigest(),
                "native_return": expected["return"], "native_size": expected["size"],
                "native_rgba_sha256": sha256(pixels).hexdigest(),
            }
            try:
                image = decode_portable(original)
            except Unsupported as error:
                record.update(portable_verdict="unsupported", diagnostic=str(error))
            else:
                rgba = image.bytes_rgba()
                size = [image.width, image.height]
                same = expected["return"] == 1 and size == expected["size"] and rgba == pixels
                record.update(portable_verdict="matched" if same else "different",
                              portable_size=size, portable_rgba_sha256=sha256(rgba).hexdigest())
            if sys.platform == "win32":
                from pyemuera.raster_windows import decode
                windows = decode(original, canvas=True)
                assert windows
                size = [windows.width, windows.height]
                rgba = windows.bytes_rgba()
                same = expected["size"] == size and rgba == pixels
                record.update(windows_verdict="matched" if same else "different", windows_size=size,
                              windows_rgba_sha256=sha256(rgba).hexdigest())
            evidence[name] = record
    payload = {
        "engine_sha256": sha256(engine.read_bytes()).hexdigest(),
        "fixture_sha256": sha256(fixture.read_bytes()).hexdigest(),
        "native_log_sha256": sha256(native_log).hexdigest(),
        "python": sys.version, "platform": sys.platform, "results": evidence,
    }
    with output.open("x", encoding="utf8") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")
    print(sys.platform, {name: row["portable_verdict"] for name, row in evidence.items()})


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
