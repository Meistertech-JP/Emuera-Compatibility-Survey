"""Replay the two normal GETCHARA survey cases using the recorded input bytes."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
from tempfile import TemporaryDirectory

GROUP = Path(__file__).resolve().parent
ROOT = GROUP.parents[1]
REGISTER = "evidence/register-run-input-links-183/index.json"
ENGINE = {"release": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
          "candidate": "806a53a8ef6fccc469e13b481e044e48c2ad1e79a003ced07a7fd42d92aa469b"}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe(path):
    parts = PurePosixPath(path)
    if parts.is_absolute() or ".." in parts.parts or "\\" in path or ":" in path:
        raise ValueError(f"Unsafe relative path: {path}")
    return parts


def checked(root, item):
    rel = safe(item["file"])
    loc = (root / rel).resolve(strict=True)
    data = loc.read_bytes() if loc.is_relative_to(root) else b""
    if not loc.is_relative_to(root) or sha(data) != item["sha256"]:
        raise ValueError(f"Unexpected hash or unsafe resolved path: {rel}")
    return data


def verify(root, engines):
    register = json.loads((root / REGISTER).read_bytes())["cases"]
    group = root / GROUP.relative_to(ROOT)
    indexed = json.loads((group / "index.json").read_bytes())["cases"]
    report = {}
    for cid, meta in indexed.items():
        row = register[cid]
        refs = meta["fixture"]
        inputs = {k: checked(root, ref) for k, ref in refs.items()}
        expected_hashes = {r["relative_name"]: r["sha256"] for r in row["inputs"]}
        if expected_hashes != {k: sha(v) for k, v in inputs.items()}:
            raise ValueError(f"Input register mismatch: {cid}")
        native = checked(root, meta["native_log"])
        public = checked(root, meta["pyemuera_log"])
        runs = {}
        for run in row["runs"]:
            expected_ref = meta["native_log"] if run["engine"] == "Emuera" else meta["pyemuera_log"]
            [output] = run["outputs"]
            if (expected_hashes != {k: t["sha256"] for k, t in run["inputs"].items()}
                    or output["sha256"] != expected_ref["sha256"] or output["public_path"] != expected_ref["file"]):
                raise ValueError(f"Run evidence mismatch: {cid}")
        for role, product in engines.items():
            with TemporaryDirectory(prefix="chara-normal-") as td:
                work = Path(td)
                for k, v in inputs.items():
                    dest = work / safe(k)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(v)
                run = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(product), ".", "--no-wait"],
                                     cwd=work, input=b"", capture_output=True, timeout=30)
                if run.returncode:
                    raise RuntimeError(f"{cid} {role}: process exited {run.returncode}")
                output = (work / ".pyemuera/logs/emuera.log").read_bytes()
                expected = public if role == "release" else native
                if output != expected:
                    raise ValueError(f"{cid} {role}: expected log {sha(expected)}, got {sha(output)}")
                runs[role] = {"exit_code": run.returncode, "history_sha256": sha(output),
                              "native_equal": output == native}
        rows = [s for s in native.decode("utf-16").splitlines() if s.startswith("CL_")]
        if rows[-1:] != ["CL_DONE"]:
            raise ValueError(f"Missing CL_DONE: {cid}")
        report[cid] = {"fixture": expected_hashes, "archived_native": sha(native), "archived_release": sha(public),
                       "historical_verdict": row["historical_verdict"], "native_rows": rows, "replay": runs}
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for role in ENGINE:
        p.add_argument(f"--{role}", type=Path, required=True)
    args = p.parse_args()
    engines = {role: getattr(args, role).resolve() for role in ENGINE}
    for role, path in engines.items():
        if sha(path.read_bytes()) != ENGINE[role]:
            p.error(f"The {role} engine must match the pinned SHA-256 {ENGINE[role]}")
    print(json.dumps(verify(ROOT, engines), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
