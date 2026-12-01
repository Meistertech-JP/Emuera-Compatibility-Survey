"""Verify the four projected STRCMP observation segments and their source."""
from functools import cache
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile

GROUP = "evidence/strcmp-native-logs"
INDEX = GROUP + "/index.json"
BEFORE = b"PRINTL DONE\r\n"
AFTER = BEFORE + b"OUTPUTLOG\r\n"


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def observations(raw):
    codec = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "cp932"
    return [line for line in raw.decode(codec).splitlines()
            if line == "DONE" or line.startswith(("CASE=", "EMPTY=", "JP=", "A="))]


def verify(archive):
    raw = archive.read
    manifest = {entry["path"]: (entry["size"], entry["sha256"]) for entry in
                json.loads(raw("manifests/public-file-set.json"))["files"]}

    @cache
    def checked(path, pin, size):
        member = PurePosixPath(path)
        require(not member.is_absolute() and ".." not in member.parts
                and ":" not in path and "\\" not in path, path)
        data = raw(path)
        require((len(data), digest(data)) == (size, pin) == manifest[path], path)
        return data

    index = json.loads(raw(INDEX))
    registry = {r["case_id"]: r["scenario_verdict"] for r in json.loads(raw("results/survey.json"))["main_scenarios"]}
    previous = json.loads(raw("evidence/regex-strcmp-current-09/index.json"))["cases"]
    require(set(index["cases"]) == {"STRCMP02", "STRCMP03", "STRCMP04", "STRCMP05"}, "Case population")
    for cid, row in index["cases"].items():
        require(row["historical_verdict"] == previous[cid]["historical_verdict"] == registry[cid], cid)
        files = {key: checked(ref["path"],ref["sha256"],ref["bytes"]) for key,ref in row["files"].items()}
        require(files["original_erb"].count(BEFORE) == 1, cid)
        require(files["original_erb"].replace(BEFORE,AFTER) == files["derived_erb"], cid)
        require(files["derived_erb"].replace(AFTER,BEFORE) == files["original_erb"], cid)
        expected = previous[cid]["native_expected"][1:]
        require(row["archived_native_observations"] == expected and expected[-1] == "DONE", cid)
        for side, label in (("native", "native_history"),("public", "public_stdout"),
                            ("candidate", "candidate_stdout")):
            selected = observations(files[label])
            require(row["observations"][side] == selected, (cid,side))
            require((selected == expected) == (side != "public"), (cid,side))
        require(row["cli_exit"] == {"public":0,"candidate":0}, cid)
        require(row["native_scope"] == {"input_sent":False,"desktop_closed":True,
                                        "outcome":"forced_termination"}, cid)
    return {"cases": len(index["cases"]), "verified_assets": checked.cache_info().currsize,
            "current_native_matches":4, "public_differences":4}


if __name__ == "__main__":
    with ZipFile(Path(sys.argv[1])) as result:
        print(json.dumps(verify(result)))
