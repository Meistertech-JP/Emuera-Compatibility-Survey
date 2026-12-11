"""Run a compatibility playlist against the preserved Native Emuera observations."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from main import MAX_STREAM, encode, load_package, path_parts, stage as stage_main
from native_expectations import (ENCODINGS, NATIVE_ERH_INVALID_HEADER, NATIVE_ERH_UNSUPPORTED,
                                 NATIVE_INDEX_READ_FAULT, NATIVE_MACRO_READ_FAULT, NATIVE_SCRIPT_END,
                                 NATIVE_SHA256, change_from_native, compare, evidence_path, identity,
                                 load, pyemuera_diagnostics, selected_state)

ROOT = Path(__file__).resolve().parents[2]
SUITES = {"main": "cases", "syntax": "syntax", "supplemental": "supplemental-modes"}
STOPPED_STATE_OBSERVER = ROOT / "harness/adapters/pyemuera_stopped_slots.py"


def read_rows(path, key):
    result = {}
    for line in path.read_bytes().splitlines():
        row = json.loads(line)
        if row[key] in result:
            raise ValueError(f"Duplicate {key} in {path.name}")
        result[row[key]] = row
    return result


def read_fixture(ref, subtree):
    file = (ROOT / ref["path"]).resolve()
    if not file.is_relative_to(ROOT / "harness/fixtures" / subtree):
        raise ValueError(f"Fixture escapes the {subtree} input directory")
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != ref["sha256"]:
        raise ValueError(f"Input digest mismatch: {ref['path']}")
    return raw


def merge_recovered_main(root, cases, recipes):
    """Add original conditions recovered after the frozen version replay was built."""
    path = root / "harness/fixtures/main/recovered.jsonl"
    if not path.is_file():
        return
    for case, condition in read_rows(path, "id").items():
        previous_key = condition.get("replaces_condition")
        if case not in cases or cases[case] != ((previous_key,) if previous_key else ()):
            raise ValueError(f"Unexpected prior main replay condition: {case}")
        references = condition["files"]
        directories = condition["empty_dirs"]
        relocations = condition.get("relocations", {})
        precreated = condition.get("precreated_directories", [])
        stdin = condition.get("stdin_hex", "")
        if "stdin_hex" in condition and (not previous_key or stdin not in ("0a", "0d0a")):
            raise ValueError(f"Recovered input must be one recorded Enter: {case}")
        if (not isinstance(references, dict) or not references or not isinstance(directories, list)
                or not isinstance(relocations, dict) or (relocations and not previous_key)
                or not isinstance(precreated, list) or (precreated and (not previous_key or relocations))
                or set(condition) - {"id", "files", "empty_dirs", "replaces_condition", "relocations",
                                     "precreated_directories", "stdin_hex"}):
            raise ValueError(f"Malformed recovered main condition: {case}")
        files = {}
        for name, reference in references.items():
            path_parts(name)
            data = evidence_path(root, reference["path"]).read_bytes()
            if sha256(data).hexdigest() != reference["sha256"]:
                raise ValueError(f"Recovered input digest mismatch: {case} {name}")
            files[name] = data
        for directory in directories:
            path_parts(directory)
        if previous_key:
            previous = recipes[previous_key]
            old_files = previous["files"]
            if relocations:
                for before, after in relocations.items():
                    path_parts(before)
                    path_parts(after)
                    if before not in old_files or after in old_files or before in files:
                        raise ValueError(f"Invalid restored input location: {case} {before}")
                moved = {}
                for name, raw in old_files.items():
                    destination = relocations.get(name, name)
                    # A frozen playlist can contain byte-identical exports of one original ERB.
                    if destination in moved and (moved[destination] != raw
                                                 or not destination.upper().endswith('.ERB')):
                        raise ValueError(f"Restored input locations collide: {case}")
                    moved[destination] = raw
            else:
                moved = old_files
            expected_directories = set(previous["empty_dirs"])
            has_csv_files = any(name.partition("/")[0].casefold() == "csv" for name in files)
            if not relocations or (previous.get("main_fixture") and not has_csv_files):
                expected_directories.add("CSV")
            expected_directories.update(precreated)
            if (previous["arguments"] != ["."] or previous["stdin_hex"] or previous.get("clock_control")
                    or not moved.keys() <= files.keys()
                    or any(files[name] != raw for name, raw in moved.items())
                    or (precreated and (moved.keys() != files.keys() or not set(precreated).isdisjoint(files)))
                    or (stdin and (relocations or precreated or moved.keys() != files.keys()))
                    or (not (relocations or precreated or stdin) and not moved.keys() < files.keys())
                    or set(directories) != expected_directories):
                raise ValueError(f"Recovered main condition changes prior input: {case}")
        key = identity({name: value for name, value in condition.items() if name != "id"})
        recipes[key] = dict(files=files, arguments=["."], empty_dirs=directories, stdin_hex=stdin)
        cases[case] = (key,)



def plan(suite):
    cases = {}
    recipes = {}
    if suite == "main":
        data, fixtures, _ = load_package()
        for case, row in data["cases"].items():
            cases[case] = tuple(condition["run_key"] for condition in row["conditions"])
            for key in cases[case]:
                if key not in recipes:
                    recipe = data["recipes"][key]
                    recipes[key] = dict(recipe, main_fixture=True,
                                        files={n: fixtures[p] for n, p in recipe["files"].items()})
        merge_recovered_main(ROOT, cases, recipes)
        return cases, recipes
    for case, row in read_rows(ROOT / "cases" / (SUITES[suite] + ".jsonl"), "id").items():
        fixture = row["fixture"]
        key = identity(fixture)
        cases[case] = (key,)
        if suite == "syntax":
            files = {name: read_fixture(ref, "syntax") for name, ref in fixture["files"].items()}
            args, directories = fixture["args"], fixture["ensure_dirs"]
        else:
            files = {ref["destination"]: read_fixture(ref, "supplemental") for ref in fixture["files"]}
            args, directories = fixture["arguments"], fixture["empty_directories"]
        recipes[key] = dict(files=files, arguments=args, empty_dirs=directories, stdin_hex=fixture["stdin_hex"])
    return cases, recipes


def stage(game, recipe):
    if recipe.get("main_fixture"):
        stage_main(game, dict(recipe, files={name: name for name in recipe["files"]}), recipe["files"])
        return
    game.mkdir()
    for folder in recipe["empty_dirs"]:
        game.joinpath(*path_parts(folder)).mkdir(parents=True, exist_ok=True)
    for name, raw in recipe["files"].items():
        path = game.joinpath(*path_parts(name))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)


def read_adapter(path, engine):
    if path is None:
        if engine.suffix.lower() != ".pyz":
            raise ValueError("Supply --adapter for an engine other than a PyEmuera zipapp")
        return {"argv": [sys.executable, "-I", "-B", "-X", "utf8", "{engine}", "{arguments}"],
                "stdout_encoding": "utf-8", "outputlog": ".pyemuera/logs/emuera.log",
                "outputlog_encoding": "utf-16", "analysis_log": "Analysis.log",
                "analysis_log_encoding": "utf-16", "diagnostics": "pyemuera-stderr"}
    adapter = json.loads(path.read_bytes())
    if (not isinstance(adapter["argv"], list) or not adapter["argv"] or
            any(not isinstance(arg, str) for arg in adapter["argv"]) or
            not any("{engine}" in arg for arg in adapter["argv"]) or adapter["stdout_encoding"] not in ENCODINGS):
        raise ValueError("Invalid adapter command or stdout encoding")
    for channel in ("outputlog", "analysis_log"):
        if channel in adapter:
            path_parts(adapter[channel])
            if adapter.get(channel + "_encoding") not in ENCODINGS:
                raise ValueError(f"Invalid adapter {channel} encoding")
    diagnostics = adapter.get("diagnostics")
    if diagnostics not in (None, "pyemuera-stderr", "survey-json"):
        raise ValueError("Unrecognized diagnostic format")
    if diagnostics == "survey-json":
        if not isinstance(adapter.get("diagnostic_file"), str):
            raise ValueError("The survey-json diagnostic format requires diagnostic_file")
        path_parts(adapter["diagnostic_file"])
    elif "diagnostic_file" in adapter:
        raise ValueError("diagnostic_file requires the survey-json diagnostic format")
    if "selected_state_file" in adapter:
        path = adapter["selected_state_file"]
        if not isinstance(path, str):
            raise ValueError("Invalid selected_state_file")
        path_parts(path)
    return adapter


def arguments(adapter, engine, game, recipe):
    result = []
    flags = [arg.replace("{game}", str(game)) for arg in recipe["arguments"]]
    if "{arguments}" not in adapter["argv"] and any(arg not in (".", str(game)) for arg in flags):
        raise ValueError("Adapter does not map this recipe's execution options")
    for arg in adapter["argv"]:
        if arg == "{arguments}":
            result.extend(flags)
        else:
            result.append(arg.replace("{engine}", str(engine)).replace("{game}", str(game)))
    return result


def with_stopped_state_observer(adapter):
    argv = adapter["argv"].copy()
    argv.insert(argv.index("{engine}"), str(STOPPED_STATE_OBSERVER))
    return dict(adapter, argv=argv, selected_state_file=".survey-selected-state.json")


def decode(raw, encoding):
    if raw is None:
        return None
    try:
        return raw.decode(encoding)
    except UnicodeError:
        return None


def adapter_diagnostics(data):
    """Translate a structured engine adapter observation into comparison fields."""
    if data is None:
        return {}
    record = json.loads(data.decode("utf-8"))
    if record == {"stop": None}:
        return {"diagnostic": [], "diagnostic_message": "", "script_end": [],
                "erb_load_stop": [], "erh_load_stop": []}
    if not isinstance(record, dict) or set(record) != {"stop"} or not isinstance(record["stop"], dict):
        raise ValueError("Invalid survey-json diagnostic record")
    stop = record["stop"]
    if stop == {"kind": "script_end", "message": NATIVE_SCRIPT_END[1]}:
        return {"script_end": list(NATIVE_SCRIPT_END)}
    if set(stop) - {"kind"} != {"file", "line", "message"}:
        raise ValueError("Invalid survey-json stop fields")
    name, line, message = stop["file"], stop["line"], stop["message"]
    if (not isinstance(name, str) or Path(name).suffix.casefold() not in {".erb", ".erh"}
            or any(character in name for character in "/\\:\r\n\x00")
            or type(line) is not int or line < 1
            or not isinstance(message, str) or not message or any(char in message for char in "\r\n")):
        raise ValueError("Invalid survey-json stop value")
    location = [name.casefold(), line]
    kind = stop.get("kind", "runtime")
    if kind == "runtime":
        result = {"diagnostic": location, "diagnostic_message": message}
        if name.lower().endswith(".erh"):
            result["erh_load_stop"] = []
        return result
    if kind == "erb_load" and name.lower().endswith(".erb"):
        return {"erb_load_stop": [*location, message]}
    if kind == "unexpected_runtime" and name.lower().endswith(".erb"):
        if message == NATIVE_MACRO_READ_FAULT:
            return {"unexpected_stop": location}
        if message == NATIVE_INDEX_READ_FAULT:
            return {"unexpected_index_stop": location}
    if kind == "header_load" and name.lower().endswith(".erh"):
        diagnostic = {"erh_load_stop": [*location, message]}
        if message == NATIVE_ERH_INVALID_HEADER:
            diagnostic["erh_header_line_rejection"] = location
        if message == NATIVE_ERH_UNSUPPORTED:
            diagnostic["erh_load_rejection"] = location
        return diagnostic
    raise ValueError("Unrecognized survey-json stop kind or message")


def read_game_output(game, relative):
    name = game.joinpath(*path_parts(relative))
    if name.resolve().is_relative_to(game) and name.is_file() and name.stat().st_size <= MAX_STREAM:
        return name.read_bytes()
    return None


def normalize_analysis_path(text, game):
    """Use the bound fixture-relative ERB path in loading and warning lines."""
    prefix = re.escape(str(game.resolve())) + r"[\\/]ERB[\\/]"
    return re.sub(r"(?im)^(警告Lv[0-9]+:)?" + prefix, r"\g<1>ERB/", text)


def execute(engine, adapter, recipe, folder, timeout):
    if recipe.get("clock_control"):
        raise ValueError("The fixed-clock control is available through the explicit version replay")
    folder.mkdir(parents=True)
    # Windows process creation has a shorter limit for the working directory.
    with TemporaryDirectory(prefix="emuera-replay-") as scratch:
        home = Path(scratch)
        game = home / "game"
        stage(game, recipe)
        command = arguments(adapter, engine, game, recipe)
        environment = {key: value for key, value in os.environ.items() if key.upper() in {
            "PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT"}}
        environment.update(HOME=scratch, USERPROFILE=scratch, TMPDIR=scratch, TEMP=scratch, TMP=scratch,
                           PYTHONIOENCODING=adapter["stdout_encoding"])
        stdout, stderr = folder / "stdout.bin", folder / "stderr.bin"
        end = time.monotonic() + timeout
        termination = "exit"
        with stdout.open("xb") as out, stderr.open("xb") as err, (home / "stdin").open("w+b") as inp:
            inp.write(bytes.fromhex(recipe["stdin_hex"]))
            inp.seek(0)
            with subprocess.Popen(command, cwd=game, env=environment, stdin=inp, stdout=out, stderr=err,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as child:
                try:
                    while child.poll() is None:
                        if any(path.stat().st_size > MAX_STREAM for path in (stdout, stderr)):
                            termination = "output_limit"
                        elif time.monotonic() >= end:
                            termination = "timeout"
                        if termination != "exit":
                            child.kill()
                            break
                        time.sleep(.025)
                finally:
                    if child.poll() is None:
                        child.kill()
                    code = child.wait()
        if any(path.stat().st_size > MAX_STREAM for path in (stdout, stderr)):
            termination = "output_limit"
        if termination != "exit":
            return {"termination": termination, "exit_code": code}, None
        raw = {"stdout": stdout.read_bytes(), "stderr": stderr.read_bytes()}
        for channel in ("outputlog", "analysis_log"):
            if channel not in adapter:
                continue
            relative = adapter[channel]
            if channel == "analysis_log" and any(
                relative.casefold() == path.casefold() for path in recipe["files"]
            ):
                continue
            saved = read_game_output(game, relative)
            if saved is not None:
                raw[channel] = saved
                (folder / (channel + ".bin")).write_bytes(saved)
        observation = {channel: decode(data, adapter.get(channel + "_encoding", adapter["stdout_encoding"]))
                       for channel, data in raw.items()}
        if observation.get("analysis_log") is not None:
            observation["analysis_log"] = normalize_analysis_path(observation["analysis_log"], game)
        if adapter.get("diagnostics") == "pyemuera-stderr":
            observation.update(pyemuera_diagnostics(observation["stderr"], code, observation["stdout"]))
        elif adapter.get("diagnostics") == "survey-json":
            diagnostic = read_game_output(game, adapter["diagnostic_file"])
            observation.update(adapter_diagnostics(diagnostic))
            if diagnostic is not None:
                raw["adapter_diagnostic"] = diagnostic
                (folder / "adapter_diagnostic.json").write_bytes(diagnostic)
        relative = adapter.get("selected_state_file")
        if relative and not any(relative.casefold() == path.casefold() for path in recipe["files"]):
            state = read_game_output(game, relative)
            if state is not None:
                observation["selected_state"] = selected_state(state)
                raw["selected_state"] = state
                (folder / "selected_state.bin").write_bytes(state)
        receipt = {"termination": termination, "exit_code": code,
                   "streams": {channel: {"size": len(data), "sha256": sha256(data).hexdigest()}
                               for channel, data in raw.items()}}
        return receipt, observation


def native_command(recipe):
    args = tuple(recipe["arguments"])
    if all(arg in (".", "{game}") for arg in args):
        return (), "emuera.log"
    if len(args) == 2 and set(args) in ({".", "--debug"}, {"{game}", "--debug"}):
        return ("-DEBUG",), "emuera.log"
    if (len(args) in (6, 7) and args[0] == "--analysis" and args[1].startswith("{game}/")
            and args[2:6] == ("--analysis-root", "{game}", "--analysis-log", "{game}/Analysis.log")
            and args[6:] in ((), ("--debug",))):
        source = args[1].removeprefix("{game}/")
        path_parts(source)
        if source in recipe["files"] and source.lower().endswith(".erb"):
            # Program.cs selects AnalysisMode when given an ERB path. The
            # optional first -DEBUG flag controls IF_DEBUG during analysis.
            return (("-DEBUG", source) if args[6:] else (source,)), "Analysis.log"
    return None


def observe_native(exe, recipe, folder, timeout, lock):
    invocation = native_command(recipe)
    if not sys.platform.startswith("win") or recipe["stdin_hex"] or invocation is None:
        return {"termination": "not_run", "reason": "Requires a suitable Windows desktop or a case-specific input/analysis driver"}
    argv, log_name = invocation
    sys.path.insert(0, str(ROOT / "harness"))
    from native import run
    from harness import check_lock, shared_lock, wait_for_native_absence

    folder.mkdir(parents=True)
    with TemporaryDirectory(prefix="emuera-native-", ignore_cleanup_errors=True) as scratch:
        game = Path(scratch) / "game"
        stage(game, recipe)
        staged = game / "Emuera1824+v24.exe"
        staged.write_bytes(exe.read_bytes())
        with shared_lock(lock) as nonce:
            if wait_for_native_absence():
                raise RuntimeError("A separate Native process is active")
            check_lock(lock, nonce)
            receipt = run(staged, game, timeout=timeout, argv=argv)
        log = game / log_name
        if log.is_file() and log.stat().st_size <= MAX_STREAM:
            raw = log.read_bytes()
            channel = "analysis_log" if log_name == "Analysis.log" else "outputlog"
            (folder / (channel + ".bin")).write_bytes(raw)
            receipt[channel + "_sha256"] = sha256(raw).hexdigest()
        receipt.pop("pid", None)
    receipt["work_directory_retained"] = Path(scratch).exists()
    return receipt


def import_capture(directory, suite, engine_hash, cases, recipes, encoding, root):
    """Use preserved measurements only after checking the engine and stream identities."""
    summary = json.loads((directory / "summary.json").read_bytes())
    pin = (summary.get("engine_sha256") if suite == "main" else summary["engines"]["engine"]["sha256"])
    if pin != engine_hash:
        raise ValueError("Capture archive was produced with a different candidate")
    if suite == "main":
        data = read_rows(directory / "runs.jsonl", "run_key")
    else:
        by_case = read_rows(directory / "results.jsonl", "id")
        data = {keys[0]: by_case[case] for case, keys in cases.items() if case in by_case}

    def verified(file, ref):
        location = file.resolve()
        if not location.is_relative_to(root):
            raise ValueError("Capture path leaves the supplied archive")
        raw = location.read_bytes()
        if sha256(raw).hexdigest() != ref["sha256"] or len(raw) != ref.get("bytes", ref.get("size")):
            raise ValueError("Capture digest or size mismatch")
        return raw

    def capture(key):
        row = data.get(key)
        if row is None:
            return {"termination": "execution_unavailable", "reason": "No saved run for this condition"}, None
        if suite == "main":
            observed = row.get("candidate")
            if observed is None or observed["termination"] != "exit":
                return {"termination": "execution_unavailable", "reason": "Saved run did not exit"}, None
            stdout = observed["streams"]["stdout"]
            stderr = observed["streams"]["stderr"]
            outputlog = observed["written"].get(".pyemuera/logs/emuera.log")
            codec = "utf-8" if recipes[key].get("python_flags") == ["-X", "utf8"] else encoding
            text = {"stdout": decode(verified(root / "blobs" / stdout["sha256"], stdout), codec)}
            text.update(pyemuera_diagnostics(
                decode(verified(root / "blobs" / stderr["sha256"], stderr), codec), observed["exit"], text["stdout"]))
            if outputlog:
                text["outputlog"] = decode(verified(root / "blobs" / outputlog["sha256"], outputlog), "utf-16")
            return {"termination": "exit", "exit_code": observed["exit"], "capture_reused": True,
                    "streams": observed["streams"], "outputlog": outputlog}, text
        observed = row["runs"]["engine"]
        if observed["timeout"]:
            return {"termination": "timeout", "capture_reused": True}, None
        if suite == "syntax":
            stdout = observed["streams"]["stdout"]
            stderr = observed["streams"]["stderr"]
            log = observed["outputlog_latest"]
            text = {"stdout": decode(verified(root / stdout["path"], stdout), encoding)}
            text.update(pyemuera_diagnostics(
                decode(verified(root / stderr["path"], stderr), encoding), observed["exit_code"], text["stdout"]))
            if log:
                text["outputlog"] = decode(verified(root / log["path"], log), "utf-16")
            return {"termination": "exit", "exit_code": observed["exit_code"], "capture_reused": True,
                    "streams": observed["streams"], "outputlog": log}, text
        # The supplemental results include decoded stdout and log observations.
        # Retain the original raw proof independently in the version-run folder.
        result = observed["observed"]
        return {"termination": "exit", "exit_code": result["exit_code"], "capture_reused": True,
                "decoded_rows": True}, {"stdout": result["stdout"], "outputlog": result["emuera_log"],
                                        **pyemuera_diagnostics(result["stderr"], result["exit_code"], result["stdout"])}

    return capture


def saved_main_routes(selected):
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        from survey_suites import load_preferred_review05
        replay = load_preferred_review05(ROOT)
    finally:
        sys.path.pop(0)
    if replay is None:
        return {}
    routes = {}
    for case in selected:
        entry = replay['playlists']['main'].get(case, {}).get('supplementary_evidence')
        if entry:
            routes[case] = {
                'provenance': entry['provenance'],
                'recorded_main_replay': entry['main_replay'],
                'observation_ledger': entry['observation_ledger'],
                'query_argv': ['python', '-B', '-X', 'utf8', 'tools/replay_survey.py', 'main',
                               '--mode', 'evidence', '--case', case],
            }
    return routes


def read_compatibility_capture(archive_path, suite, platform, engine_hash, cases):
    """Recover candidate observations from a published compatibility replay archive."""
    archive_sha = sha256(archive_path.read_bytes()).hexdigest()
    host_os = {"windows": "win32", "linux": "linux"}[platform]
    with ZipFile(archive_path) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError("Duplicate member in compatibility capture archive")
        summary = json.loads(archive.read(f"{platform}/summary.json"))
        source = summary["replay_inputs"]
        if (summary["mode"] != "compatibility" or summary["engine_sha256"] != engine_hash or
                summary["native_sha256"] != NATIVE_SHA256 or source["suite"] != suite or
                source["candidate_adapter"] != "builtin-pyemuera" or
                source["candidate_capture"] != "executed" or source["comparison_host"]["os"] != host_os):
            raise ValueError("Compatibility capture does not identify the requested engine, suite and host")
        rows = {}
        for line in archive.read(f"{platform}/cases.jsonl").splitlines():
            row = json.loads(line)
            if row["id"] in rows or row["id"] not in cases:
                raise ValueError(f"Unexpected captured case: {row['id']}")
            rows[row["id"]] = row["conditions"]
        keys = {case: [row["condition_key"] for row in conditions] for case, conditions in rows.items()}
        if identity(keys) != source["conditions_sha256"] or any(tuple(value) != cases[case] for case, value in keys.items()):
            raise ValueError("Compatibility capture case conditions do not match the replay plan")
        receipts = {}
        for conditions in rows.values():
            for row in conditions:
                key = row["condition_key"]
                receipt = row["candidate_run"]
                if receipts.setdefault(key, receipt) != receipt:
                    raise ValueError(f"Conflicting captures for condition: {key}")

        captures = {}
        for key, receipt in receipts.items():
            if receipt["termination"] != "exit":
                captures[key] = receipt, None
                continue
            streams = receipt["streams"]
            text = {}
            for channel, ref in streams.items():
                if channel not in {"stdout", "stderr", "outputlog", "selected_state"}:
                    raise ValueError(f"Unsupported archived stream: {channel}")
                digest = ref["sha256"]
                entry = archive.getinfo(f"objects/{digest}")
                if entry.file_size != ref["size"] or entry.file_size > MAX_STREAM:
                    raise ValueError("Unexpected compatibility capture stream size")
                raw = archive.read(entry)
                if sha256(raw).hexdigest() != digest:
                    raise ValueError("Compatibility capture stream digest mismatch")
                if channel == "selected_state":
                    text[channel] = selected_state(raw)
                else:
                    text[channel] = decode(raw, "utf-16" if channel == "outputlog" else "utf-8")
            text.update(pyemuera_diagnostics(text["stderr"], receipt["exit_code"], text["stdout"]))
            captures[key] = receipt, text

    if sha256(archive_path.read_bytes()).hexdigest() != archive_sha:
        raise ValueError("Compatibility capture archive changed during verification")
    provenance = {"sha256": archive_sha, "platform": platform, "run": source}
    return captures, provenance


def acceptance(args, cases, recipes, selected, output):
    engine = args.engine.resolve(strict=True)
    engine_hash = sha256(engine.read_bytes()).hexdigest()
    adapter = read_adapter(args.adapter, engine)
    version = args.version_engine.resolve(strict=True) if args.version_engine else None
    version_hash = sha256(version.read_bytes()).hexdigest() if version else None
    other_adapter = read_adapter(args.version_adapter, version) if version else None
    expectation_path = ROOT / 'cases/native-expectations' / (args.suite + '.jsonl')
    expectation_bytes = expectation_path.read_bytes() if expectation_path.is_file() else None
    contracts = load(ROOT, args.suite, {(case, key) for case, keys in cases.items() for key in keys},
                     content=expectation_bytes if expectation_bytes is not None else b'')
    replay_modules = ('native_replay.py', 'native_expectations.py', 'main.py')
    comparator = {name: sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                  for name in replay_modules}
    saved_routes = saved_main_routes(selected) if args.suite == 'main' else {}
    keys = sorted({key for case in selected for key in cases[case]})
    state_keys = {key for case in selected for key in cases[case]
                  if any(check["kind"] == "selected_state"
                         for check in contracts.get((case, key), {}).get("checks", ()))}
    state_adapter = with_stopped_state_observer(adapter) if state_keys and args.adapter is None else adapter
    version_state_adapter = (with_stopped_state_observer(other_adapter)
                             if state_keys and version and args.version_adapter is None else other_adapter)
    reuse = None
    capture_source = None
    if args.compatibility_capture_zip:
        captured, capture_source = read_compatibility_capture(args.compatibility_capture_zip, args.suite,
                                                               args.capture_platform, engine_hash, cases)
        if set(keys) - captured.keys():
            raise ValueError("Compatibility capture is missing selected replay conditions")
        reuse = captured.__getitem__
    if args.captured_run:
        directory = args.captured_run.resolve(strict=True)
        root = args.capture_root.resolve(strict=True) if args.capture_root else directory
        reuse = import_capture(directory, args.suite, engine_hash, cases, recipes, args.capture_encoding, root)

    def safe_execute(engine, adapter, recipe, folder):
        try:
            return execute(engine, adapter, recipe, folder, args.timeout)
        except (OSError, ValueError) as exc:
            return {"termination": "execution_unavailable", "reason": str(exc)}, None

    def replay(key):
        current_adapter = state_adapter if key in state_keys else adapter
        prior_adapter = version_state_adapter if key in state_keys else other_adapter
        current = (reuse(key) if reuse else
                   safe_execute(engine, current_adapter, recipes[key], output / "captures" / key / "candidate"))
        legacy = safe_execute(version, prior_adapter, recipes[key], output / "captures" / key / "version") if version else None
        return key, (current, legacy)

    with ThreadPoolExecutor(max_workers=args.jobs) as workers:
        captures = dict(workers.map(replay, keys))
    tally = Counter()
    with (output / "cases.jsonl").open("xb") as stream:
        for case in selected:
            conditions = []
            for key in cases[case]:
                (receipt, current), legacy = captures[key]
                contract = contracts.get((case, key), contracts.get((case, None)))
                native = compare(contract, current)
                prior_native = compare(contract, legacy[1]) if legacy else None
                if legacy is None:
                    version_outcome = "not_requested"
                elif current is None or legacy[1] is None:
                    version_outcome = "execution_unavailable"
                else:
                    version_outcome = ("identical_observation" if current == legacy[1] and
                                       receipt["exit_code"] == legacy[0]["exit_code"] else "different_observation")
                conditions.append({"condition_key": key, "native": native, "version_capture": version_outcome,
                                   "prior_native": prior_native, "candidate_run": receipt,
                                   "version_run": legacy[0] if legacy else None,
                                   "change_from_native": change_from_native(native["outcome"],
                                                                            prior_native["outcome"] if prior_native else None)})
            states = {item["native"]["outcome"] for item in conditions}
            if "different" in states:
                outcome = "different"
            elif states == {"matched_scoped"}:
                outcome = "matched_scoped"
            elif states == {"execution_unavailable"}:
                outcome = "execution_unavailable"
            else:
                outcome = "unverified"
            tally[outcome] += 1
            result = {"id": case, "outcome": outcome, "conditions": conditions}
            if case in saved_routes:
                result['saved_evidence'] = saved_routes[case]
            stream.write(encode(result) + b"\n")
    if sha256(engine.read_bytes()).hexdigest() != engine_hash or (
            version and sha256(version.read_bytes()).hexdigest() != version_hash):
        raise ValueError("An engine changed during the run")
    summary = {"mode": "compatibility", "engine_sha256": engine_hash, "native_sha256": NATIVE_SHA256,
               "version_engine_sha256": version_hash, "outcomes": dict(tally)}
    summary['replay_inputs'] = {
        'suite': args.suite,
        'expectations_sha256': sha256(expectation_bytes).hexdigest() if expectation_bytes is not None else None,
        'comparator_sha256': comparator,
        'conditions_sha256': identity({case: cases[case] for case in selected}),
        'candidate_adapter': 'builtin-pyemuera' if args.adapter is None else identity(adapter),
        'prior_adapter': None if version is None else
                         ('builtin-pyemuera' if args.version_adapter is None else identity(other_adapter)),
        'candidate_capture': 'reused' if reuse else 'executed',
        'comparison_host': {'os': sys.platform, 'python': sys.implementation.name,
                            'python_version': list(sys.version_info[:3])},
    }
    if (state_adapter is not adapter and reuse is None) or version_state_adapter is not other_adapter:
        summary['replay_inputs']['state_observer_sha256'] = sha256(STOPPED_STATE_OBSERVER.read_bytes()).hexdigest()
    if capture_source is not None:
        summary['candidate_capture_source'] = capture_source
    if saved_routes:
        summary['saved_evidence'] = {'cases': len(saved_routes), 'results': 'cases.jsonl'}
    return summary


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("suite", choices=SUITES)
    cli.add_argument("--mode", choices=("compatibility", "native"), default="compatibility")
    cli.add_argument("--engine", type=Path, help="Candidate executable or zipapp")
    cli.add_argument("--adapter", type=Path, help="JSON adapter for the candidate")
    cli.add_argument("--version-engine", type=Path, help="Also compare this engine against Native expectations")
    cli.add_argument("--version-adapter", type=Path)
    cli.add_argument("--captured-run", type=Path, help="Reuse the pinned candidate capture from a version replay")
    cli.add_argument("--capture-root", type=Path, help="Separate root containing the captured streams")
    cli.add_argument("--capture-encoding", choices=sorted(ENCODINGS), default="utf-8")
    cli.add_argument("--compatibility-capture-zip", type=Path,
                     help="Compare against new Native contracts using a published compatibility replay capture")
    cli.add_argument("--capture-platform", choices=("windows", "linux"),
                     help="Platform of the observations inside --compatibility-capture-zip")
    cli.add_argument("--native", type=Path, help="Pinned Emuera1824+v24 executable used in Native observation mode")
    cli.add_argument("--lock-dir", type=Path, help="Existing shared Native/measurement lock directory")
    cli.add_argument("--output", required=True, type=Path, help="New result directory")
    cli.add_argument("--case", action="append", default=[], help="Select one case ID; repeatable")
    cli.add_argument("--jobs", type=int, default=4)
    cli.add_argument("--timeout", type=float, default=15)
    args = cli.parse_args(argv)
    if not (1 <= args.jobs <= 16 and 0 < args.timeout <= 120):
        cli.error("Expected 1..16 jobs and a timeout no longer than 120 seconds")
    if args.mode == "compatibility" and (not args.engine or args.native):
        cli.error("Compatibility mode requires --engine; --native is for Native observation mode")
    if bool(args.compatibility_capture_zip) != bool(args.capture_platform) or (
            args.compatibility_capture_zip and (args.mode != "compatibility" or args.captured_run or args.adapter)):
        cli.error("Archived compatibility captures need a platform and the built-in compatibility adapter")
    if args.mode == "native" and (not args.native or not args.case or args.engine or args.version_engine
                                  or not args.lock_dir):
        cli.error("Native observation requires --native, --lock-dir and at least one --case")
    try:
        cases, recipes = plan(args.suite)
        selected = sorted(set(args.case) or cases.keys())
        if set(selected) - cases.keys():
            raise ValueError("Unknown case ID")
        output = args.output.resolve()
        output.mkdir()
        if args.mode == "native":
            exe = args.native.resolve(strict=True)
            if sha256(exe.read_bytes()).hexdigest() != NATIVE_SHA256:
                raise ValueError("Native executable SHA-256 mismatch")
            keys = sorted({key for name in selected for key in cases[name]})
            result = {"mode": "native", "native_sha256": NATIVE_SHA256,
                      "cases": {name: cases[name] for name in selected},
                      "runs": {key: observe_native(exe, recipes[key], output / "captures" / key,
                                                  args.timeout, args.lock_dir) for key in keys}}
        else:
            result = acceptance(args, cases, recipes, selected, output)
        (output / "summary.json").write_bytes(encode(result) + b"\n")
        print(json.dumps(result, ensure_ascii=False))
        if args.mode == "native":
            return int(any(not (row.get("outputlog_sha256") or row.get("analysis_log_sha256"))
                           for row in result["runs"].values()))
        return int(bool(set(result["outcomes"]) - {"matched_scoped"}))
    except (OSError, ValueError, RuntimeError) as exc:
        cli.exit(2, f"{cli.prog}: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
