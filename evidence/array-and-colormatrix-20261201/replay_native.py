"""Run the audit fixtures against the preserved v24 executable on Windows."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parents[1]
sys.path.insert(0, str(SURVEY / "harness"))
import harness
import native


def digest(content):
    return sha256(content).hexdigest()


def verify_case(case, raw):
    lines = raw.decode("utf-16").splitlines()
    expected = case["native_expected"]
    if "error" in expected:
        match = next((i for i, line in enumerate(lines)
                      if re.match(r"^PROBE\.ERBの\d+行目でエラー", line)), None)
        if match is None:
            raise ValueError(f"{case['id']}: missing diagnostic location")
        number = int(re.search(r"の(\d+)行目", lines[match])[1])
        original = (HERE / "fixtures" / case["id"] / "ERB/PROBE.ERB").read_text(encoding="utf-8-sig").splitlines()
        diagnostic = expected["error"]
        if case["id"] == "matrix_2d_window_out_of_bounds":
            diagnostic = "GDRAWG関数:ColorMatrixの指定された要素(6, 6)が不適切であるか5x5に足りていません"
        if (lines[match + 1:match + 3] != [original[number - 1], "エラー内容：" + diagnostic]
                or "PROBE_COMPLETED" in lines or any(line.startswith("OBSERVED,") for line in lines)):
            raise ValueError(f"{case['id']}: diagnostic or continuation differs")
    else:
        fields = [expected["scalar"]] if "scalar" in expected else [expected["return"], expected["argb"]]
        observed = [line for line in lines if line.startswith("OBSERVED,") or line == "PROBE_COMPLETED"]
        if observed != ["OBSERVED," + ",".join(map(str, fields)), "PROBE_COMPLETED"]:
            raise ValueError(f"{case['id']}: values or completion marker differ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lock_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("cases", nargs="*")
    args = parser.parse_args()
    ledger = json.loads((HERE / "observations.json").read_bytes())
    cases = {case["id"]: case for case in ledger["cases"]}
    selected = args.cases or list(cases)
    if set(selected) - cases.keys() or len(set(selected)) != len(selected):
        parser.error("Unknown or repeated case")
    with ZipFile(SURVEY / "vendor/emuera/Emuera1824-v24-with-notices.zip") as outer:
        with ZipFile(BytesIO(outer.read("Emuera1824+v24.zip"))) as inner:
            exe = inner.read("Emuera1824+v24/Emuera1824+v24.exe")
    assert digest(exe) == ledger["native_exe_sha256"] == harness.NATIVE_SHA
    out = args.output.resolve()
    out.mkdir(exist_ok=False)
    wrapper = b"\xef\xbb\xbf@SYSTEM_TITLE\r\nCALL MATRIX_AUDIT\r\nQUIT\r\n"
    summary = {"engine_sha256": digest(exe), "wrapper_sha256": digest(wrapper), "cases": {}}
    lock_dir = args.lock_dir.resolve(strict=True)
    with harness.shared_lock(lock_dir) as token:
        if harness.wait_for_native_absence():
            raise RuntimeError("Another Native instance is active")
        for key in selected:
            row = cases[key]
            with TemporaryDirectory(dir=out, ignore_cleanup_errors=True) as tmp:
                game = Path(tmp)
                staged = {}
                for rel, expected in row["fixture"].items():
                    data = (HERE / "fixtures" / key / rel).read_bytes()
                    assert digest(data) == expected
                    if rel == "ERB/PROBE.ERB":
                        assert len(re.findall(rb"(?m)^QUIT\r?$", data)) == 1
                        data = re.sub(rb"(?m)^QUIT(\r?)$", rb"OUTPUTLOG\1\nQUIT\1", data)
                    dest = game / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                    staged[rel] = digest(data)
                (game / "ERB/START.ERB").write_bytes(wrapper)
                engine = game / "Emuera1824+v24.exe"
                engine.write_bytes(exe)
                harness.check_lock(lock_dir, token)
                started = datetime.now(timezone.utc).isoformat()
                receipt = native.run(engine, game, timeout=4)
                harness.check_lock(lock_dir, token)
                receipt.pop("pid", None)
                path = game / "emuera.log"
                raw = path.read_bytes() if path.exists() else b""
                lines = raw.decode("utf-16").splitlines() if raw else []
                values = [line.strip() for line in lines if line.strip().startswith("OBSERVED,")]
                completed = any(line.strip() == "PROBE_COMPLETED" for line in lines)
                log = key + ".log" if raw else None
                if raw:
                    (out / log).write_bytes(raw)
                summary["cases"][key] = dict(started_utc=started, staged=staged, receipt=receipt,
                                            log=log, log_sha256=digest(raw) if raw else None,
                                            values=values, completed=completed)
                print(key, values, lines[-5:], flush=True)
                (out / "readback.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                if harness.wait_for_native_absence():
                    raise RuntimeError("Native instance still active after case")
                verify_case(row, raw)
        if harness.wait_for_native_absence():
            raise RuntimeError("A Native instance is still active")


if __name__ == "__main__":
    main()
