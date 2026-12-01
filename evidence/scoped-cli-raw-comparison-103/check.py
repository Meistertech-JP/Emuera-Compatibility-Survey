"""Derive scoped comparisons from saved Native and fixed-CLI stream bytes."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

SCOPE = "evidence/scoped-cli-current-103/"
PAIRS = "evidence/paired-launch-replays-20261127/index.json"
CLI_STOP = re.compile(r"^(ERB/[^:]+):(\d+): (E_[A-Z0-9_]+): (.+)$")
NATIVE_STOP = re.compile(r"^(.+\.ERB)の(\d+)行目で(?:エラー|THROW)が発生")
NATIVE_DIAGNOSTIC = re.compile(r"^(?:エラー内容|THROW内容)[：:](.+)$")


def digest(raw):
    return sha256(raw).hexdigest()


def lines(raw):
    encodings = ("utf-16",) if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "cp932")
    for encoding in encodings:
        try:
            return raw.decode(encoding).splitlines()
        except UnicodeError:
            continue
    raise ValueError("Unexpected stream encoding")


def positions(expected, observed):
    if not expected:
        return None
    remaining = iter(enumerate(observed, 1))
    found = []
    for marker in expected:
        for number, line in remaining:
            if marker == line:
                found.append(number)
                break
        else:
            return None
    return found


def compare(first, latest, output):
    result = json.loads(latest.read_bytes())
    engines = {
        "public": "8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
        "candidate": "3db83247711c749795022a324c2d2237a882604450758be67b4cffd7f7c1b10b",
    }
    assert result["engine_sha256"] == engines
    checks = {}
    counts = Counter()
    with ZipFile(first) as z:
        manifest = {item["path"]: (item["size"], item["sha256"])
                    for item in json.loads(z.read("manifests/public-file-set.json"))["files"]}

        def read(name):
            raw = z.read(name)
            assert manifest[name] == (len(raw), digest(raw)), name
            return raw

        pairs = json.loads(read(PAIRS))["cases"]
        raw_runs = json.loads(read(SCOPE + "run/readback.json"))["cases"]
        assert result["cases"].keys() == raw_runs.keys() == {
            cid for cid, row in pairs.items() if row["family"] == "execution_condition_readback"}
        with ZipFile(BytesIO(read(SCOPE + "run/replay-outputs.zip"))) as blobs:
            for cid, row in result["cases"].items():
                comparison = pairs[cid]["comparison"]
                native = comparison["native"]
                markers = native["markers"]
                script_lines = []
                for ref in comparison["inputs"]:
                    if ref["relative_name"].upper().endswith(".ERB"):
                        raw = read(ref["path"])
                        assert digest(raw) == ref["sha256"]
                        script_lines.extend(lines(raw))
                debug_markers = bool(markers) and all(
                    any(line.strip() == "DEBUGPRINTFORML " + marker for line in script_lines)
                    for marker in markers
                )
                native_streams = {}
                refs = list(native["outputs"])
                if cid == "ASSERT02":
                    assertion = json.loads(read("evidence/assert-command-20261113-111/manifest.json"))
                    debug = assertion["outputs"]["Emuera"]
                    assert assertion["case"]["mode"] == "debug explicitly enabled"
                    assert debug["emuera_log"]["sha256"] == refs[0]["sha256"]
                    fixture = assertion["public_inputs"]["ERB/ASSERT02.ERB"]
                    assert any(ref["sha256"] == fixture["sha256"] for ref in comparison["inputs"])
                    refs.append(debug["debug_console_log"])
                for ref in refs:
                    raw = read(ref["path"])
                    assert digest(raw) == ref["sha256"]
                    native_streams[ref["path"]] = lines(raw)
                observed = {}
                for path, stream in native_streams.items():
                    observed[path] = {
                        "marker_lines": positions(markers, stream),
                        "stop_lines": [[n, match[1], int(match[2])] for n, line in enumerate(stream, 1)
                                       if (match := NATIVE_STOP.match(line))
                                       and int(match[2]) == native["stop_line"]],
                        "diagnostic_lines": [n for n, line in enumerate(stream, 1)
                                             if (match := NATIVE_DIAGNOSTIC.match(line))
                                             and match[1] == native["diagnostic"]],
                    }
                native_selected = {
                    k: None if native[field] in (None, []) else any(rec[k] for rec in observed.values())
                    for k, field in (("marker_lines", "markers"), ("stop_lines", "stop_line"),
                                     ("diagnostic_lines", "diagnostic"))}
                for name, flag in native_selected.items():
                    if flag is not None:
                        counts[f"Native {name} raw match" if flag else f"Native {name} review"] += 1
                row_output = {}
                for engine, run in row.items():
                    packaged = raw_runs[cid]["runs"][engine]
                    assert run["outputs"] == packaged["outputs"], (cid, engine)
                    assert run["exit"] == packaged["exit_code"], (cid, engine)
                    assert run["filesystem"] == packaged["filesystem_state"], (cid, engine)
                    streams = {}
                    for stream, pin in run["outputs"].items():
                        raw = blobs.read("objects/" + pin + ".bin")
                        assert digest(raw) == pin, (cid, engine, stream)
                        streams[stream] = lines(raw)
                    hits = {key: positions(markers, stream) for key, stream in streams.items()
                            if key in ("history", "stdout") or (key == "stderr" and debug_markers)}
                    diagnostics = [[n, m[1], int(m[2]), m[3], m[4]]
                                   for n, text in enumerate(streams["stderr"], 1)
                                   if (m := CLI_STOP.fullmatch(text))]
                    selected = {
                        "markers_match": any(hits.values()) if markers and native_selected["marker_lines"] else None,
                        "stop_line_match": any(m[2] == native["stop_line"] for m in diagnostics)
                        if native_selected["stop_lines"] else None,
                        "diagnostic_match": any(m[4] == native["diagnostic"] for m in diagnostics)
                        if native_selected["diagnostic_lines"] else None,
                    }
                    for field, value in selected.items():
                        if value is not None:
                            counts[f"{engine} {field} {value}"] += 1
                    row_output[engine] = {"stream_sha256": run["outputs"], "marker_lines": hits,
                                          "numbered_diagnostics": diagnostics, **selected}
                if cid == "SAVEIO204_delete_readonly":
                    assert native["diagnostic"] == '指定されたファイル"save03.sav"は読み込み専用のため削除できません'
                    expected = native["diagnostic"].replace("save03.sav", ".pyemuera/saves/3.json")
                    assert row_output["candidate"]["numbered_diagnostics"][0][2:] == [5, "E_SAVE_IO", expected]
                    assert row["candidate"]["filesystem"] == {"slot_preserved": True, "slot_readonly": True}
                    row_output["candidate"]["save_path_difference"] = "Same read-only rejection and stop line; diagnostic names the backend-specific slot."
                checks[cid] = {"original_verdict": pairs[cid]["historical_verdict"],
                               "native_raw_bindings": observed, "native_raw_match": native_selected,
                               **row_output}
    report = {
        "survey_sha256": digest(first.read_bytes()), "cli_receipt_sha256": digest(latest.read_bytes()),
        "cli_engines": engines, "case_count": len(checks), "totals": dict(counts),
        "scope": "Exact ordered whole-line markers and numbered error lines only. Missing direct encodings require individual review. CLI raw output in the replay receipt is hash-identical to the archived blob checked here.",
        "cases": checks,
    }
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(report["totals"], ensure_ascii=False))


if __name__ == "__main__":
    assert __debug__
    compare(*map(Path, sys.argv[1:]))

