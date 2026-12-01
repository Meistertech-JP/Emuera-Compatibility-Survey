"""Compare saved CSV-string runtime observations from the survey package."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

NATIVE_STOP = re.compile(r"^SEARCHBOUND01\.ERBの(\d+)行目でエラーが発生しました:Emuera1824\+v24$", re.MULTILINE)
PY_STOP = re.compile(r"^ERB/SEARCHBOUND01\.ERB:(\d+): (E_[A-Z_]+):", re.MULTILINE)
NATIVE_DIAGNOSTIC = {
    "E_ARITH": "0による除算",
    "E_ARGUMENT": "SPキャラ関係の機能は標準では使用できません",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_asset(folder, reference):
    path = (folder / reference["file"]).resolve()
    require(path.is_relative_to(folder.resolve()), "Asset path escapes its collection")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == reference["sha256"], f"SHA mismatch for {reference['file']}")
    return raw


def markers(text):
    return [line for line in text.splitlines() if line.startswith("CS_")]


def verify_case(case_id, current, original, folder, original_folder):
    require(current["historical_verdict"] == original["historical_verdict"] == "matched_scoped",
            "Historical verdict mismatch")
    require(current["original_case_index"] == {
        "path": "evidence/csv-string-historical/index.json", "pointer": f"/cases/{case_id}",
    }, "Case index binding mismatch")
    require(not original["missing_inputs"], "Case inputs are incomplete")
    inputs = []
    for ref in original["inputs"]:
        raw = read_asset(original_folder, ref)
        require(len(raw) == ref["bytes"], "Input length differs")
        inputs.append(ref["sha256"])
    (projection,) = original["comparison"]["projected_records"]
    runs = {r["mode"]: r for r in projection["runs"]}
    metadata = projection["metadata"]
    stop = metadata.get("fault_line") or metadata.get("target_line")
    diagnostic = None
    if stop is not None:
        diagnostic = "E_ARITH" if "fault_line" in metadata else "E_ARGUMENT"

    references = current["outputs"]["PyEmuera"]
    streams = {Path(ref["file"]).name: read_asset(folder, ref).decode("cp932")
               for ref in references}
    require(len(references) == 2 and set(streams) == {"stdout.bin", "stderr.bin"},
            "Expected both process streams")
    public_run = runs["public-01"]
    stdout_ref = next(ref for ref in references if Path(ref["file"]).name == "stdout.bin")
    require(stdout_ref["sha256"] == public_run["marker_stream_sha256"],
            "stdout does not match the original comparison")
    trace = markers(streams["stdout.bin"])
    require(trace == public_run["markers"], "PyEmuera marker trace differs")
    require(PY_STOP.findall(streams["stderr.bin"]) == ([(str(stop), diagnostic)] if stop else []),
            "PyEmuera stop differs")
    require(("CS_DONE" in trace) == (stop is None), "Unexpected completion marker")

    native_hashes = []
    native = original["outputs"]["Emuera"]
    require(len(native) == 2, "Expected two Native runs")
    for mode, ref in zip(("native-01", "native-02"), native, strict=True):
        run = runs[mode]
        require(ref["sha256"] == run["raw_log_sha256"] == run["marker_stream_sha256"],
                "Native log does not match the original comparison")
        log = read_asset(original_folder, ref).decode("utf-16").replace("\r\n", "\n")
        require(markers(log) == run["markers"] == trace, "Native marker trace differs")
        require(NATIVE_STOP.findall(log) == ([str(stop)] if stop else []), "Native stop differs")
        if diagnostic:
            require(NATIVE_DIAGNOSTIC[diagnostic] in log, "Native stop reason differs")
        native_hashes.append(ref["sha256"])
    require(current["readback"] == {"input_hashes": inputs, "native_logs": native_hashes,
                                    "markers": trace, "stop_line": stop,
                                    "py_diagnostic_code": diagnostic}, "Readback differs")
    return diagnostic or "completed_markers"


def verify(folder):
    original_folder = folder.parent / "csv-string-historical"
    source = (original_folder / "index.json").read_bytes()
    document = json.loads((folder / "index.json").read_bytes())
    require(document["source_index_sha256"] == sha256(source).hexdigest(), "Source index SHA mismatch")
    original = json.loads(source)["cases"]
    cases = document["cases"]
    require(len(cases) == 26 and cases.keys() == original.keys(), "Case set differs")
    outcomes = {}
    for case_id, case in cases.items():
        try:
            outcomes[case_id] = verify_case(case_id, case, original[case_id], folder, original_folder)
        except (ValueError, KeyError, OSError) as error:
            raise ValueError(f"{case_id}: {error}") from error
    counts = Counter(outcomes.values())
    require(counts == {"E_ARITH": 16, "E_ARGUMENT": 8, "completed_markers": 2}, "Outcome totals differ")
    return {"cases": len(outcomes), "outcomes": counts}


if __name__ == "__main__":
    print(json.dumps(verify(Path(__file__).resolve().parent)))
