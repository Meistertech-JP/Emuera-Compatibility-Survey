"""Read Native logs and debugger values for the P6 alternate routes."""
from functools import cache
from io import BytesIO
import json
import re
import subprocess
import threading
from zipfile import ZipFile

from observe_350_state_common import (
    EVIDENCE, LOG, NATIVE, NATIVE_SHA256, PYTHON, check, digest, file_ref, hashes,
    isolated, member, observations, read, result, stage, stop_checks, verified,
)


@cache
def compact(replay):
    """Keep the debug WAIT release, ABS tape and slot-0 selection. Exclude PRINT cases."""
    folder = replay.root / "compact"
    folder.mkdir()
    with ZipFile(NATIVE / "compact-native-observations-06.zip") as z:
        plan = observations(z)["plan"]["cases"]
        with ZipFile(BytesIO(z.read("fixtures.zip"))) as old, ZipFile(folder / "in.zip", "x") as out:
            entries = {k: v for k, v in json.loads(old.read("manifest.json")).items()
                       if v["kind"] in ("fault", "abs", "save")}
            check(len(entries) == 3, "Unexpected compact cases")
            for cid, spec in entries.items():
                recipe = replay.recipes[spec["key"]]
                check(hashes(recipe["files"]) == spec["files"] and recipe["arguments"] == spec["argv"]
                      and recipe["stdin_hex"] == spec["stdin_hex"], "Compact fixture changed")
                for name, pin in spec["files"].items():
                    path = cid + "/" + name
                    out.writestr(path, verified(old.read(path), pin))
            out.writestr("manifest.json", json.dumps(entries))
        replay.observer(z, "observe.py", "565a45b358a81b2522c0db568fa4766388c122685e5764e22f171eb446ed6ddd",
                        folder, replay.engine, "in.zip", "out")
    receipt = read(folder / "out/receipt.json")
    check(receipt["engine_sha256"] == replay.pin and receipt["cases"].keys() == entries.keys(),
          "Compact observer incomplete")
    return {r["case_id"]: (receipt["cases"][r["case_id"]], r["native"]) for r in plan
            if r["case_id"] in entries}


def compact_case(replay, cid, key):
    run, native = compact(replay)[cid]
    check(run["key"] == key, "Wrong compact key")
    folder = replay.root / "compact/out" / cid
    checks = {"completed": run["exit"] == 0}
    if cid == "SAVEWRITE01":
        lines = (folder / "stdout.bin").read_bytes().decode().splitlines()
        lines = [line.removeprefix("> ") for line in lines]
        positions = [lines.index(s) if s in lines else -1 for s in native["markers"]]
        checks.update(ordered_markers=positions == sorted(positions) and min(positions) >= 0,
                      slot_written=run["slot0_written"])
        return result(key, run, checks, native_markers=native["markers"], stdin_hex="300a",
                      scope="Empty slot 0 and AFTER_SAVE. JSON bytes are candidate-only.")
    log = file_ref(native["selected_native_log"])
    checks["both_waits"] = (folder / "outputlog.bin").read_bytes() == log
    return result(key, run, checks, native_log_sha256=digest(log), input_hex="0a0a")


def debugger_values(fixture, text):
    if fixture.startswith("case289"):
        return {k: int(v) for k, v in re.findall(r"(\w+:\d+)=(-?\d+)", text)}
    if fixture == "swap-error":
        return {k: int(v) for k, v in re.findall(r"(D:[01])\s+(\d+)", text)}
    if fixture == "num-assign-badindex":
        return {k.replace("V", "ZZV:"): int(v) for k, v in re.findall(r"(V[01]|[ABCEF])=(\d+)", text)}
    return {}


@cache
def stopped(replay):
    """Recover the observer's input bundle, using the integrated pyz for its engine pin."""
    folder = replay.root / "stopped"
    folder.mkdir()
    with ZipFile(NATIVE / "stopped-state-04-observations.zip") as z:
        doc = observations(z)
        fixtures, refs = [], {}
        with ZipFile(folder / "in.zip", "x") as out:
            for case in doc["plan"]["cases"]:
                name, key = case["fixture"], case["id"]
                files = {n: member(z, ref) for n, ref in case["input_files"].items()}
                check(files == replay.recipes[key]["files"], "Changed stopped fixture")
                log, = [member(z, ref) for ref in case["native"] if "outputlog" in ref["kind"]]
                readings = [member(z, ref).decode("utf-8-sig") for ref in case["native"]
                            if ref["kind"] == "archived_native_direct_debugger_readback"]
                debug = readings[-1] if readings else ""
                if name.endswith("-control"):
                    variable = "D" if name == "swap-control" else "ZZV"
                    after = log.decode("utf16").splitlines()[-1]
                    values = {f"{variable}:{i}": int(v) for i, v in re.findall(r"[DV]([01])=(\d+)", after)}
                    check(len(values) == 2, "Incomplete control readback")
                else:
                    values = debugger_values(name, debug)
                    check(all(debugger_values(name, t) == values for t in readings),
                          "Inconsistent Native debugger readings")
                refs[key] = name, log, debug, values
                if name == "case289-dec-nonlvalue":
                    continue  # compact's observer uses the original debug launch
                for path, data in files.items():
                    out.writestr(name + "/" + path, data)
                fixtures.append(dict(fixture=name, inputs=case["input_files"],
                                     input_lines=case["observer_local_input_lines"],
                                     selected_names=list(values)))
            out.writestr("plan.json", json.dumps(dict(engine_sha256=replay.pin, fixtures=fixtures,
                                                       observer_sha256=doc["observer"]["sha256"])))
        replay.observer(z, "observe.py", "c56474790673e25c9e2cc00b335d308b113d5c56a240ecc3854ab4bfb509906c",
                        folder, replay.engine, "in.zip", "out")
    return refs


def stopped_case(replay, cid, key):
    name, native, debug, values = stopped(replay)[key]
    if name == "case289-dec-nonlvalue":
        data, _ = compact(replay)[cid]
        check(data["key"] == key, "Wrong debug fixture")
        diag, selected = data["diagnostic"], data["selected"]
        console = data["stdout"]
        log = replay.root / "compact/out" / cid / "game" / LOG
    else:
        base = replay.root / "stopped/out"
        data = read(base / (name + ".json"))
        check(data["engine_sha256"] == replay.pin, "Wrong observer engine")
        diag, selected = data["diagnostic"], data["selected_values"]
        console = data["console"]
        log = base / (name + ".outputlog-0.bin")
    lines = native.decode("utf16").splitlines()
    if name.endswith("-control"):
        checks = dict(outputlog=log.read_bytes() == native, selected=selected == values,
                      completed=diag is None and data["exit_reason"] == "quit")
    else:
        location = re.search(r"(\w+\.ERB)の(\d+)行目でエラー", debug)
        body = re.search(r"エラー内容：([^\r\n]+)", debug)[1]
        required = 6 if name == "case289-dec-readonly" else 5 if name.startswith("case289") else (
            2 if name == "swap-error" else 7)
        check(len(values) == required, "Incomplete Native debugger readback")
        checks = dict(selected=values == selected, stop=diag is not None and
                      (diag["file"], diag["line"], diag.get("body", diag.get("message"))) ==
                      (location[1], int(location[2]), body))
        if name.startswith("case289"):
            checks["pre_fault_log"] = log.read_bytes() == native
            checks["prefix"] = console.splitlines() == lines + ["※※※ログファイルをemuera.logに出力しました※※※"]
        else:
            stop_line = next(i for i, s in enumerate(lines) if s.startswith(location[0]))
            checks["prefix"] = console.splitlines() == lines[:stop_line]
    return result(key, dict(fixture=name, selected=selected, diagnostic=diag, seed=123,
                            input_sha256=hashes(replay.recipes[key]["files"])), checks,
                  native_log_sha256=digest(native), native_selected=values)


def rng(replay, cid, key):
    success = cid.endswith("MAXVALUE")
    archive = "rand-maxvalue-platform-comparison" if success else "rand-live-state-platform-complete"
    with ZipFile(NATIVE / (archive + ".zip")) as z:
        pins = json.loads(z.read("manifest.json"))["members"]

        def source(path):
            return verified(z.read(path), pins[path])

        check(all(source(f"fixtures/{cid}/{n}") == v for n, v in replay.recipes[key]["files"].items()),
              "Wrong RNG fixture")
        native = source(f"native/{cid}/native.log")
        run = replay.cli(key)
        checks = (dict(completed=run.code == 0, outputlog=run.log == native)
                  if success else stop_checks(native, run))
        paths = sorted((run.game / ".pyemuera/text-sav").glob("txt*.txt"))
        names = ["before", "before-verify"] + (["after"] if success else [])
        checks["snapshot_set"] = [p.name for p in paths] == [f"txt{i:02}.txt" for i in range(len(names))]
        snapshots = []
        for i, name in enumerate(names):
            expected = source(f"native/{cid}/native-{name}.txt")
            fields = expected.decode("utf-8-sig").split("|")
            slots = fields[-2].split(",")
            check(fields[-1] == "END625" and len(slots) == 625 and
                  all(re.fullmatch(f"{j}=-?[0-9]+", v) for j, v in enumerate(slots)), "Bad RNG reference")
            path = run.game / f".pyemuera/text-sav/txt{i:02}.txt"
            raw = path.read_bytes() if path.is_file() else b""
            checks[name] = raw == expected
            snapshots.append(dict(phase=fields[2], slots=len(slots), native=digest(expected), actual=digest(raw)))
        return run.compare(key, native, checks, snapshots=snapshots)


def text_bytes(replay, cid, key):
    base = EVIDENCE / "textio-gate-readback-historical"
    spec = read(base / "index.json")["cases"][cid]
    check({f["file"]: f["sha256"] for f in spec["inputs"]} == hashes(replay.recipes[key]["files"]),
          "Wrong TEXTIO inputs")
    run = replay.cli(key)
    raw = (run.game / ".pyemuera/text-root/txt07.txt").read_bytes()
    checks = {"completed": run.code == 0}
    refs = {}
    for f in spec["outputs"]["Emuera"]:
        path = f["file"]
        ref = verified((base / path).read_bytes(), f["sha256"])
        refs[path] = digest(ref)
        checks[path] = ref == (raw if path.endswith("txt07.txt") else run.log)
    check(len(refs) == 4, "Incomplete TEXTIO reference")
    return result(key, run.record, checks, native=refs, txt07_sha256=digest(raw))


def convert(replay, item, cases):
    key, = item["terminal_keys"]
    successor = item["related_main_id"]
    other, = cases[successor]
    doc = read(EVIDENCE / "review05-archived-boundaries" / item["id"] / "native.json")
    original, corrected = map(file_ref, doc["sources"])
    a, b = replay.cli(key), replay.cli(other)
    values = doc["values"]
    checks = stop_checks(original, a)
    checks["six_conversions"] = a.out[1:] == values["before_stop"]
    completed = values["successor_completed"]
    check(len(completed) == 9 and all(line in corrected.decode("utf16").splitlines() for line in completed),
          "Incomplete revised reference")
    return [a.compare(key, original, checks),
            b.compare(other, corrected, dict(completed=b.code == 0,
                      conversions=[s for s in b.out if s.startswith(("CV", "DONE_CONVERT"))] == completed),
                      related_main_id=successor)]


def jsonl_session(engine, game):
    """Same v2 host as the 3.2 GRAPHICS234 Peer. No Tk, pointer or desktop."""
    cmd = [*PYTHON, str(engine), ".", "--jsonl-api", "--jsonl-version", "2"]
    with (game.parent / "stderr.bin").open("xb") as err, subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, **isolated(game)) as proc:
        timer = threading.Timer(30, proc.kill)
        timer.start()
        try:
            hello = json.loads(proc.stdout.readline())
            check(hello["type"] == "hello" and hello["protocol"] == "pyemuera.jsonl.2", "Wrong hello")
            epoch, count, attached = hello["epoch"], 0, False

            def send(method, **params):
                nonlocal count
                count += 1
                req = dict(protocol=hello["protocol"], session=hello["session"], epoch=epoch,
                           id=str(count), method=method, params=params)
                proc.stdin.write((json.dumps(req) + "\n").encode())
                proc.stdin.flush()

            send("client.attach", host_capabilities=["viewport", "font.measure", "input.edit"])
            diagnostics = []
            for raw in proc.stdout:
                msg = json.loads(raw)
                event = msg.get("event")
                if msg.get("id") == "1":
                    attached = msg["ok"]
                if event == "state.changed":
                    epoch = msg["epoch"]
                elif event == "frame.present":
                    send("frame.ack", frame_id=msg["frame_id"])
                elif event == "host.request":
                    op = msg["operation"]
                    if op == "viewport":
                        reply = dict(width=900, height=120, dpi=96, focused=True)
                    elif op == "font.measure":
                        reply = dict(width=len(msg["params"]["text"])*9, height=19, ascent=15, descent=4)
                    else:
                        check(op == "input.edit", "Unknown host operation")
                        reply = dict(text=msg["params"]["text"])
                    send("host.reply", request_id=msg["request_id"], result=reply)
                elif event == "diagnostic":
                    diagnostics.append({k: msg[k] for k in ("file", "line", "diagnostic_message")})
                elif event == "session.ended":
                    check(attached, "Host attachment failed")
                    proc.stdin.close()
                    proc.stdout.read()
                    return msg["reason"], diagnostics, proc.wait()
            raise ValueError("Missing session.ended")
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()


def graphics(replay, item, key):
    cid = item["id"]
    base = EVIDENCE / "review05-graphics234"
    doc = read(base / cid / "native.json")
    receipt = read(base / "receipt.json")
    binding = item["fixed_222"]["readback"]
    check(receipt["native_sha256"] == NATIVE_SHA256 and
          receipt["cases"][cid]["registered_case"] == binding["registered_case_id"], "Wrong graphics record")
    ref = binding["native_observation"]
    native = verified((EVIDENCE / "multi-group-101-20261117" / ref["path"]).read_bytes(), doc["raw_log_sha256"])
    expected = doc["values"]
    check(digest(native) == ref["sha256"] and
          [native.decode("utf16").splitlines()[i-1] for i in doc["marked_lines"]] == expected["markers"],
          "Native graphics markers changed")
    files = replay.recipes[key]["files"].copy()
    source, = [n for n in files if n.endswith(".ERB")]
    files["ERB/SEARCHBOUND01.ERB"] = verified(files.pop(source), read(base / cid / "windows.json")["run"]["source_sha256"])
    game = replay.root / "graphics" / key[:16] / "game"
    game.parent.mkdir(parents=True)
    stage(game, dict(replay.recipes[key], files=files))
    finish, diag, code = jsonl_session(replay.engine, game)
    log = (game / LOG).read_bytes()
    markers = [s for s in log.decode("utf16").splitlines() if s.startswith(
        ("BEGIN234", "DONE234", "B234", "O234", "V=", "R=", "S=", "E=", "T=", "SETUPG=", "ENDOBS234"))]
    stop = expected["stop"]
    checks = dict(ordered_markers=markers == expected["markers"], diagnostic=diag == ([stop] if stop else []),
                  session_end=finish == ("game_error" if stop else "normal"),
                  host_exit=code == int(bool(stop)))
    return result(key, dict(folder=game.parent.relative_to(replay.root).as_posix(), input_sha256=hashes(files),
                            finish=finish, exit_code=code, diagnostics=diag, markers=markers, log_sha256=digest(log)),
                  checks, native_log_sha256=digest(native), scope="JSONL v2 ERB-visible state, no pixels or timing")
