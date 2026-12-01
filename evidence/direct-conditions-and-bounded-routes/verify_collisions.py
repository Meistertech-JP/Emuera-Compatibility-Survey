"""Verify all four collision results and their recorded fixture preconditions."""
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
api = runpy.run_path(str(HERE / "verify_additional.py"))


if __name__ == "__main__":
    assert __debug__
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_collisions.py COLLISION_RUNS")
    api["verify"](Path(sys.argv[1]).resolve(), scope="collisions")
