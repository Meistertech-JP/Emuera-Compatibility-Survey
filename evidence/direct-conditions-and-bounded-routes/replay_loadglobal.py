"""Replay the LOADGLOBAL truncation case on disposable CLI fixtures."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

PREFIX = "evidence/loadglobal-corrupt-20261117/"
FILES = ("ERB/SEARCHBOUND01.ERB", "ERB/GLOBAL205.ERH", "emuera.config")
PINS = ("8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
        "c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff")


def sha(buf):
    return sha256(buf).hexdigest()


def select(buf):
    return [line for line in buf.decode("utf-16").splitlines() if line.startswith("CORRUPT_")]


def main(survey, public, current, output):
    assert tuple(sha(path.read_bytes()) for path in (public, current)) == PINS
    with ZipFile(survey) as z:
        manifest = {r["path"]: r for r in json.loads(z.read("manifests/public-file-set.json"))["files"]}

        def read(rel):
            ref = PREFIX + rel
            buf = z.read(ref)
            assert (len(buf), sha(buf)) == (manifest[ref]["size"], manifest[ref]["sha256"])
            return buf

        native = read("observed/native/emuera.log")
        old = {k: read(f"observed/public/{k}.bin") for k in ("stdout", "stderr")}
        old["history"] = read("observed/public/emuera.log")
        histories = {}
        results = {}
        output.mkdir()
        for role, engine, format_name in (
            ("public_json", public, "json"),
            ("candidate_json", current, "json"),
            ("candidate_native_text", current, "emuera-text"),
        ):
            folder = output / role
            (folder / "CSV").mkdir(parents=True)
            for name in FILES:
                dest = folder / name
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.write_bytes(read("fixture/" + name))
            save_name = "global.sav" if format_name == "emuera-text" else ".pyemuera/saves/global.json"
            save = folder / save_name
            save.parent.mkdir(exist_ok=True, parents=True)
            data = read("fixture/native/global.sav" if format_name == "emuera-text" else "fixture/public/global.json")
            save.write_bytes(data)
            opts = ["--save-format", format_name] if format_name == "emuera-text" else []
            env = {k: v for k, v in os.environ.items()
                   if k not in {"PYTHONHOME", "PYTHONUTF8", "PYTHONPATH", "PYTHONIOENCODING"}}
            cp = subprocess.run([sys.executable, "-I", "-B", str(engine), "--debug", ".", *opts],
                                cwd=folder, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=30, check=False)
            assert cp.returncode == 0
            streams = {"stdout": cp.stdout, "stderr": cp.stderr,
                       "history": (folder / ".pyemuera/logs/emuera.log").read_bytes()}
            assert save.read_bytes() == data
            for k, val in streams.items():
                (folder / (k + ".bin")).write_bytes(val)
            histories[role] = select(streams["history"])
            assert histories[role][-1] == "CORRUPT_LOAD_CONTINUED"
            results[role] = {"exit": cp.returncode, "input_save_sha256": sha(data),
                             "stream_sha256": {k: sha(value) for k, value in streams.items()},
                             "observation": histories[role],
                             "diagnostics": cp.stderr.decode("cp932").splitlines(),
                             "matches_historical_cli_streams": streams == old,
                             "matches_archived_native_values": histories[role] == select(native)}
        assert results["public_json"]["matches_historical_cli_streams"]
    report = {"survey_sha256": sha(survey.read_bytes()), "engine_sha256": PINS,
              "native_expected": select(native), "results": results}
    (output / "replay.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print({role: [row["matches_historical_cli_streams"], row["matches_archived_native_values"]]
           for role, row in results.items()})


if __name__ == "__main__":
    assert __debug__
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
