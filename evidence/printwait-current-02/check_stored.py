"""Check archived wait checkpoints and optionally repeat the Windows CLI runs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

GROUP = "evidence/printwait-current-02"
INDEX = GROUP + "/index.json"


def digest(raw):
    return sha256(raw).hexdigest()


def markers(text, cli=False):
    lines = text.splitlines()
    if cli:
        lines = [line.removeprefix("> ") for line in lines]
    return [line for line in lines if re.match(r"^(?:BEFORE_|AFTER_|FIRST_TERM_)", line)]


def verify(archive, engines=None):
    doc = json.loads(archive.read(INDEX))
    prior = json.loads(archive.read("evidence/printwait-resumption-followup/index.json"))["cases"]
    assert set(doc["cases"]) == {"PRINTVKWC15", "PRINTVDWC15"}
    replays = 0
    for case, row in doc["cases"].items():
        roles = {}
        for ref in row["files"]:
            raw = archive.read(ref["path"])
            assert digest(raw) == ref["sha256"] and len(raw) == ref["bytes"], ref["path"]
            assert ref["label"] not in roles
            roles[ref["label"]] = raw
        prefix = "evidence/printwait-resumption-followup/"
        native = {"before": [], "after": []}
        for ref in prior[case]["followup_outputs"]["Emuera"]:
            raw = archive.read(prefix + ref["file"])
            assert digest(raw) == ref["sha256"]
            phase = Path(ref["file"]).stem.rsplit("-", 1)[-1]
            assert raw == roles[ref["file"]]
            native[phase].append(raw.decode("utf-16"))
        assert all(len(runs) == 2 and runs[0] == runs[1] for runs in native.values())
        before, after = (markers(native[phase][0]) for phase in ("before", "after"))
        assert len(before) == 1 and len(after) == 4 and after[:1] == before
        assert after[-1] == "FIRST_TERM_SIDE_EFFECT"
        assert f"{case}.ERBの9行目でエラーが発生しました" in native["after"][0]
        for label, run in row["runs"].items():
            engine, mode = label.split("-")
            assert mode in {"eof", "enter"}
            stdin = bytes.fromhex(run["stdin_hex"])
            assert stdin == (b"\n" if mode == "enter" else b"")
            streams = {channel: roles[label + " " + channel] for channel in ("stdout", "stderr", "history")}
            assert {k: digest(v) for k, v in streams.items()} == run["stream_sha256"]
            found = markers(streams["stdout"].decode("cp932"), cli=True)
            assert found == run["stdout_markers"] == (after if mode == "enter" else before)
            stop = "9: E_ARITH" if mode == "enter" else "5: E_INPUT_EOF"
            assert run["exit"] == 1 and f"{case}.ERB:{stop}" in streams["stderr"].decode("cp932")
            if engine == "public":
                saved = prior[case]["followup"]["pyemuera_3_0"][label]
                assert run["exit"] == saved["returncode"]
                assert run["stream_sha256"] == {
                    "stdout": saved["stdout_sha256"], "stderr": saved["stderr_sha256"],
                    "history": saved["saved_log_sha256"]}
            if engines and engine in engines:
                pyz = engines[engine]
                assert digest(pyz.read_bytes()) == doc["engine_sha256"][engine]
                with TemporaryDirectory(prefix="emuera-wait-") as temp:
                    root = Path(temp)
                    (root / "CSV").mkdir()
                    (root / "ERB").mkdir()
                    (root / "ERB" / (case + ".ERB")).write_bytes(roles["Instrumented ERB"])
                    (root / "emuera.config").write_bytes(roles["Settings"])
                    result = subprocess.run([sys.executable, "-I", "-B", str(pyz), "--debug", "."],
                                            cwd=root, input=stdin, capture_output=True, timeout=35)
                    assert (result.returncode, result.stdout, result.stderr) == (
                        run["exit"], streams["stdout"], streams["stderr"])
                    assert (root / ".pyemuera/logs/emuera.log").read_bytes() == streams["history"]
                replays += 1
        assert set(row["runs"]) == {"public-eof", "public-enter", "candidate-eof", "candidate-enter"}
    return {"cases": len(doc["cases"]), "stored_cli_runs": 8, "replayed_cli_runs": replays}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    for side in ("public", "candidate"):
        parser.add_argument("--" + side, type=lambda value: Path(value).resolve(strict=True))
    args = parser.parse_args()
    engines = {side: getattr(args, side) for side in ("public", "candidate") if getattr(args, side)}
    if engines and sys.platform != "win32":
        parser.error("Exact CLI replay uses Windows CP932 output")
    with ZipFile(args.archive) as archive:
        print(json.dumps(verify(archive, engines)))

