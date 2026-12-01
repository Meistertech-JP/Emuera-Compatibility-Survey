"""Read the result variables after the corrected CONVERT observer stops."""

import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import sys


HERE = Path(__file__).resolve().parent
SURVEY = HERE.parents[1]
PREFIX = ("evidence/paired-launch-replays-20261127/verified-followups/"
          "CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116/")
ENGINE_PINS = {
    "native": "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964",
    "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "candidate": "ad38872c93fceb5461c29a8f17c7617cff48bc35725966bda20dd2f0da5fe081",
}
TARGET = "RESULTS '= CONVERT(ZZARG1(),ZZARG2())"
FIELDS = ("A:0", "B:0", "RESULT:0", "RESULTS:0")
EXPECTED = {
    "native": dict(zip(FIELDS, ("1", "2", "777", "SENTINEL"))),
    "public": dict(zip(FIELDS, ("2", "12", "777", "SENTINEL"))),
}
EXPECTED["candidate"] = EXPECTED["native"]


def digest(raw):
    return sha256(raw).hexdigest()


def stage(folder):
    folder.mkdir(parents=True)
    (folder / "ERB").mkdir()
    (folder / "CSV").mkdir()
    source = (SURVEY / PREFIX / "ERB/SLICE_RADIX.ERB").read_bytes()
    config = (SURVEY / PREFIX / "emuera.config").read_bytes()
    assert digest(source) == "140227fdaa437b5978fedceae6298a8bd5c227e59a0c6ca6d24e288d877658a9"
    assert digest(config) == "f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc"
    line = f"OUTPUTLOG\r\n{TARGET}".encode()
    assert source.count(line) == 1
    instrumented = source.replace(line, f"PRINTL CASE289 PREFATAL_READY\r\nOUTPUTLOG\r\nWAIT\r\n{TARGET}".encode(), 1)
    assert instrumented.decode("utf-8-sig").splitlines().index(TARGET) == 10
    (folder / "ERB/SLICE_RADIX.ERB").write_bytes(instrumented)
    (folder / "emuera.config").write_bytes(config)
    return {"corrected_observer": digest(source), "instrumented_observer": digest(instrumented),
            "config": digest(config)}


def native_run(engine, output, folder, lock_dir):
    sys.path[:0] = [str(SURVEY / "evidence/case289-native-postfatal-followup"), str(SURVEY / "harness")]
    import harness
    import owned_debugger

    exe = folder / engine.name
    shutil.copyfile(engine, exe)
    pattern = "|".join(name + ("=[%" + name + "%]" if name.startswith("RESULTS") else "={" + name + "}")
                       for name in FIELDS)
    commands = tuple(f"DEBUGPRINTFORML OBS31{letter} N={pattern}" for letter in "AB")

    def parse(text):
        return {key: value.removeprefix("[").removesuffix("]")
                for key, value in (part.split("=", 1) for part in text.split("|"))}

    with harness.shared_lock(lock_dir) as lock:
        assert not harness.wait_for_native_absence()
        harness.check_lock(lock_dir, lock)
        result = owned_debugger.native_debug_runner()(
            exe, folder, timeout=.2, observe=lambda *args: owned_debugger.observe(
                *args, out=output, commands=commands, diagnostic=("SLICE_RADIX.ERBの11行目", TARGET),
                fatal_line=11, result_field="values_after_error", parse=parse))
        harness.check_lock(lock_dir, lock)
        assert not harness.wait_for_native_absence()
    assert result["observation"]["values_after_error"] == [EXPECTED["native"]] * 2 and result["desktop_closed"]
    return result


def python_run(engine, folder, arm):
    sys.path.insert(0, str(engine))
    from pyemuera import __file__ as origin
    from pyemuera.console import Console
    from pyemuera.data import GameData
    from pyemuera.errors import EraError
    from pyemuera.program import Program
    from pyemuera.runtime import VM

    assert origin.startswith(str(engine))
    stream = io.StringIO()
    machine = VM(Program(folder), GameData(folder), Console([""], stream, no_wait=False), seed=123)
    try:
        machine.run()
    except EraError as error:
        diagnostic = {"code": error.code, "line": error.location.line, "message": error.message}
    else:
        raise AssertionError("CONVERT did not stop")
    values = {name: str(machine.get(name)) for name in FIELDS}
    assert diagnostic["line"] == 11 and values == EXPECTED[arm], (diagnostic, values)
    assert "AFTER CONVERT_EXPR_RADIX_1" not in stream.getvalue()
    return {"diagnostic": diagnostic, "values_after_error": values, "output": stream.getvalue()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=ENGINE_PINS)
    parser.add_argument("engine", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lock-dir", type=Path, help="Existing shared lock directory for the Native arm.")
    args = parser.parse_args()
    if args.arm == "native" and (args.lock_dir is None or not args.lock_dir.is_dir()):
        parser.error("native requires --lock-dir pointing to an existing shared lock directory")
    engine = args.engine.resolve(strict=True)
    assert digest(engine.read_bytes()) == ENGINE_PINS[args.arm]
    output = args.output.resolve()
    assert not output.exists()
    fixture = stage(output / "game")
    result = native_run(engine, output, output / "game", args.lock_dir.resolve()) if args.arm == "native" else python_run(
        engine, output / "game", args.arm)
    (output / "result.json").write_text(json.dumps({
        "arm": args.arm, "engine_sha256": ENGINE_PINS[args.arm], "fixture": fixture, "result": result,
        "scope": "New post-fatal control using the corrected observer with a pre-fatal WAIT. The historical blocked run is unchanged.",
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(args.arm, EXPECTED[args.arm], flush=True)


if __name__ == "__main__":
    main()
