"""Additional P6 observations. These never change the terminal verdict."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from zipfile import ZipFile

from replay_350_evidence import NATIVE, NATIVE_SHA256, ROOT, check, plan, read, read_rows, repository_file
from native_expectations import lines
from native_replay import execute, read_adapter

LOGS = {"before_input": "native-before-terminal-input.zip",
        "observer_log": "native-unattended-followup.zip", "quit_log": "alternate-captures.zip"}
OPERATORS = ROOT / "evidence/review05-reached-operators-and-classic"
CLOCKS = ROOT / "evidence/review05-live-clock-intervals"
SENTINELS = "GETTIME_INTERVAL_SENTINELS_20261114"


def digest(raw):
    return sha256(raw).hexdigest()


def verified(data, expected):
    check(digest(data) == expected, "Supplementary input or capture hash mismatch")
    return data


def compare_logs(item, runs, recipes, folder):
    cid, route = item["id"], item["route"]
    targets = item["review_684"].get("conditions", [])
    if route == "quit_log":
        targets = [dict(condition_key=k, member=f"quit-observer/{k}/outputlog.bin") for k in runs]
    check({t["condition_key"] for t in targets} == runs.keys(), f"Incomplete log coverage for {cid}")
    result = []
    with ZipFile(NATIVE / LOGS[route]) as z:
        for target in targets:
            key, member = target["condition_key"], target["member"]
            recipe = recipes[key]
            name = member[:-4] + ".json" if route != "quit_log" else f"quit-observer/{key}/receipt.json"
            saved = json.loads(z.read(name))
            check(saved["native_sha256"] == NATIVE_SHA256 and cid in saved["ids"]
                  and saved.get("condition_key", saved.get("key")) == key
                  and saved.get("candidate_args", recipe["arguments"]) == recipe["arguments"],
                  f"Native input mismatch for {cid}")
            original = {n: v if isinstance(v, str) else v["sha256"] for n, v in saved["original_files"].items()}
            check(original == {n: digest(v) for n, v in recipe["files"].items()}, f"Fixture changed for {cid}")
            ref = saved.get("log", saved.get("output"))
            check(ref["path"] == member, f"Unexpected Native log for {cid}")
            expected = lines(verified(z.read(member), ref["sha256"]).decode("utf-16"))
            channel = "stdout"
            if route == "before_input":
                check(expected[-1] == "" and expected[-2] == saved["marker"]
                      and len(expected) - 1 == saved["compared_lines"], f"Missing boundary for {cid}")
                expected.pop()  # Only the output through the marker before the trailing INPUT.
            elif route == "observer_log":
                evaluation = saved["evaluation"]
                channel, = evaluation["matches"]
                check(evaluation["matches"][channel] == "exact" and evaluation.get("all_input_posted", True),
                      f"Unknown observer scope for {cid}")
            else:
                check(saved["comparison"] == "match", f"Not a registered quit observer for {cid}")
                # Only warning line numbers after the recorded OUTPUTLOG insertions move.
                pattern = r"^(警告Lv[0-9]+:" + re.escape(Path(saved["erb"]).name) + r":)([0-9]+)(行目:)"
                def prior_line(match):
                    n = int(match[2])
                    return match[1] + str(n - sum(x < n for x in saved["observer_lines"])) + match[3]
                expected = [re.sub(pattern, prior_line, row, flags=re.I) for row in expected]
            run = runs[key]["candidate_run"]
            ref_now = run.get("streams", {}).get(channel)
            actual = []
            if ref_now:
                raw = (folder / "captures" / key / "candidate" / (channel + ".bin")).read_bytes()
                actual = lines(verified(raw, ref_now["sha256"]).decode("utf-16" if channel == "outputlog" else "utf-8"))
            if route == "before_input":
                actual = actual[:len(expected)]
            ok = actual == expected and (route != "quit_log" or run["exit_code"] == 0)
            result.append(dict(key=key, member=member, native_sha256=ref["sha256"], channel=channel,
                               compared_lines=len(expected), matched=ok))
    return result


def clock_values(name, raw, interval):
    verifier = runpy.run_path(str(CLOCKS / "verify_intervals.py"))
    text = raw.decode("utf-16").splitlines()
    if name == SENTINELS:
        fields = [x for x in text if x.startswith(("BEFORE_NUM=", "BEFORE_STR=", "AFTER_NUM=", "AFTER_STR="))]
        check(fields[:2] == ["BEFORE_NUM=101,102,103,104,105,106,107", 'BEFORE_STR="OLD_ZERO","OLD_ONE"']
              and len(fields) == 4, "Clock sentinels missing")
        a, = re.findall(r"^AFTER_NUM=([0-9]{17}),102,103,104,105,106,107$", fields[2])
        b, = re.findall(r'^AFTER_STR=(.+),"OLD_ONE"$', fields[3])
        return {k: verifier["checked_value"](v, k, interval) for k, v in (("TIME", a), ("TIMES", b))}
    if name == "CLOCKLIVE199":
        order = "TIME1 TIMES1 MS1 SEC1 TIME2 TIMES2 MS2 SEC2 CASE199_DONE".split()
        check([v.split("=")[0] for v in text if v.split("=")[0] in order] == order, "Clock order changed")
    else:
        check(re.search(r"(?ms)^[0-9]{17},0,0,0,0,0,0$.*^[0-9/ :]+,$", "\n".join(text)), "P37 order changed")
    return verifier["compare_log"](raw, name, interval)[0]


def derived(engine, host, name, folder, timeout):
    """Reuse the recorded observer functions without running a driver pinned to an old engine."""
    operator = name.endswith("-uncalled")
    if operator:
        previous = OPERATORS / "final-b786d4dd"
        receipt = read(previous / f"{host}-{sys.implementation.name}.json")["cases"][name]
        files = {n: verified((OPERATORS / name / "fixture" / n).read_bytes(), h)
                 for n, h in receipt["input_sha256"].items()}
        native = read(OPERATORS / name / "native.json")
        check(native["engine_sha256"] == NATIVE_SHA256, "Wrong Native operator reference")
        raw = verified((OPERATORS / name / "native.log").read_bytes(), receipt["native_log_sha256"])
        select = runpy.run_path(str(previous / "replay.py"))["operator_selection"]
    else:
        with ZipFile(NATIVE / "clock-observations.zip") as z:
            inputs = json.loads(z.read(host + ".json"))["inputs"][name]
        files = {n: verified(repository_file(ROOT, r["path"]).read_bytes(), r["sha256"]) for n, r in inputs.items()}
        if name == SENTINELS:
            doc = read(ROOT / f"evidence/case-condition-comparisons/cases/{name}.json")["observations"]["observations"]
            ref = doc[0]["value"]["archived_interval_runs"]["native-01"]
            path = f"evidence/finite-command-observations-archived/{name}/native-01.log"
            raw = verified((ROOT / path).read_bytes(), doc[1]["value"]["additional_saved_evidence_sha256"][path])
            window = [ref["started_local"], ref["finished_local"]]
        else:
            native = read(CLOCKS / name / "native-01.json")
            check(native["engine_sha256"] == NATIVE_SHA256, "Wrong Native clock reference")
            raw = verified(repository_file(ROOT, native["raw"]["path"]).read_bytes(), native["raw"]["sha256"])
            window = native["local_start_and_end"]
        clock_values(name, raw, window)
    recipe = dict(files=files, arguments=["."], empty_dirs=[] if name == SENTINELS else ["CSV"], stdin_hex="")
    start = datetime.now().astimezone()
    run, data = execute(engine, read_adapter(None, engine), recipe, folder / name, timeout)
    interval = [start.isoformat(), datetime.now().astimezone().isoformat()]
    result = dict(fixture=name, input_sha256={k: digest(v) for k, v in files.items()},
                  native_log_sha256=digest(raw), candidate_run=run, local_interval=interval, matched=False)
    if not data:
        return result
    try:
        if operator:
            result["selected"] = select(raw.decode("utf-16"), data["stdout"], data["stderr"])
            result["matched"] = run["exit_code"] == 1 and result["selected"] == native["selected"]
        elif data.get("outputlog") is not None:
            result["selected"] = clock_values(name, (folder / name / "outputlog.bin").read_bytes(), interval)
            result["matched"] = run["exit_code"] == 0
    except (ValueError, TypeError) as error:
        result["difference"] = str(error)
    return result


def archived_probe(engine, route, folder, host):
    # Only these two reviewed, self-contained CLI observers. No GUI or Native launch.
    if route == "skip_collision":
        archive, script, inputs = "skip-and-collision-followup.zip", "observe.py", "fixture.zip"
        arguments = [str(engine), inputs, "results"]
    else:
        archive, script, inputs = "twait-zero-suspension-followup.zip", "replay.py", "twait-fixture.zip"
        arguments = ["--out", "results"]
    folder.mkdir(parents=True)
    with ZipFile(NATIVE / archive) as z:
        record = json.loads(z.read("observations.json"))
        check(record["native_sha256"] == NATIVE_SHA256, "Bad observer reference")
        for name in (script, inputs):
            (folder / name).write_bytes(z.read(name))
        if route == "twait_zero":
            (folder / "PyEmuera.pyz").write_bytes(engine.read_bytes())
            entry, = record["plan"]["cases"]
            native = verified(z.read(entry["id"] + "/native-outputlog.bin"), entry["native"]["raw"])
    proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", script, *arguments],
                          cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
    (folder / "observer.stdout").write_bytes(proc.stdout)
    (folder / "observer.stderr").write_bytes(proc.stderr)
    result = dict(probe=archive, exit=proc.returncode, saved_engine_sha256=record["pyz_sha256"], matched=False)
    if proc.returncode == 0:
        base = folder / "results"
        receipt = read(base / "receipt.json")
        check(receipt["engine_sha256"] == digest(engine.read_bytes()), "Probe used another engine")
        if route == "skip_collision":
            result["basis"] = "archived_observer_assertions_and_prior_receipts"
            result["matched"] = receipt["cases"] == {
                v["case_id"]: v[host] for v in record["conditions"].values()}
        else:
            result["basis"] = "native_before_wait_and_host_stopped_cli_only"
            result["matched"] = all(receipt["probes"][k]["host_stopped"] and
                lines((base / (k + ".stdout.bin")).read_bytes().decode()) == lines(native.decode("utf-16"))
                for k in ("empty", "ordinary-enter"))
    return result


def additional_checks(engine, host, routes, out, timeout):
    if not routes:
        return []
    main = read_rows(out / "main/cases.jsonl", "id")
    _, recipes = plan("main")
    results, done = [], {}
    for item in routes:
        cid, route = item["id"], item["route"]
        checks = []
        if route in LOGS:
            runs = {c["condition_key"]: c for c in main[cid]["conditions"]}
            checks.extend(compare_logs(item, runs, recipes, out / "main"))
        if "successor" in item:
            link = item["successor"]
            other = main[link["successor_id"]]
            for c in other["conditions"]:
                if c["condition_key"] in link["condition_keys"]:
                    obs = c["native"]
                    checks.append(dict(successor=other["id"], key=c["condition_key"],
                                       matched=bool(obs["checks"]) and obs["outcome"] == "matched_scoped"))
        if route in ("called_operator", "p37", "clock_interval"):
            name = cid.split("_", 1)[1] if route == "called_operator" else cid.split("_")[0]
            if cid == SENTINELS:
                name = cid
            if name not in done:
                done[name] = derived(engine, host, name, out / "extra", timeout)
            checks.append(done[name])
        if route in ("skip_collision", "twait_zero"):
            if route not in done:
                done[route] = archived_probe(engine, route, out / "extra" / route, host)
            checks.append(done[route])
        if checks:
            outcome = "matched_scoped" if all(c["matched"] for c in checks) else "different_or_unavailable"
            results.append(dict(id=cid, route=route, outcome=outcome, checks=checks))
    return results
