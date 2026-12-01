"""Compare the literal four-character INRANGECARRAY bounds in REQ1739/REQ2514."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
SESSION = HERE.parent.parent
ROOT = SESSION.parent.parent
SURVEY = HERE / "Emuera-Compatibility-Survey-revision-flag-excerpts-01.zip"
CONFIG_SHA = "f08f478f133fa2b1b0887d3a48934138860f3b13be623ecbba453ed85e9a11cc"
ENGINES = {
    "native": "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964",
    "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "candidate": "f8fbe290c3f1a4185121e824512849e61f2f64cbeb9cca6750ef5e31d571d99e",
}
BOUNDS = {"empty": (2, 2), "reverse": (3, 1), "negative": (-1, 4), "past-end": (0, 5)}


def digest(raw):
    return sha256(raw).hexdigest()


def fixture(form, start, end):
    args = f"CFLAG:0,1,2,{start},{end}"
    call = "PRINTFORML RETURN={INRANGECARRAY(" + args + ")}" if form == "expression" else "INRANGECARRAY " + args
    lines = ["@SYSTEM_TITLE", *["ADDVOIDCHARA"] * 4,
             *[f"CFLAG:{i}:0={n}" for i, n in enumerate((1, 2, 1, 0))],
             "RESULT=777", "RESULTS = SENTINEL",
             "PRINTFORML BEFORE CHARAS={CHARANUM} DATA={CFLAG:0:0},{CFLAG:1:0},{CFLAG:2:0},{CFLAG:3:0}",
             "OUTPUTLOG", call, "PRINTFORML AFTER R={RESULT} RS=%RESULTS%", "PRINTL DONE", "OUTPUTLOG", "QUIT"]
    return ("\r\n".join(lines) + "\r\n").encode("ascii")


def decode(raw):
    if raw.startswith(b"\xff\xfe"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp932")


def inspect_output(stdout, stderr, form, label, name):
    lines = decode(stdout).splitlines()
    assert "BEFORE CHARAS=4 DATA=1,2,1,0" in lines
    continues = label == "empty" or (label == "reverse" and name != "public")
    assert ("DONE" in lines) == continues
    diagnostic = None
    if continues:
        assert f"AFTER R={777 if form == 'expression' else 0} RS=SENTINEL" in lines
        if form == "expression":
            assert "RETURN=0" in lines
    elif name == "native":
        diagnostics = [line for line in lines if "PROBE.ERBの14行目" in line]
        assert len(diagnostics) == 1, lines[-10:]
        assert any("INRANGECARRAY関数の範囲指定がキャラクタ配列の範囲を超えています" in line
                   for line in lines)
        diagnostic = diagnostics[0]
    else:
        diagnostics = [line for line in decode(stderr).splitlines() if ":14: E_INDEX: INRANGECARRAY" in line]
        assert len(diagnostics) == 1, decode(stderr)
        diagnostic = diagnostics[0]
    return {"continued": continues, "return": 0 if continues else None,
            "stop_line": None if continues else 14, "diagnostic": diagnostic}


def main(out, survey, native_archive, pyz, lock_dir):
    out.mkdir()
    assert digest(survey.read_bytes()) == "1756d70933b730f3958790aa9aa04fd6d570b78cb101e7c9778e9f2221275d49"
    with ZipFile(native_archive) as z:
        [member] = [n for n in z.namelist() if n.endswith("/Emuera1824+v24.exe")]
        executable = z.read(member)
    assert digest(executable) == ENGINES["native"]
    assert all(digest(path.read_bytes()) == ENGINES[name] for name, path in pyz.items())
    with ZipFile(survey) as z, TemporaryDirectory(prefix="inrange-harness-") as scratch:
        manifest = {r["path"]: r["sha256"] for r in json.loads(z.read("manifests/public-file-set.json"))["files"]}

        def checked(member):
            raw = z.read(member)
            assert digest(raw) == manifest[member]
            return raw

        index = json.loads(checked("evidence/inrange-config-original-historical/index.json"))
        ref = index["cases"]["INRANGE_PARENT_20261116_chara-expression-empty_2_2"]["inputs"]["emuera.config"]
        config = checked(ref["path"])
        assert digest(config) == ref["sha256"] == CONFIG_SHA
        for name in ("harness", "native", "validator", "audit", "core"):
            (Path(scratch) / (name + ".py")).write_bytes(checked(f"harness/{name}.py"))
        sys.path.insert(0, scratch)
        from harness import check_lock, shared_lock, wait_for_native_absence
        from native import run
        sys.path.pop(0)
        cases = {}
        (out / "emuera.config").write_bytes(config)
        with shared_lock(lock_dir) as nonce:
            for form in ("expression", "method"):
                for label, (start, end) in BOUNDS.items():
                    case = out / f"{form}-{label}"
                    case.mkdir()
                    data = fixture(form, start, end)
                    (case / "PROBE.ERB").write_bytes(data)
                    result = {"indices": [start, end], "fixture_sha256": digest(data), "runs": {}}
                    for name in ENGINES:
                        with TemporaryDirectory(dir=case, prefix=f"{name}-") as folder:
                            game = Path(folder)
                            (game / "ERB").mkdir()
                            (game / "CSV").mkdir()
                            (game / "ERB/PROBE.ERB").write_bytes(data)
                            (game / "emuera.config").write_bytes(config)
                            if name == "native":
                                check_lock(lock_dir, nonce)
                                assert not wait_for_native_absence()
                                exe = game / "Emuera1824+v24.exe"
                                exe.write_bytes(executable)
                                begun = time.time()
                                receipt = run(exe, game, timeout=4)
                                receipt["started_unix"] = begun
                                assert receipt["desktop_closed"] and not receipt["input_sent"]
                                assert not wait_for_native_absence()
                                stdout, stderr = (game / "emuera.log").read_bytes(), b""
                            else:
                                process = subprocess.run([sys.executable, "-I", "-B", str(pyz[name]), "."],
                                                         cwd=game, input=b"", capture_output=True, timeout=15,
                                                         creationflags=subprocess.CREATE_NO_WINDOW)
                                stdout, stderr = process.stdout, process.stderr
                                receipt = {"outcome": "exited", "exit_code": process.returncode}
                            assert (game / "ERB/PROBE.ERB").read_bytes() == data
                            assert (game / "emuera.config").read_bytes() == config
                            (case / f"{name}.out").write_bytes(stdout)
                            (case / f"{name}.err").write_bytes(stderr)
                            observation = inspect_output(stdout, stderr, form, label, name)
                            if name != "native":
                                assert receipt["exit_code"] == (0 if observation["continued"] else 1)
                            result["runs"][name] = {**receipt, **observation,
                                                    "stdout_sha256": digest(stdout), "stderr_sha256": digest(stderr)}
                    cases[case.name] = result
                    print(case.name, [row["continued"] for row in result["runs"].values()], flush=True)
        report = {"requirements": ["REQ1739", "REQ2514"], "config": ref, "engines": ENGINES,
                  "python": sys.version.split()[0], "cases": cases}
        (out / "readback.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def verify(out):
    report = json.loads((out / "readback.json").read_bytes())
    assert report["requirements"] == ["REQ1739", "REQ2514"] and report["engines"] == ENGINES
    assert digest((out / "emuera.config").read_bytes()) == report["config"]["sha256"] == CONFIG_SHA
    expected = {f"{form}-{label}" for form in ("expression", "method") for label in BOUNDS}
    assert set(report["cases"]) == expected
    checked = 0
    for case, row in report["cases"].items():
        form, label = case.split("-", 1)
        assert tuple(row["indices"]) == BOUNDS[label]
        expected_input = fixture(form, *BOUNDS[label])
        assert (out / case / "PROBE.ERB").read_bytes() == expected_input
        assert digest(expected_input) == row["fixture_sha256"] and set(row["runs"]) == set(ENGINES)
        for name, receipt in row["runs"].items():
            stdout = (out / case / f"{name}.out").read_bytes()
            stderr = (out / case / f"{name}.err").read_bytes()
            assert digest(stdout) == receipt["stdout_sha256"] and digest(stderr) == receipt["stderr_sha256"]
            fields = inspect_output(stdout, stderr, form, label, name)
            assert fields == {field: receipt[field] for field in fields}
            if name == "native":
                assert receipt["desktop_closed"] and not receipt["input_sent"]
            else:
                assert receipt["exit_code"] == (0 if fields["continued"] else 1)
            checked += 1
    print(f"{len(expected)} fixtures and {checked} runs verified")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--verify", action="store_true", help="Recheck saved artifacts offline")
    parser.add_argument("--survey", type=Path, default=SURVEY)
    parser.add_argument("--native-archive", type=Path, default=ROOT / "Emuera1824+v24.zip")
    parser.add_argument("--public", type=Path, default=ROOT / "3.0.0/PyEmuera-3.0.0.pyz")
    parser.add_argument("--candidate", type=Path,
                        default=SESSION / "work/c3-varsize-native-markers-01/dist/PyEmuera-3.1.0.dev1.pyz")
    parser.add_argument("--lock-dir", type=Path, default=ROOT / "3.0.0b4")
    options = parser.parse_args()
    if options.verify:
        verify(options.output.resolve())
    else:
        main(options.output.resolve(), options.survey, options.native_archive,
             {"public": options.public.resolve(), "candidate": options.candidate.resolve()}, options.lock_dir)
