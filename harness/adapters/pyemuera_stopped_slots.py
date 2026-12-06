"""Read selected ERB variables at the exception boundary in a PyEmuera zipapp."""

from importlib.util import find_spec
import json
from pathlib import Path
import sys


def main():
    engine, *arguments = sys.argv[1:]
    sys.path.insert(0, str(Path(engine).resolve(strict=True)))
    from pyemuera.cli import main as run
    from pyemuera.errors import EraError

    watched = {}
    if find_spec("pyemuera.configuration_functions") is not None:
        from pyemuera.configuration_functions import function as config
        watched[config.__code__] = {"GETCONFIG", "GETCONFIGS"}
    if find_spec("pyemuera.reference_functions") is not None:
        from pyemuera.reference_functions import function as reference
        watched[reference.__code__] = {"STRJOIN"}
    if not watched:
        sys.argv = [engine, *arguments]
        return run()

    globals_to_read = ("RESULT:0", "RESULT:1", "RESULTS:0")
    local_to_read = ("JJ:0", "JJ:1", "JJ:2", "JJ:3")
    output = Path(".survey-selected-state.json")

    def capture(frame, event, arg):
        if event == "exception" and isinstance(arg[1], EraError):
            vm = frame.f_locals["vm"]
            names = globals_to_read
            if frame.f_locals["name"] == "STRJOIN":
                names += local_to_read
            values = {name: vm.get(name) for name in names}
            with output.open("x", encoding="utf-8") as stream:
                json.dump(values, stream, ensure_ascii=False)
        return capture

    def trace(frame, event, arg):
        if event == "call" and frame.f_code in watched and frame.f_locals.get("name") in watched[frame.f_code]:
            return capture
        return None

    sys.argv = [engine, *arguments]
    sys.settrace(trace)
    try:
        return run()
    finally:
        sys.settrace(None)


if __name__ == "__main__":
    raise SystemExit(main())
