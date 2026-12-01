"""Check every case reference in the portable survey evidence-route index."""
from collections import Counter
from functools import cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile

GROUP = "evidence/execution-routes-521"
INDEX = GROUP + "/index.json"


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pointer(value, path):
    require(path.startswith("/"), path)
    for part in path[1:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value



def verify_original_wait(read, doc, cid, refs):
    group = "evidence/printwait-resumption-followup"
    path = group + "/original-fixture-replay.zip"
    require(any(pointer(doc(ref["path"]), ref["pointer"]).get("path") == path
                for ref in refs), (cid, path))
    origin = doc(group + "/index.json")["cases"][cid]
    inputs = {}
    for ref in origin["inputs"]:
        name = ref["file"].split("/original/", 1)[1]
        inputs[name] = digest(read(group + "/" + ref["file"]))
        require(inputs[name] == ref["sha256"], name)
    with ZipFile(BytesIO(read(path))) as saved:
        def member(name):
            return saved.read(cid + "/" + name)

        record = json.loads(member("receipt.json"))
        require(record["case_id"] == cid and record["inputs"] == inputs, cid)
        require(record["historical_verdict"] == "unverified", cid)
        require(record["native_sha256"] == "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964", cid)
        process = record["run"]
        require(process["input_sent"] and process["desktop_closed"] and process["exit_code"] is None, cid)
        for ref in process["observation"].values():
            if isinstance(ref, dict):
                require(digest(member(ref["file"])) == ref["sha256"], (cid, ref["file"]))
        command = cid.removesuffix("C15")
        before = "BEFORE_EMPTY_" + command
        resume = "AFTER_EMPTY_" + command
        fault = "BEFORE_FAULT_" + command
        side_effect = "FIRST_TERM_SIDE_EFFECT"
        native = member("emuera.log").decode("utf-16").splitlines()
        require(native[:6] == ["Now Loading...", before, " ", resume, fault, side_effect], cid)
        require(native[6].startswith(f"{cid}.ERB\u306e7\u884c") and "AFTER_FAULT_" + command not in native, cid)
        cli = json.loads(member("cli-receipt.json"))
        require(set(cli["runs"]) == {f"{v}-{kind}" for v in ("public-3.0.0", "f034")
                                      for kind in ("enter", "eof")}, cid)
        engines = {
            "public-3.0.0": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
            "f034": "f034f17336a5275bda41a6d9b17e2b0c6f50907fcc7484488880011190817fe5",
        }
        for name, run in cli["runs"].items():
            require(run["engine_sha256"] == engines[name.rsplit("-", 1)[0]], (cid, name))
            out = member(name + ".stdout")
            err = member(name + ".stderr")
            require(run["exit_code"] == 1 and run["arguments"] == ["--debug", "."], (cid, name))
            require(digest(out) == run["stdout_sha256"] and digest(err) == run["stderr_sha256"], (cid, name))
            lines = out.decode(cli["encoding"]).splitlines()
            diagnostic = err.decode(cli["encoding"]).splitlines()[0]
            if name.endswith("-enter"):
                blank = " " if name.startswith("f034-") else ""
                require(run["stdin_hex"] == "0a" and run["blank_line"] == blank, (cid, name))
                require(lines == ["Now Loading...", before, blank, "> " + resume, fault, side_effect], (cid, name))
                require(diagnostic.startswith(f"ERB/{cid}.ERB:7: E_ARITH:"), (cid, name))
            else:
                require(run["stdin_hex"] == "" and run["blank_line"] is None, (cid, name))
                require(not any(resume in line for line in lines), (cid, name))
                require(diagnostic.startswith(f"ERB/{cid}.ERB:4: E_INPUT_EOF:"), (cid, name))



def verify(z):
    manifest = {row["path"]: (row["size"], row["sha256"]) for row in
                json.loads(z.read("manifests/public-file-set.json"))["files"]}

    @cache
    def read(name):
        relative = PurePosixPath(name)
        require(relative.parts and not relative.is_absolute() and ".." not in relative.parts
                and ":" not in name and "\\" not in name, name)
        raw = z.read(name)
        require(manifest[name] == (len(raw), digest(raw)), name)
        return raw

    @cache
    def doc(name):
        return json.loads(read(name))

    data = doc(INDEX)
    registry = {r["case_id"]: r["scenario_verdict"] for r in doc("results/survey.json")["main_scenarios"]}
    related = doc("results/related-case-observations.json")
    counts = Counter()
    records = set()
    for cid, case in data["cases"].items():
        require(registry[cid] == case["historical_verdict"], cid)
        require(case["input"] or case["output"], cid)
        counts["cases"] += 1
        counts["input"] += case["input"] is not None
        counts["output"] += case["output"] is not None
        counts["both"] += case["input"] is not None and case["output"] is not None
        for relation in ("input", "output", "later"):
            routes = case[relation]
            refs = routes["refs"] if relation != "later" and routes else (routes or [])
            for ref in refs:
                path = ref["path"]
                require(manifest[path][1] == ref["sha256"], path)
                entry = pointer(doc(path), ref["pointer"])
                require(entry is not None and entry != {}, (cid, path, ref["pointer"]))
                if isinstance(entry, dict):
                    bound_id = entry.get("case_id")
                    associated = related.get(cid, {}).get("cases", [])
                    require(bound_id is None or bound_id == cid or bound_id in associated,
                            (cid, path, bound_id))
                    if "scenario_verdict" in entry:
                        require(entry["scenario_verdict"] == registry[bound_id or cid], (cid, path))
                    if "historical_verdict" in entry:
                        require(entry["historical_verdict"] == registry[cid], (cid, path))
                if path == "evidence/invocation-paired-23/frozen-input-recovery.json":
                    require(cid in entry["case_ids"], (cid, path))
                if path in {"evidence/chara-array-invocation-161/invocation-readback.json",
                            "evidence/legacy226-restored/arraymutation180-public-invocation.json"}:
                    require(cid in doc(path)["cases"], (cid, path))
                records.add((path, ref["pointer"]))
        if case.get("replay"):
            require(case["replay"] in data["procedures"], cid)
            counts["case_launch_routes"] += 1
    require(dict(counts) == data["counts"], "Index coverage counts")
    require((counts["cases"], counts["input"], counts["output"], counts["both"]) == (521, 374, 153, 6),
            "Exact input/output populations")
    for item in data["procedures"].values():
        read(item["documentation"])
        for path in item["scripts"]:
            read(path)
    for cid in ("PRINTVKWC15", "PRINTVDWC15"):
        verify_original_wait(read, doc, cid, data["cases"][cid]["later"])
    sampling = "evidence/active-key-foreground/native-key65-sampling.json"
    for command, run in doc(sampling)["runs"].items():
        for cid in run["cases"]:
            require(any(ref["path"] == sampling and ref["pointer"] == f"/runs/{command}"
                        for ref in data["cases"][cid]["later"]), cid)
    return {**counts, "pointers_checked": len(records), "package_members_read": read.cache_info().currsize}


if __name__ == "__main__":
    with ZipFile(Path(sys.argv[1])) as archive:
        print(json.dumps(verify(archive)))
