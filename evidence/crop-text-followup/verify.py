"""Read back the case-specific display markers, inputs and saved crop links."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def marker_lines(data, expression):
    code = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "cp932"
    return [line for line in data.decode(code).splitlines() if re.search(expression, line)]


def verify():
    index = json.loads((HERE / "index.json").read_bytes())["cases"]
    require(len(index) == 6, "Unexpected case count")
    observed = {}
    for cid, entry in index.items():
        manifest = {}
        for ref in entry["files"]:
            path = (ROOT / ref["path"]).resolve()
            require(path.is_relative_to(ROOT) and ref["path"] not in manifest, f"{cid}: invalid asset path")
            raw = path.read_bytes()
            require(len(raw) == ref["size"] and sha256(raw).hexdigest() == ref["sha256"], f"{cid}: invalid {path.name}")
            manifest[ref["path"]] = raw
        expression = entry["marker_regex"]
        markers = {}
        for side, row in entry["observations"].items():
            values = marker_lines(manifest[row["text_output"]], expression)
            require(values == row["markers"] and values, f"{cid}: marker mismatch on {side}")
            markers[side] = values
        require(markers["native"] == entry["historical_native_transcription"], f"{cid}: prior crop transcription differs")
        require(markers["native"] == markers["candidate_3_1"], f"{cid}: current engine differs")
        modified = manifest[entry["native_fixture"]["path"]]
        name, = [name for name in entry["original_inputs"] if name.endswith(".ERB")]
        original = manifest[entry["original_inputs"][name]["path"]]
        quit_tokens = list(re.finditer(rb"(?m)^QUIT[ \t]*(\r?\n)", original))
        last = quit_tokens[-1]
        require(modified == original[:last.start()] + b"OUTPUTLOG" + last[1] + original[last.start():],
                f"{cid}: fixture change exceeds Native log instrumentation")
        observed[cid] = {"native": markers["native"], "historical_cli_markers_match": markers["public_3_0"] == markers["native"]}
    return observed


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False))
