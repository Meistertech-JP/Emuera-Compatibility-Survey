"""Re-run a saved CLI comparison from the survey ZIP, without the development tree."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

INDEX = "evidence/shared-cli-current-93/index.json"
RECIPES = "evidence/shared-run-readback-20261127/cli-streams.json"
PUBLIC = "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35"
FINAL = "f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5"
CANDIDATES = {
    "806a53a8ef6fccc469e13b481e044e48c2ad1e79a003ced07a7fd42d92aa469b",
    "4f6dad82316f79f63569fad823b6a615c799374609e1b105cdff8fe05b0e68b5",
    "3db83247711c749795022a324c2d2237a882604450758be67b4cffd7f7c1b10b",
}


def digest(data):
    return sha256(data).hexdigest()


def launch(root, args, stdin, pyz):
    env = {key: val for key, val in os.environ.items()
           if key not in {"PYTHONIOENCODING", "PYTHONUTF8", "PYTHONPATH", "PYTHONHOME"}}
    proc = subprocess.run([sys.executable, "-I", "-B", str(pyz), *args],
                          cwd=root, input=stdin, env=env, timeout=35, capture_output=True)
    return proc.returncode, {"stdout": proc.stdout, "stderr": proc.stderr}


def compare(archive, ids, public, candidate):
    assert digest(public.read_bytes()) == PUBLIC
    pin = digest(candidate.read_bytes())
    assert pin in CANDIDATES or pin == FINAL
    comparisons = {}
    with ZipFile(archive) as z:
        manifest = {row["path"]: (row["size"], row["sha256"]) for row in
                    json.loads(z.read("manifests/public-file-set.json"))["files"]}

        def checked(name, expected=None):
            raw = z.read(name)
            actual = digest(raw)
            assert manifest[name] == (len(raw), actual), name
            assert expected is None or expected == actual, name
            return raw

        cases = json.loads(checked(INDEX))["cases"]
        requested = {cid: cases[cid]["runs"] for cid in (ids or cases)}
        recipes = json.loads(checked(RECIPES))["runs"]
        if pin == FINAL:
            final = json.loads(checked("evidence/chara-array-invocation-161/invocation-readback.json"))
            if set(requested) - set(final["cases"]):
                raise ValueError("The final pyz is recorded only for the four character-array cases")
            run = recipes["CHARARRAYINVOKE/default"]
            saved = final["candidate"]
            assert saved["engine_sha256"] == pin
            assert run["inputs"] == final["inputs"] and run["stdin_hex"] == final["stdin_hex"]
            assert run["arguments"][2:] == saved["args"]
            run["versions"]["candidate"] = {
                "returncode": saved["exit_code"],
                "outputs": {name: saved["streams"][name] for name in ("stdout", "stderr")},
            }
        historical = {row["case_id"]: row["scenario_verdict"] for row in
                      json.loads(checked("results/survey.json"))["main_scenarios"]}
        assert all(historical[cid] == cases[cid]["historical_verdict"] for cid in requested)
        for run_id in sorted({run for ids in requested.values() for run in ids}):
            recipe = recipes[run_id]
            cmd = recipe["arguments"]
            split = cmd.index("<pyz>")
            assert cmd[:split] in (["-I"], ["-B", "-I"])
            assert cmd[split + 1:] in (["."], ["--debug", "."])
            if "stdin_hex" in recipe:
                stdin = bytes.fromhex(recipe["stdin_hex"])
            else:
                assert recipe["stdin"] in ("", "closed")
                stdin = b""
            streams = {}
            for label, side, pyz in (("public", "archived", public), ("candidate", "candidate", candidate)):
                saved = recipe["versions"][side]
                with TemporaryDirectory(prefix="emuera-survey-replay-") as path:
                    root = Path(path)
                    (root / "CSV").mkdir()
                    for name, ref in recipe["inputs"].items():
                        relative = PurePosixPath(name)
                        assert relative.parts and not relative.is_absolute() and ".." not in relative.parts
                        assert ":" not in name and "\\" not in name
                        dst = root / relative
                        dst.parent.mkdir(parents=True, exist_ok=True)
                        dst.write_bytes(checked(ref["path"], ref["sha256"]))
                    code, output = launch(root, cmd[split + 1:], stdin, pyz)
                assert code == saved["returncode"], (run_id, label, code)
                assert output.keys() == saved["outputs"].keys(), (run_id, label)
                for channel, ref in saved["outputs"].items():
                    assert output[channel] == checked(ref["path"], ref["sha256"]), (run_id, label, channel)
                streams[label] = {"engine_sha256": PUBLIC if label == "public" else pin, "exit": code,
                                  **{channel + "_sha256": digest(raw) for channel, raw in output.items()}}
            comparisons[run_id] = streams
    return {"cases": requested, "runs": comparisons,
            "scope": "Replayed CLI streams and exit status on Windows. Native evidence remains archived."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("survey", "public", "candidate"):
        parser.add_argument(name, type=lambda value: Path(value).resolve(strict=True))
    parser.add_argument("--case", action="append", default=[])
    args = parser.parse_args()
    print(json.dumps(compare(args.survey, args.case, args.public, args.candidate), indent=2))


if __name__ == "__main__":
    main()
