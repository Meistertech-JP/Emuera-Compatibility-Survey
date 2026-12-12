"""Save comparisons, keeping physical slots and product-only formats distinct."""
from functools import cache
import json
from zipfile import ZipFile

from observe_350_state_common import (
    EVIDENCE, HOST, NATIVE, NATIVE_SHA256, check, digest, file_ref, hashes, member,
    observations, read, result, stop_checks, verified,
)
from observe_350_state_probes import compact_case

TEXT = [".", "--save-format", "emuera-text"]


def menu(replay, cid, key):
    spec = read(EVIDENCE / f"case-condition-comparisons/cases/{cid}.json")["observations"]["conditions"]
    recipe = replay.recipes[key]
    ref, = [s for s in spec.values() if hashes(recipe["files"]) ==
            {n: r["sha256"] for n, r in s["archived_inputs"].items()}]
    check((recipe["arguments"], recipe["stdin_hex"]) == (ref["options"], ref["stdin_hex"]), "Menu tape changed")
    run = replay.cli(key)
    markers = ref["expected_markers"]
    lines = iter(s.removeprefix("> ") for s in run.out)
    checks = dict(ordered_markers=all(any(line.startswith(m) for line in lines) for m in markers))
    if cid == "SAVELOADALLOW01":
        checks["before_selection"] = (run.code == 1 and "E_INPUT_EOF:" in run.err and
                                      not (run.game / ".pyemuera/saves/0.json").exists())
    else:
        checks["eventload"] = run.code == 0
    return result(key, run.record, checks, native_markers=markers,
                  scope="Recorded Native screen markers only. Each engine uses its own slot format.")


@cache
def data_query(replay, key, text):
    if not text:
        return replay.cli(key)
    files = replay.recipes[key]["files"].copy()
    files["save71.sav"] = files.pop(".pyemuera/saves/71.json")
    name = "chara_dqb_corrupt_20261116.dat"
    files["dat/" + name] = files.pop(".pyemuera/character-data/" + name)
    with ZipFile(NATIVE / "alternate-captures.zip") as z:
        runs = json.loads(z.read(f"data-query/{HOST}/manifest.json"))["runs"]
        check(len(runs) == 3 and all(r["argv"] == TEXT and hashes(files) == {
            f["path"]: f["sha256"] for f in r["changed_files"] if not f["path"].startswith(".pyemuera/")}
            for r in runs if "changed_files" in r), "Changed CHKDATA layout")
    return replay.launch(key, "query-text", files=files, args=["--debug", *TEXT])


def query(replay, cid, key):
    text = "CHKDATA" in cid
    run = data_query(replay, key, text)
    native = (EVIDENCE / "data-query-boundary-original-historical" / cid / "native.log").read_bytes()
    if text:
        return run.compare(key, native, dict(complete=run.code == 0, entire_log=run.log == native),
                           scope="Native text slot 71. JSON diagnostics excluded.")
    # This shared JSON run reaches CHKCHARA after two format-specific CHKDATA messages.
    def section(log):
        lines = log.decode("utf16").splitlines()
        start = next(i for i, line in enumerate(lines) if line.startswith("BEFORE CHKCHARA_EXPR_CORRUPT "))
        return lines[start:]
    def messages(log):
        return [s for s in log.decode("utf16").splitlines() if s.startswith("S0_OBS CHKDATA_")]

    return run.compare(key, native, dict(complete=run.code == 0, chara_through_done=section(run.log) == section(native)),
                       separate_diagnostics=dict(native_text=messages(native), candidate_json=messages(run.log)),
                       scope="Empty character file. CHKDATA in the earlier JSON segment is separate.")


def corrupt_global(replay, cid, key):
    with ZipFile(NATIVE / "native-text-global-followup.zip") as z:
        spec, = [r for r in json.loads(z.read("plan.json"))["cases"] if r["id"] == cid]
    files = {n: file_ref(ref) for n, ref in spec["source_inputs"].items()}
    check(hashes(files) == spec["fixture"] and files == {**replay.recipes[key]["files"],
          "global.sav": files["global.sav"]}, "Wrong corrupt text fixture")
    run = replay.launch(key, cid, files=files, args=TEXT)
    native = file_ref(spec["historical_native_log"])
    return run.compare(key, native, dict(complete=run.code == 0, partial_restore=run.log == native,
                       preserved=(run.game / "global.sav").read_bytes() == files["global.sav"]))


def load_chara(replay, key):
    with ZipFile(NATIVE / "native-state-readback-followup.zip") as z:
        spec, = [s for s in observations(z)["plan"]["cases"] if s["id"] == key]
        native = z.read(key + "/native-outputlog.bin")
        run = replay.cli(key)
        if "receipt" in spec:
            ref = spec["receipt"]
            check(digest(native) == ref["log"]["sha256"] and ref["native_sha256"] == NATIVE_SHA256
                  and ref["condition_key"] == key and ref["evaluation"]["matches"] == {"outputlog": "exact"},
                  "Wrong character log")
            return run.compare(key, native, dict(complete=run.code == 0, before_after=run.log == native))
        ref = spec["native"]
        files = hashes(replay.recipes[key]["files"])
        notes = {}
        if ref["mode"] == "native-slot":
            name = "chara_loadchara-boundary.dat"
            files["dat/" + name] = files.pop(".pyemuera/character-data/" + name)
            missing = z.read(key + "/native-layout-missing-slot.bin")
            check("AFTER=0|3|0|10|20" in missing.decode("utf16"), "Native missing-slot control absent")
            notes = dict(native_missing_slot_log_sha256=digest(missing),
                         scope="Identical DAT in each logical slot. Original Native placement reads as missing.")
        check(files == ref["files"] and digest(native) == ref["logs_sha256"], "Wrong character slot")
        checks = stop_checks(native, run, reason=False)
        checks["file_type"] = (run.diag.get("diagnostic_message") == "ファイルデータ型異常"
                               and "ファイルデータ型異常" in native.decode("utf16"))
        return run.compare(key, native, checks, **notes)


def readonly(replay, key):
    """Replay the original three-process observer in both of its recorded formats."""
    folder = replay.root / "readonly"
    folder.mkdir()
    with ZipFile(NATIVE / "read-only-delete-followup.zip") as z:
        doc = observations(z)
        spec = doc["plan"]["cases"][0]["scenario"]
        check(spec["key"] == key and hashes(replay.recipes[key]["files"]) == spec["inputs"],
              "Wrong DELDATA fixture")
        manifest = json.loads(z.read("fixture/manifest.json"))
        native = z.read(key + "/native-deletion-diagnostic.txt")
        before = z.read(key + "/native-before-outputlog.bin")
        after = z.read(key + "/native-outputlog.bin")
        check(before == after and manifest["native_values"] == before.decode("utf16").splitlines()[1:]
              and manifest["probe_sha256"] == spec["before"]["sha256"]
              and spec["before"] == spec["after"] and spec["before"]["readonly"]
              and "5行目" in native.decode("utf16") and "読み込み専用のため削除できません" in native.decode("utf16")
              and spec["inputs"]["ERB/SEARCHBOUND01.ERB"] == manifest["script_sha256"]["DELETE.ERB"]
              and spec["inputs"]["emuera.config"] == manifest["config_sha256"], "Wrong DELDATA reference")
        for name in ("CHECK.ERB", "DELETE.ERB", "emuera.config", "probe.bin"):
            (folder / name).write_bytes(z.read("fixture/" + name))
        (folder / "manifest.json").write_text(json.dumps(dict(manifest, engine_sha256=replay.pin)), encoding="utf8")
        replay.observer(z, "check_delete_visibility.py",
                        "fd26fc004d3a1f690ba54c51cf3b06ca8c35fb69b3211b7f741481cb8106d3ee",
                        folder, ".", replay.engine, "out")
    receipt = read(folder / "out/receipt.json")
    data = {r["format"]: r for r in receipt["results"]}
    check(receipt["engine_sha256"] == replay.pin and data.keys() == {"json", "emuera-text"}, "Incomplete DELDATA")
    checks = {}
    for fmt, row in data.items():
        rejected = folder / "out" / fmt / "reject-stdout.bin"
        checks[fmt + "_stopped"] = rejected.read_bytes().decode().splitlines() == native.decode("utf16").splitlines()[:3]
        checks[fmt + "_preserved"] = row["verified"] and not row["marker_exists"] and (
            row["slot_sha256"] == manifest["probe_sha256"])
    checks["native_restart"] = data["emuera-text"]["checks"]["after"]["observed"] == manifest["native_values"]
    return result(key, data, checks, native_log_sha256=digest(native), native_restart_sha256=digest(before),
                  scope="Native text CHKDATA and rejection. JSON restart visibility is a product-only check.")


@cache
def save_state(replay, key):
    with ZipFile(NATIVE / "save-state-04-observations.zip") as z:
        spec = observations(z)["conditions"][key]
        check({n: member(z, f) for n, f in spec["fixture"].items()} == replay.recipes[key]["files"],
              "Wrong save-state input")
        ref = spec["native"]
        native = member(z, ref["outputlog"])
        if "file" in ref:
            run = replay.launch(key, "global-text", args=TEXT)
            slot = (run.game / ".pyemuera/native-saves/global.sav").read_bytes()
            return run.compare(key, native, dict(complete=run.code == 0, restored=run.log == native,
                               global_saved=slot == member(z, ref["file"])), slot_sha256=digest(slot))
        run = replay.cli(key)
        if "stop" in ref:
            return run.compare(key, native, stop_checks(native, run), scope="Missing ERH, before save")
        slot = run.game / ".pyemuera/saves/3.json"
        if ref["before"]["kind"] == "directory":
            warning = native.decode("utf16").splitlines()[3]
            checks = dict(complete=run.code == 0, warning=("[PyEmuera warning] " + warning) in run.err.splitlines(),
                          continued=[s for s in run.out if s in ("BEFORE", "AFTER")] == ["BEFORE", "AFTER"],
                          directory=slot.is_dir() and not any(slot.iterdir()))
        else:
            checks = stop_checks(native, run)
            checks["missing"] = not slot.exists()
        return run.compare(key, native, checks)


def persist(replay, cid, keys):
    answers = []
    saved = None
    with ZipFile(NATIVE / "persist-savechara-05-observations.zip") as z:
        specs = observations(z)["conditions"]
        for key in keys:
            spec, recipe = specs[key], replay.recipes[key]
            check(spec["case_id"] == cid and
                  {n: member(z, r) for n, r in spec["fixture"].items()} == recipe["files"],
                  "Wrong persistence input")
            native = member(z, spec["native_output"])
            prior = spec["platforms"][HOST]
            if "stop" in prior:
                run = replay.cli(key)
                checks = stop_checks(native, run)
                notes = {}
                if not prior["stop"]["reason_equal"]:
                    notes["native_diagnostic_equal"] = checks.pop("diagnostic")
                    notes["prior_candidate_diagnostic_equal"] = (
                        run.diag.get("diagnostic_message") == prior["stop"]["candidate_diagnostic"].split(": ", 1)[1])
                    notes["scope"] = "Undeclared PM_NUM setup stop. Diagnostic wording tracked separately."
                answers.append(run.compare(key, native, checks, **notes))
            elif cid.startswith("PERSIST"):
                # Transfer only the slot produced by the first process to the reader.
                reader = "native_slot_reader" in prior
                path = ".pyemuera/native-saves/save00.sav"
                files = recipe["files"].copy()
                if reader:
                    check(saved is not None, "Missing writer")
                    files[path] = saved
                run = replay.launch(key, "pair", args=prior["argv"], files=files)
                slot = (run.game / path).read_bytes()
                reference = member(z, spec["native_file"])
                checks = dict(completed=run.code == 0, log=run.log == native,
                              slot=(saved == slot if reader else bool(slot)))
                answers.append(run.compare(key, native, checks, slot_sha256=digest(slot),
                    native_slot_sha256=digest(reference), native_bytes_equal=slot == reference,
                    scope="Two characters across processes. Binary representation recorded separately."))
                if not reader:
                    saved = slot
                else:
                    run = replay.launch(key, "native-reader", args=prior["argv"],
                                        files={**recipe["files"], "save00.sav": reference})
                    answers.append(run.compare(key, native, dict(completed=run.code == 0, log=run.log == native,
                        preserved=(run.game / "save00.sav").read_bytes() == reference), scope="Native save00.sav"))
            elif "native_load_readbacks" in spec:
                run = replay.cli(key)
                slot = (run.game / prior["slot_path"]).read_bytes()
                reference = member(z, spec["native_file"])
                refs = {r["label"]: r for r in spec["native_load_readbacks"]}
                old, original = refs["candidate-written"], refs["native-written"]
                reader = member(z, old["outputlog"])
                check(old["native_sha256"] == original["native_sha256"] == NATIVE_SHA256
                      and reader == member(z, original["outputlog"]) and reference == member(z, original["dat"])
                      and {n: member(z, r) for n, r in old["fixture"].items()} ==
                          {n: member(z, r) for n, r in original["fixture"].items()}, "Wrong DAT reader")
                # No new Native launch. A changed DAT cannot inherit the historical readback.
                same_dat = slot == member(z, old["dat"])
                checks = dict(completed=run.code == 0, ordered_log=run.log == native, wrote_dat=bool(slot))
                answer = run.compare(key, native, checks, dat_sha256=digest(slot), native_bytes_equal=slot == reference,
                    native_dat_sha256=digest(reference), native_readback_sha256=digest(reader),
                    native_readback="inherited_identical_dat" if same_dat else "unobserved_changed_dat")
                if not same_dat and answer["outcome"] == "matched_scoped":
                    answer["outcome"] = "unobserved"
                answers.append(answer)
            else:
                path = prior["slot_path"]
                run = replay.launch(key, "collision", dirs=[path])
                slot = run.game / path
                checks = stop_checks(native, run, reason=False)
                checks.update(directory=slot.is_dir() and not any(slot.iterdir()),
                              save_error="E_SAVE_IO:" in run.err and "既存のフォルダと衝突" in run.err)
                answers.append(run.compare(key, native, checks, scope="Directory collision. Diagnostic wording differs."))
    return answers


def save(replay, item, keys):
    cid = item["id"]
    if cid.startswith(("PERSIST_", "SAVECHARA_")):
        return persist(replay, cid, keys)
    if cid.startswith(("GLOBALSAVE", "SAVEIO")) and cid != "SAVEIO204_delete_readonly":
        return [save_state(replay, k) for k in keys]
    if cid.startswith("LOADCHARA_"):
        return [load_chara(replay, k) for k in keys]
    if cid in ("SAVELOADALLOW01", "LOADREAD01"):
        return [menu(replay, cid, k) for k in keys]
    key, = keys
    if cid == "SAVEWRITE01":
        return [compact_case(replay, cid, key)]
    if cid.startswith("DATA_QUERY_"):
        return [query(replay, cid, key)]
    if cid.startswith("LOADGLOBAL_"):
        return [corrupt_global(replay, cid, key)]
    if cid == "SAVEIO204_delete_readonly":
        return [readonly(replay, key)]
    check(cid.startswith("SAVENOS_"), "Unknown save condition")
    with ZipFile(NATIVE / "savenos-constant-stop.zip") as z:
        spec, = observations(z)["plan"]["cases"]
        check(spec["id"] == key, "Wrong SAVENOS condition")
        native = z.read(key + "/native-outputlog.bin")
    run = replay.cli(key)
    return [run.compare(key, native, stop_checks(native, run), scope="Pre-stop markers and diagnostic only")]
