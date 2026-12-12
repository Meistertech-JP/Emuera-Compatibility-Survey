"""Bind the two P6 input routes to Survey 1.2.0's recorded conditions and Native logs."""
from dataclasses import dataclass
import io
import json
from pathlib import Path
from zipfile import ZipFile

from replay_350_evidence import (NATIVE, NATIVE_SHA256, ROOT, check, identity, plan, read,
                                 read_rows, repository_file)
from replay_350_routes import digest, verified

# Only the selected rows of the approved plan, including the archived input hashes.
ROUTES = {"diagnostic_or_input", "wait_history_timing"}
SCOPE = "79a6d66b66561c29272cc3ebde5d3884cdcf5918a77f38ddc4794db27bc1b3dd"
FLOW = ROOT / "evidence/review05-flow-input-boundaries"
SELECT = ROOT / "evidence/review05-archived-boundaries"
P35 = "P35_VALID_ISOLATED_20261112"
NESTED = "SELECTROLE284_CURRENT_PUBLIC"


@dataclass
class Probe:
    key: str
    recipe: dict
    source: str
    native: bytes
    mode: str
    target: int = 0
    duration: int | None = None


def hashes(files):
    return {n: digest(b) for n, b in files.items()}


def fixture(files, args, stdin="", tape=None):
    if tape is not None:
        files = {**files, "candidate-tape.txt": tape}
        args = [*args, "--wait", "--inputs", "candidate-tape.txt"]
    return dict(main_fixture=True, files=files, arguments=args, stdin_hex=stdin, empty_dirs=[])


def source_bytes(ref):
    return verified(repository_file(ROOT, ref["path"]).read_bytes(), ref["sha256"])


def pins(files):
    return {n: v if isinstance(v, str) else v["sha256"] for n, v in files.items()}


def members(z, folder, files):
    return {n: verified(z.read(f"{folder}/{n}"), h) for n, h in pins(files).items()}


def archived(z, doc, cid, key, recipe):
    """Use the archived CLI conditions. Never run the unrelated GUI/save lanes."""
    row, = [t for t in doc["plan"]["cases"] if t["id"] == key]
    member = key + "/native-outputlog.bin"
    raw = z.read(member)
    src = Path(z.filename).name + "#" + member
    if key in doc.get("conditions", {}):
        row = doc["conditions"][key]
        check(pins(row["fixture"]) == hashes(recipe["files"]) and
              row["platforms"]["windows"]["argv"] == recipe["arguments"], "Analysis fixture changed")
        return Probe(key, recipe, src, raw, "check" if "--check" in recipe["arguments"] else "declaration")
    if "derived" in row:  # observe_await_duration.py
        check(pins(row["original"]) == hashes(recipe["files"]), "AWAIT source changed")
        files = members(z, key + "/fixture", row["derived"])
        return Probe(key, fixture(files, row["arguments"]), src, verified(raw, row["log"]["sha256"]),
                     "await", duration=row["duration_arg"])
    if "candidate_tape_source" in row or "candidate_tape" in row:
        files = members(z, key + "/fixture", row.get("fixture", row.get("files")))
        tape = z.read(key + "/candidate-tape.txt")
        if "input_values" in row:
            check(tape == ("\n".join(row["input_values"]) + "\n").encode(), "Changed input delivery")
        if "candidate_tape" in row:
            verified(tape, row["candidate_tape"]["sha256"])
        game = fixture(files, [".", *row.get("candidate_flags", [])], tape=tape)
        n = row.get("target_line", 0)
        if n:
            check(raw.decode("utf-16").splitlines()[n-1] == row["last_observed_target"], "Bad marker")
        return Probe(key, game, src, raw, "history", n)
    if "fixtures.zip" in z.namelist():  # compact observe.py and key-and-timed-wait replay.py
        with ZipFile(io.BytesIO(z.read("fixtures.zip"))) as bundle:
            entry = json.loads(bundle.read("manifest.json"))[cid]
            check(entry.get("key", entry.get("condition_key")) == key, "Fixture key changed")
            files = members(bundle, cid, entry["files"])
        if entry.get("kind") == "print":
            inputs = entry["input_values"]
            tape = ("\n".join(inputs) + "\n").encode() if inputs else None
            game = fixture(files, entry["argv"], entry["stdin_hex"], tape)
            return Probe(key, game, src, raw, "history")
        check(cid in {"WAITCASE01", "TWAITCASE01"} and
              entry["original_files"] == hashes(recipe["files"]), "Unknown wait condition")
        game = fixture(files, entry["argument"], entry["stdin_hex"])
        if cid == "TWAITCASE01":
            return Probe(key, game, src, raw, "twait", duration=500)
        return Probe(key, game, src, raw, "history")
    if "args" in row:  # corrected commands, including restored ZZ269.ERH
        if recipe is None:
            recipe = fixture(members(z, key + "/files", row["files"]), row["args"])
        check(row["files"] == hashes(recipe["files"]) and row["args"] == recipe["arguments"],
              "Corrected command condition changed")
        return Probe(key, recipe, src, raw, "history" if not row.get("stop") else "stdout")
    saved = row.get("native", row.get("receipt"))
    original = saved.get("original_files", saved.get("recipe_files"))
    check(pins(original) == hashes(recipe["files"]) and
          saved.get("candidate_args", recipe["arguments"]) == recipe["arguments"], "Input mismatch")
    mode = "stdout"
    if ("outputlog" in saved.get("evaluation", {}).get("matches", {}) or "origin" in saved
            or cid in {"PRINTCASE01", "LOOPCOND02", "LOOPCOND03"}):
        mode = "history"
    if cid in {"NOSKIPU01", "RENAMEEDGE01"}:
        mode = "before_input"
    if cid == "DATALIST01":
        return Probe(key, recipe, src, raw, "before_input", len(raw.decode("utf-16").splitlines()) - 1)
    return Probe(key, recipe, src, raw, mode)


def boundary(cid, key, original):
    files = original["files"]
    if cid == "WAITTWAITSKIP01":
        index = ROOT / "evidence/wait-sequences-session-readback/index.json"
        assets = read(index)["cases"][cid]["assets"]
        check(sorted(hashes(files).values()) == sorted(assets[k]["sha256"] for k in ("config", "fixture", "tape")),
              "SKIP input changed")
        ref = assets["native"]
        yield Probe(key, original, ref["file"], verified((ROOT / ref["file"]).read_bytes(), ref["sha256"]), "history")
        return
    if cid == "TWAITARGORDER01":
        index = ROOT / "evidence/wait-and-blank-input-originals/index.json"
        inputs = read(index)["cases"][cid]["inputs"]
        check(sorted(hashes(files).values()) == sorted(r["sha256"] for r in inputs), "TWAIT input changed")
        # Marker transcription of the two pinned crops. No claim about echo or key timing.
        markers = b"Now Loading...\nBEFORE_TWAIT\nTIME_ARG_EVALUATED\nFLAG_ARG_EVALUATED\nAFTER_TWAIT\n"
        yield Probe(key, original, "TWAITARGORDER01/native-{before,after}-input-crop.png", markers, "crops")
        return
    root = SELECT if cid == NESTED else FLOW
    conditions = read(root / "conditions.json")
    native = read(root / cid / "native.json")
    check(conditions["native_sha256"] == NATIVE_SHA256 and
          conditions["cases"][cid]["values"] == native["values"], "Boundary reference changed")
    ref = native["sources"][0]
    raw = source_bytes(ref)
    if cid == NESTED:
        for name, v in files.items():
            if name != "ERB/PILOTSELECT15.ERB":
                check(v == (ROOT / ref["path"]).parent.joinpath(name).read_bytes(), "Nested fixture mismatch")
        nested = {n: v for n, v in files.items() if n != "ERB/PILOTSELECT15.ERB"}
        yield Probe(key, fixture(nested, [".", "--debug"]), ref["path"], raw, "debug")
        other = read(ROOT / "evidence/review05-debug-level-select/PILOTSELECT15/native.json")["source"]
        fallback = {n: verified(files[n], h) for n, h in pins(other["fixture"]).items()}
        ref = other["oracle"]
        yield Probe(other["key"], fixture(fallback, ["."]), ref["path"], source_bytes(ref), "history")
        return
    with ZipFile(FLOW / "fixture.zip") as z:
        sub = "parcov-release-02" if cid == "PARCOV01" else cid
        game = {n: z.read(sub + "/" + n) for n in files}
    if cid == "PARCOV01":
        erb = "ERB/PARCOV01.ERB"
        check({**game, erb: game[erb].replace(b"OUTPUTLOG\n", b"", 1)} == files, "PRINTVW fixture mismatch")
        yield Probe(key, fixture(game, ["."], tape=b"\n"), ref["path"], raw, "history")
    elif cid == P35:
        check(files == game and native["values"] == {"input": "42", "printed_result": "42"}, "P35 mismatch")
        yield Probe(key, fixture(game, [".", "--jsonl-api", "--jsonl-version", "1"]), ref["path"], raw, "integer")
    else:
        check(files == game and native["debug"], "Debug source mismatch")
        yield Probe(key, fixture(game, [".", "--debug"]), ref["path"], raw, "debug")


def prepare(path):
    selected = [v for v in read_rows(path, "id").values() if v["route"] in ROUTES]
    check(identity(selected) == SCOPE, "Expected the 48 diagnostic and 32 wait rows from plan02")
    cases, recipes = plan("main")
    checked = set()
    result = {}
    for item in selected:
        cid = item["id"]
        detail = item["review_684"]
        check(list(cases[cid]) == item["terminal_keys"], f"Main conditions changed for {cid}")
        for ref in detail["evidence"]:
            # Parent handles the ordinary terminal comparison. We never read that candidate archive.
            if ref["path"] not in checked and not ref["path"].endswith("/main-replays-f742fd56.zip"):
                source_bytes(ref)
                checked.add(ref["path"])
        probes = []
        if "supplemental_execution" in detail:
            extra = detail["supplemental_execution"]
            ref = extra["archive"]
            check(any((r["path"], r["sha256"]) == (ref["path"], ref["sha256"]) for r in detail["evidence"]),
                  f"No bound archive for {cid}")
            with ZipFile(ROOT / ref["path"]) as z:
                doc = json.loads(z.read("observations.json"))
                check(doc["native_sha256"] == NATIVE_SHA256 and doc["pyz_sha256"] == extra["engine_sha256"],
                      "Wrong historical reference")
                for key in extra["conditions"]:
                    probes.append(archived(z, doc, cid, key, recipes.get(key)))
        elif "conditions" in detail:
            archive, = [r for r in detail["evidence"] if r["path"].startswith(NATIVE.relative_to(ROOT).as_posix() + "/")]
            with ZipFile(ROOT / archive["path"]) as z:
                for ref in detail["conditions"]:
                    key, name = ref["condition_key"], ref["member"]
                    rec = json.loads(z.read(key + ".json"))
                    recipe = recipes[key]
                    check(key in cases[cid] and cid in rec["ids"] and rec["native_sha256"] == NATIVE_SHA256
                          and pins(rec["original_files"]) == hashes(recipe["files"]), "Wrong Native binding")
                    raw = verified(z.read(name), rec["log"]["sha256"])
                    channel = "history" if "outputlog" in rec.get("evaluation", {}).get("matches", {}) else "stdout"
                    if "compared_lines" in rec:
                        channel = "before_input"
                    probes.append(Probe(key, recipe, Path(z.filename).name + "#" + name, raw, channel,
                                        rec.get("compared_lines", 0)))
        if not probes or cid in {"ASSERT01", "DEBUGPRINT01"}:
            key, = cases[cid]
            probes.extend(boundary(cid, key, recipes[key]))
        check(probes, f"Empty observation for {cid}")
        result[cid] = item, probes
    return result
