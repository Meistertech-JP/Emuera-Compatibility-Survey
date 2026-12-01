"""Check retained raw outputs and the explicitly comparable native observations."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

NOTICE = re.compile(r"^※[ ※]*ログファイルをemuera\.logに出力しました[ ※]*$")
NATIVE_FATAL = re.compile(r"^(?P<file>[^:]+\.ER[HB])の(?P<line>\d+)行目でエラーが発生しました:")
NATIVE_DIAGNOSTIC = re.compile(r"^エラー内容：(?P<message>.+)$")
NATIVE_LOAD = re.compile(r"^警告Lv\d+:(?P<file>[^:]+\.ER[HB]):(?P<line>\d+)行目:(?P<message>.+)$")
CLI_DIAGNOSTIC = re.compile(r"^(?:ERB/)?(?P<file>[^:]+\.ER[HB]):(?P<line>\d+): (?P<code>E_[A-Z_]+): (?P<message>.+)$")


def sha(data):
    return sha256(data).hexdigest()


def body(lines):
    return [line for line in lines if not NOTICE.fullmatch(line)]


def decode(raw, encoding):
    return raw.decode(encoding).splitlines()


def main(root):
    receipt = json.loads((root / "replay.json").read_bytes())
    results = {}
    for name, run in receipt["launches"].items():
        if run["result"] != "executed":
            continue
        path = root / name
        raw_native = (path / "archived-native.log").read_bytes()
        assert sha(raw_native) == run["native_log_sha256"]
        streams = {key: (path / ("candidate-" + key)).read_bytes()
                   for key in run["candidate_stream_sha256"]}
        assert {key: sha(raw) for key, raw in streams.items()} == run["candidate_stream_sha256"]
        native = decode(raw_native, "utf-16")
        encoding = "utf-8" if run["route"]["python_flags"] else "cp932"
        output = decode(streams["stdout.bin"], encoding)
        errors = decode(streams["stderr.bin"], encoding)
        expected = next(((i, m) for i, line in enumerate(native)
                         if (m := NATIVE_FATAL.match(line)) or (m := NATIVE_LOAD.match(line))), None)
        cli = next((m for line in errors if (m := CLI_DIAGNOSTIC.match(line))), None)
        if streams.get("pyemuera-emuera.log") == raw_native:
            result = {"outcome": "native_history_exact",
                      "history_sha256": sha(raw_native), "native_diagnostic_present": expected is not None}
        elif expected and cli:
            idx, err = expected
            nmsg = err.groupdict().get("message") or next(
                (m["message"] for line in native[idx + 1:] if (m := NATIVE_DIAGNOSTIC.match(line))), None)
            nline = body(native[:idx])
            if NATIVE_LOAD.match(native[idx]) and nline == ["Now Loading..."] and output == []:
                # CLI can fail before its startup status while native displays it.
                nline = []
            c_line = body(output)
            same_pos = err["file"].casefold() == cli["file"].casefold() and err["line"] == cli["line"]
            same_msg = nmsg == cli["message"]
            result = {"outcome": "native_stop_and_body_match" if same_pos and same_msg and nline == c_line
                      else "stop_or_body_difference", "native": nline, "candidate": c_line,
                      "native_stop": [err["file"], int(err["line"]), nmsg],
                      "candidate_stop": [cli["file"], int(cli["line"]), cli["message"]],
                      "matches_position": same_pos, "matches_message": same_msg,
                      "matches_prefault_output": nline == c_line}
        elif not expected and not cli and body(native) == body(output):
            result = {"outcome": "native_output_matches_after_log_notice_removal",
                      "output": body(output)}
        else:
            result = {"outcome": "requires_condition_review",
                      "native": body(native), "candidate": body(output), "candidate_stderr": errors}
        results[name] = {"case_id": run["case"], "candidate_exit": run["candidate_exit"], **result}
    assert len(results) == 113
    summary = Counter(val["outcome"] for val in results.values())
    by_group = {}
    for name, result in results.items():
        by_group.setdefault(name.split("/")[0], Counter())[result["outcome"]] += 1
    report = {"survey_sha256": receipt["survey_sha256"], "engine_sha256": receipt["engine_sha256"],
              "scope": "Comparison of saved output and current executable observations. Native stop source, reason and prior output are independent assertions.",
              "cases": receipt["cases"], "launch_count": len(results), "counts": summary,
              "groups": by_group, "launches": results}
    (root / "scoped-readback.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(dict(summary))
    print(json.dumps(by_group))


if __name__ == "__main__":
    assert __debug__
    main(Path(sys.argv[1]))
