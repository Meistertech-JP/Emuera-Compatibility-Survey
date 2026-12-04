"""Compare with Native Emuera, re-observe Native, or run explicit version comparisons."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAYLISTS = ("main", "regression", "syntax", "supplemental")


def record_count(name):
    with (ROOT / "cases" / name).open("rb") as records:
        return sum(1 for line in records if line.strip())


def list_playlists():
    inventory = ROOT / "cases/regression-inventories/index.json"
    builds = json.loads(inventory.read_bytes())["engines"]
    versions = [build["version"] for build in builds.values()]
    regression = {}
    for pin, build in builds.items():
        version = build["version"]
        label = version if versions.count(version) == 1 else f"{version}@{pin}"
        regression[label] = build["count"]
    return {
        "main": {"scenarios": record_count("cases.jsonl")},
        "regression": regression,
        "syntax": {"cases": record_count("syntax.jsonl")},
        "supplemental": {"items": record_count("supplemental-items.jsonl"),
                         "modes": record_count("supplemental-modes.jsonl")},
    }


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in PLAYLISTS:
        playlist, *options = args
        drivers = ROOT / "harness" / "playlists"
        if playlist == "regression":
            driver = drivers / "regression.py"
            return subprocess.call([sys.executable, "-B", str(driver), *options])
        dispatch = argparse.ArgumentParser(add_help=False)
        dispatch.add_argument("--mode", choices=("compatibility", "native", "versions"), default="compatibility")
        mode, remaining = dispatch.parse_known_args(options)
        if mode.mode == "versions":
            return subprocess.call([sys.executable, "-B", str(drivers / (playlist + ".py")),
                                    "--version-comparison", *remaining])
        driver = drivers / "native_replay.py"
        options = [playlist, "--mode", mode.mode, *remaining]
        return subprocess.call([sys.executable, "-B", str(driver), *options])

    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Use PLAYLIST --engine and --output for a Native-based comparison. "
        "Use --mode native to observe the original executable, --mode versions for version comparison, "
        "or regression for the PyEmuera release suite."
    ))
    parser.add_argument("playlist", choices=["list", *PLAYLISTS], nargs="?", default="list")
    parser.add_argument("--json", action="store_true", help="Print machine-readable counts")
    options = parser.parse_args(args)
    inventory = list_playlists()
    if options.json:
        print(json.dumps(inventory))
    else:
        for name, counts in inventory.items():
            print(name.ljust(13) + ", ".join(f"{key}={count}" for key, count in counts.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
