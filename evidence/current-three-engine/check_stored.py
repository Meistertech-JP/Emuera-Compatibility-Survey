"""Validate the fresh three-engine observations against the packaged streams."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

GROUP = "evidence/current-three-engine"
INDEX = GROUP + "/index.json"


def digest(raw):
    return sha256(raw).hexdigest()


def demand(condition, label):
    if not condition:
        raise ValueError(label)


def decode(raw):
    return raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("cp932")


def verify(read):
    data = json.loads(read(INDEX))
    scenarios = json.loads(read("results/survey.json"))["main_scenarios"]
    verdicts = {row["case_id"]: row["scenario_verdict"] for row in scenarios}

    @cache
    def source(path, wanted, size):
        raw = read(path)
        demand(digest(raw) == wanted and len(raw) == size, path)
        return raw

    def get(ref):
        return source(ref["path"], ref["sha256"], ref["bytes"])

    for run in data["launches"].values():
        for x in run["files"].values():
            get(x)
    counts = Counter()
    for cid, row in data["cases"].items():
        demand(row["historical_verdict"] == verdicts[cid], cid)
        run = data["launches"][row["launch"]]
        files = run["files"]
        family = row["family"]
        counts[family] += 1
        if family == "wait":
            observed = row["markers"]
            stage = row["stage"]
            heads = tuple(f"{word}240 {stage} " for word in ("ARM", "AFTER", "STATE"))
            for side in ("native", "public", "candidate"):
                raw = get(files[f"{side}.history"])
                demand(raw == get(files["native.history"]), cid)
                demand([x for x in decode(raw).splitlines() if x.startswith(heads)] == observed, cid)
            for side in ("public", "candidate"):
                lines = decode(get(files[f"{side}.stdout"])).splitlines()
                selected = [x[2:] if x == "> " + observed[1] else x for x in lines]
                demand([x for x in selected if x.startswith(heads)] == observed, cid)
            provenance = data["wait_original_input_provenance"]
            for name, ref in run["inputs"].items():
                demand(all(fields[name] == ref["sha256"] for fields in provenance["sha256_by_mode"].values()), name)
        elif family == "sprite_existing":
            native = get(files["native.history"])
            demand(native == get(files["candidate.history"]), cid)
            markers = [x for x in decode(native).splitlines()
                       if x.startswith(("BEGIN230", "BEFORE230", "OBS230", "DONE230"))]
            demand(markers == row["markers"] and markers[-1] == "DONE230", cid)
            demand(row["public_diagnostic_code"] in decode(get(files["public.stderr"])), cid)
        else:
            for side, label in (("native", "native.history"), ("release", "public.stdout"),
                                ("candidate", "candidate.stdout")):
                lines = decode(get(files[label])).splitlines()
                if cid.startswith("SPRITEABSENT_"):
                    actual = [line for line in lines if line.startswith("AFTER=") or line == "DONE"]
                else:
                    heads = tuple(x.partition(" ")[0] for x in row["markers"]["native"])
                    actual = [line for line in lines if line.partition(" ")[0] in heads]
                demand(actual == row["markers"][side], (cid, side, actual))
            demand(row["markers"]["native"] == row["markers"]["candidate"], cid)
            counts["invocation_public_matching"] += row["markers"]["native"] == row["markers"]["release"]
    demand(dict(counts) == {"wait": 6, "sprite_existing": 2, "invocation": 23,
                           "invocation_public_matching": 15}, dict(counts))
    demand(len(data["launches"]) == 14, "Launch count")
    return {"cases": len(data["cases"]), "launch_groups": len(data["launches"]),
            "assets_rehashed": source.cache_info().currsize, **counts}


if __name__ == "__main__":
    with ZipFile(Path(sys.argv[1])) as z:
        print(json.dumps(verify(z.read)))
