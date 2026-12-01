"""Replay the ten LOADCHARA input layouts using only the survey ZIP and the pinned pyz."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZipFile

COLLECTION = "evidence/loadchara-original-results/index.json"
INPUT_ROOT = "evidence/priority-multi-condition-inputs-176"
RUN_ENV_EXCLUSIONS = {"PYTHONHOME", "PYTHONPATH", "PYTHONIOENCODING", "PYTHONUTF8"}


def digest(contents):
    return sha256(contents).hexdigest()


def safe_rel(name):
    path = PurePosixPath(name)
    if not path.parts or path.is_absolute() or ".." in path.parts or ":" in name or "\\" in name:
        raise ValueError(f"Unsafe archive-relative path: {name}")
    return path


def replay(archive, engine, destination):
    manifest = {row["path"]: row for row in json.loads(archive.read("manifests/public-file-set.json"))["files"]}
    def checked(name, pin=None):
        raw = archive.read(name)
        item = manifest[name]
        if digest(raw) != item["sha256"] or len(raw) != item["size"] or (pin is not None and pin != item["sha256"]):
            raise ValueError(f"Evidence hash/size mismatch: {name}")
        return raw

    index = json.loads(checked(COLLECTION))
    if digest(engine.read_bytes()) != index["candidate_pyz_sha256"]:
        raise ValueError("Candidate pyz does not have the archived SHA-256")
    environment = {k: v for k, v in os.environ.items() if k not in RUN_ENV_EXCLUSIONS}
    destination.mkdir()
    receipt = {}
    for case_id, record in index["cases"].items():
        for condition, row in record["conditions"].items():
            for layout, expected in row["candidate_layouts"].items():
                prefix = f"{INPUT_ROOT}/{case_id}/{condition}/{layout}/"
                refs = [ref for ref in record["files"] if ref["path"].startswith(prefix)
                        and ref["label"].startswith(f"{condition}__{layout}: ")]
                if not refs:
                    raise ValueError(f"No original input binding for {condition}/{layout}")
                run_id = f"{condition}__{layout}"
                run = destination / safe_rel(run_id)
                variant = run / "variant"
                variant.mkdir(parents=True)
                input_hashes = {}
                for ref in refs:
                    member = ref["path"]
                    game_path = ref["label"].split(": ",1)[1]
                    if prefix + game_path != member:
                        raise ValueError(f"Contradictory input identity: {member}")
                    raw = checked(member,ref["sha256"])
                    file = variant / safe_rel(game_path)
                    file.parent.mkdir(parents=True,exist_ok=True)
                    file.write_bytes(raw)
                    input_hashes[file] = ref["sha256"]
                result = subprocess.run([sys.executable,"-I","-X","utf8","-B",str(engine),".","--no-wait"],
                                        cwd=variant,env=environment,input=b"",capture_output=True,timeout=45,check=False)
                streams = {"stdout":result.stdout,"stderr":result.stderr}
                logs = list(variant.rglob("emuera.log"))
                if len(logs) > 1:
                    raise ValueError(f"Multiple emitted logs: {run_id}")
                if logs:
                    streams["internal_log"] = logs[0].read_bytes()
                for channel, data in streams.items():
                    (run / (channel + ".bin")).write_bytes(data)
                comparisons = {channel: data==checked(expected["streams"][channel]) for channel,data in streams.items()
                               if channel in expected["streams"]}
                receipt[run_id] = {"returncode":result.returncode, "streams":comparisons,
                                   "same_stream_set":streams.keys()==expected["streams"].keys(),
                                   "exit_matches":result.returncode==expected["returncode"],
                                   "inputs_unchanged":all(digest(p.read_bytes())==pin for p,pin in input_hashes.items())}
    passed = len(receipt)==index["candidate_processes"] and all(
        all(r["streams"].values()) and r["same_stream_set"] and r["exit_matches"] and r["inputs_unchanged"]
        for r in receipt.values())
    return {"candidate_pyz_sha256":index["candidate_pyz_sha256"],"runs":receipt,"pass":passed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey",type=Path)
    parser.add_argument("candidate",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("The recorded comparison uses Windows stdout and stderr bytes.")
    with ZipFile(args.survey) as archive:
        receipt = replay(archive,args.candidate.resolve(strict=True),args.output.resolve())
    (args.output/"readback.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    print(json.dumps({"runs":len(receipt["runs"]),"pass":receipt["pass"]}))
    return 0 if receipt["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
