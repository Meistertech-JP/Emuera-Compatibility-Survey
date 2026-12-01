
"""Replay the six original INPUTMOUSEKEY fixtures with redirected Windows I/O."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

REPLAY = "evidence/scoped-cli-current-103/replay.py"
INDEXES = {
    "deadline": "evidence/inputmousekey-timeout-replay/index.json",
    "unbounded": "evidence/input239-current-02/index.json",
    "expression": "evidence/input239-evaluation-error-replay/index.json",
}
ENGINES = {
    "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "development": "1c0c42de6877bc98a4a338b0635a334101068b71354ba1e604ec03af46226819",
}
DEADLINE_ENGINE = "f8fbe290c3f1a4185121e824512849e61f2f64cbeb9cca6750ef5e31d571d99e"


def digest(raw):
    return sha256(raw).hexdigest()


def verify(args):
    if sys.platform != "win32" or not __debug__:
        raise RuntimeError("Use normal Python on Windows for these redirected CLI comparisons.")
    if digest(args.survey.read_bytes()) != args.survey_sha256:
        raise ValueError("Survey ZIP identity differs")
    pins = dict(ENGINES)
    if args.development_deadline:
        pins["development"] = DEADLINE_ENGINE
    engines = {kind: getattr(args, kind).resolve(strict=True) for kind in pins}
    for kind, path in engines.items():
        if digest(path.read_bytes()) != pins[kind]:
            raise ValueError(f"Unexpected {kind} engine")
    if args.lock_dir and (not args.lock_dir.is_dir() or
                          any((args.lock_dir / n).exists() for n in ("MEASURE_LOCK.json", "NATIVE_LOCK.json"))):
        raise RuntimeError("Coordination directory unavailable or in use")
    captures = {}
    report = dict(survey_sha256=args.survey_sha256, engines=pins, python=sys.version, cases={})
    with ZipFile(args.survey) as source, TemporaryDirectory() as tmp:
        manifest = {r["path"]: (r["size"], r["sha256"])
                    for r in json.loads(source.read("manifests/public-file-set.json"))["files"]}

        def read(path, expected=None):
            data = source.read(path)
            pin = digest(data)
            if manifest[path] != (len(data), pin) or expected not in (None, pin):
                raise ValueError(f"Archived identity differs for {path}")
            return data

        def member(ref):
            return read(ref["path"], ref["sha256"])

        def load_helper(path):
            script = Path(tmp) / Path(path).name
            script.write_bytes(read(path))
            return runpy.run_path(str(script), run_name="archive_helper")

        replay = load_helper(REPLAY)["replay"]
        counts = {"deadline": 3, "unbounded": 2, "expression": 1}
        for kind, index in INDEXES.items():
            cases = json.loads(read(index))["cases"]
            if len(cases) != counts[kind]:
                raise ValueError(f"Unexpected case set in {index}")
            for case, row in cases.items():
                inputs = {name: member(ref) for name, ref in row["inputs"].items()}
                args_record = row.get("current", {})
                launch = tuple(args_record.get("arguments", ["."]))
                stdin = bytes.fromhex(args_record.get("stdin_hex", ""))
                native = row["native"] if kind == "unbounded" else row["native_log"]
                if kind == "unbounded":
                    for run in native:
                        for ref in run["files"]:
                            member(ref)
                    public_refs = row["cli"]["public"]["streams"]
                    earlier_refs = row["cli"]["candidate"]["streams"]
                else:
                    native_text = member(native).decode("utf-16")
                    public_refs = row["archived_pyemuera"]
                    earlier_refs = row["current"]["streams"]
                public_expected = {name: member(ref) for name, ref in public_refs.items()}
                earlier = {name: member(ref) for name, ref in earlier_refs.items()}
                observed = {}
                stop_line, = [n for n, line in enumerate(inputs["ERB/SEARCHBOUND01.ERB"].decode("utf-8-sig").splitlines(), 1)
                              if line.startswith("INPUTMOUSEKEY ")]
                for side, pyz in engines.items():
                    status, streams, _, started, finished = replay(case, inputs, launch, stdin, pyz, False, tmp, True)
                    output = streams["stdout"].decode("cp932").splitlines()
                    diagnostic = streams["stderr"].decode("cp932").splitlines()
                    native_continuation_equal = None
                    if side == "public":
                        checks = {n: streams[n] == expected for n, expected in public_expected.items()}
                        checks["load_failure"] = status == 1 and any(": E_LOAD:" in s for s in diagnostic)
                    elif kind == "deadline":
                        markers = ("BEGIN239", "OBS239", "A=", "R0=", "R1=", "R2=", "R3=", "R4=", "R5=",
                                   "RS=", "BEFORE_SKIP_R0=", "ENDOBS239", "DONE239")
                        selected = [line for line in native_text.splitlines() if line.startswith(markers)]
                        native_continuation_equal = (status == 0 and
                                                     [line for line in output if line.startswith(markers)] == selected)
                        if args.development_deadline:
                            checks = {"native_deadline_continuation": native_continuation_equal}
                        else:
                            checks = {"redirected_cli_host_boundary": status == 1 and
                                      any(s.startswith(f"ERB/SEARCHBOUND01.ERB:{stop_line}: E_UNSUPPORTED:") for s in diagnostic),
                                      "starts_without_continuing": selected[0] in output and
                                      "OBS239" not in output and "DONE239" not in output}
                    elif kind == "expression":
                        line = re.search(r"SEARCHBOUND01[.]ERBの(\d+)行目", native_text)[1]
                        message = next(s.partition("：")[2] for s in native_text.splitlines() if s.startswith("エラー内容："))
                        checks = {"native_expression_error": status == 1 and
                                  any(s.startswith(f"ERB/SEARCHBOUND01.ERB:{line}: ") and s.endswith(message)
                                      for s in diagnostic),
                                  "starts_without_continuing": "BEGIN239 evaluation-error" in output and
                                  "OBS239" not in output and "DONE239" not in output}
                    else:
                        checks = {"redirected_cli_host_boundary": status == 1 and
                                  any(s.startswith("ERB/SEARCHBOUND01.ERB:12: E_UNSUPPORTED:") for s in diagnostic),
                                  "no_wait_completion": "OBS239" not in output and "DONE239" not in output}
                    observed[side] = dict(exit=status, checks=checks, native_continuation_equal=native_continuation_equal,
                                          original_candidate_streams_equal={
                        n: streams[n] == raw for n, raw in earlier.items()} if side == "development" else {},
                        outputs={n: digest(raw) for n, raw in streams.items()}, started_utc=started, finished_utc=finished)
                    captures.update({f"{case}/{side}/{n}.bin": raw for n, raw in streams.items()})
                report["cases"][case] = dict(kind=kind, historical_verdict=row["historical_verdict"], native=native,
                                             input_sha256={n: digest(raw) for n, raw in inputs.items()}, runs=observed)
    return report, captures


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("survey", "public", "development", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--survey-sha256", required=True)
    parser.add_argument("--lock-dir", type=Path)
    parser.add_argument("--development-deadline", action="store_true",
                        help="Compare the deadline-capable f8fb candidate against Native continuation")
    args = parser.parse_args()
    report, captures = verify(args)
    with ZipFile(args.output, "x", ZIP_DEFLATED) as output:
        output.writestr("result.json", json.dumps(report, indent=2, ensure_ascii=False) + "\n")
        for name, raw in captures.items():
            output.writestr(name, raw)
    failed = {cid: [side for side, row in case["runs"].items() if not all(row["checks"].values())]
              for cid, case in report["cases"].items()}
    failures = {case: sides for case, sides in failed.items() if sides}
    print(json.dumps({"cases": len(failed), "failures": failures}))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())

