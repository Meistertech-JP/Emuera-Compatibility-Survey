"""Replay the four recorded text-file directory-collision cases."""
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
api = runpy.run_path(str(HERE / "replay_additional.py"))


if __name__ == "__main__":
    assert __debug__
    if len(sys.argv) != 5:
        raise SystemExit("usage: replay_collisions.py SURVEY.zip RELEASE.pyz CANDIDATE.pyz OUTPUT")
    api["main"](*(Path(arg).resolve() for arg in sys.argv[1:]), scope="collisions")
