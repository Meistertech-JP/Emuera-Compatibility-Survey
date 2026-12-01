"""Capture the original Native image button before and after both removals."""

from argparse import ArgumentParser

from replay_graphics_phases import observe
from replay_native_animation import run_case

CASE = "gui-button-clear-01"
PHASES = ("CLEAR_PHASE_1", "CLEAR_PHASE_2", "CLEAR_PHASE_3")


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("lock_dir", "native_exe", "output"):
        parser.add_argument(name)
    args = parser.parse_args()
    run_case(CASE, lambda *run: observe(*run, PHASES), [args.lock_dir, args.native_exe, args.output])


if __name__ == "__main__":
    main()
