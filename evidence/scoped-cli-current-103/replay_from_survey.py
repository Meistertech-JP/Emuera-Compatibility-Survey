"""Reproduce the 103 scoped CLI comparisons from the currently distributed ZIP."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import gettempdir
from zipfile import ZipFile

LEGACY_RUNNER = Path(__file__).with_name("replay.py")

RECORD = "evidence/scoped-cli-current-103/index.json"
PAIR_SHA256 = "77ab8197fd2386dba58a02a795bc8f6b9402742a2630b4be6e57d8ac5d953272"
ENGINES = {
    "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
    "candidate": "3db83247711c749795022a324c2d2237a882604450758be67b4cffd7f7c1b10b",
}


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, identity):
    if not condition:
        raise ValueError(identity)


def compare(archive, pin, engines, case_ids, scratch):
    source = runpy.run_path(str(LEGACY_RUNNER))
    replay = source["replay"]
    require(digest(archive.read_bytes()) == pin.lower(), "Survey archive SHA-256")
    for side, pyz in engines.items():
        require(digest(pyz.read_bytes()) == ENGINES[side], side + " engine SHA-256")
    results = {}
    counts = Counter()
    with ZipFile(archive) as z:
        manifest = {r["path"]: (r["size"], r["sha256"]) for r in
                    json.loads(z.read("manifests/public-file-set.json"))["files"]}

        def read(name, expected=None):
            raw = z.read(name)
            actual = digest(raw)
            require(manifest[name] == (len(raw), actual), name)
            require(expected is None or expected == actual, name)
            return raw

        paired = json.loads(read(source["INDEX"], PAIR_SHA256))["cases"]
        targets = json.loads(read(RECORD))["cases"]
        require(set(targets) == {cid for cid, row in paired.items()
                                 if row["family"] == "execution_condition_readback"}, "Case inventory")
        for cid in case_ids or targets:
            row, condition = targets[cid], paired[cid]["comparison"]
            launch = condition["launch_options"]
            require(tuple(launch) in source["ALLOWED_ARGS"], cid)
            require(row["historical_verdict"] == paired[cid]["historical_verdict"], cid)
            stdin = bytes.fromhex(condition["stdin_hex"] or "")
            require(digest(stdin) == row["record"]["stdin_sha256"], cid)
            inputs = {r["relative_name"]: read(r["path"], r["sha256"]) for r in condition["inputs"]}
            require(len(inputs) == len(condition["inputs"]), cid)
            for ref in condition["native"]["outputs"]:
                read(ref["path"], ref["sha256"])
            readonly = bool(condition.get("filesystem_scope"))
            require(not readonly or cid == "SAVEIO204_delete_readonly", cid)
            runs = {}
            for side, pyz in engines.items():
                expected = row["record"]["runs"][side]
                exit_code, streams, state, began, ended = replay(
                    cid, inputs, launch, stdin, pyz, readonly, scratch, "history" in expected["outputs"])
                observed = {key: digest(raw) for key, raw in streams.items()}
                checks = {
                    "streams": observed == expected["outputs"],
                    "exit": exit_code == expected["exit_code"],
                    "filesystem": state == expected["filesystem_state"],
                }
                runs[side] = {"checks": checks, "exit": exit_code, "outputs": observed,
                              "filesystem": state, "began_utc": began, "ended_utc": ended}
                counts[side + ("_exact" if all(checks.values()) else "_different")] += 1
            results[cid] = runs
    return {"survey_sha256": pin.lower(), "engine_sha256": ENGINES, "counts": dict(counts), "cases": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("survey", "public", "candidate", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--survey-sha256", required=True)
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--scratch", type=Path, default=Path(gettempdir()))
    args = parser.parse_args()
    if not __debug__ or not hasattr(subprocess, "CREATE_NO_WINDOW"):
        parser.error("Use Windows Python without optimization flags")
    engines = {side: getattr(args, side).resolve(strict=True) for side in ENGINES}
    result = compare(args.survey, args.survey_sha256, engines, args.case, args.scratch)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(result["counts"])
    if any(name.endswith("_different") for name in result["counts"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
