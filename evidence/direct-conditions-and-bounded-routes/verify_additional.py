"""Verify the 54 non-collision replays using the archived output rules."""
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
COLLISION_DIRECTORIES = ["txt07.txt", ".pyemuera/text-root/txt07.txt"]
SURROGATE = "encoding-search-original-historical/ENCODETOUNI_UTF16_SURROGATE_20261114/0"
EXPECTED_PATH = Path(__file__).with_name("additional-replay-expected.json")


def sha(data):
    return sha256(data).hexdigest()


def body(lines):
    return [line for line in lines if not NOTICE.fullmatch(line)]


def decode(raw, encoding):
    return raw.decode(encoding).splitlines()


def assert_expected_run(name, run, baseline):
    assert run["case"] == baseline["case_id"], f"case ID changed: {name}"
    assert run["candidate_exit"] == baseline["candidate_exit"], f"candidate exit changed: {name}"
    assert run["route"] == baseline["route"], f"execution route changed: {name}"
    assert run["candidate_stream_sha256"] == baseline["candidate_stream_sha256"], (
        f"candidate response bytes changed: {name}")


def verify(root, scope="additional"):
    expected = 54 if scope == "additional" else 4
    golden = json.loads(EXPECTED_PATH.read_bytes())["scopes"][scope]["cases"]
    receipt = json.loads((root / "replay.json").read_bytes())
    assert receipt["scope"] == scope
    assert receipt["cases"] == receipt["launch_count"] == expected
    assert receipt["counts"] == {"executed": expected}
    assert len(receipt["launches"]) == expected
    assert receipt["engine_sha256"] == json.loads(EXPECTED_PATH.read_bytes())["scopes"][scope]["engine_sha256"]
    assert set(receipt["launches"]) == set(golden), "case set differs from retained acceptance baseline"
    results = {}
    for name, run in receipt["launches"].items():
        assert run["result"] == "executed"
        baseline = golden[name]
        assert_expected_run(name, run, baseline)
        if scope == "collisions":
            assert run["case"] in {
                "TEXTFILECOLLISION_LOADTEXTCMD", "TEXTFILECOLLISION_LOADTEXTEXPR",
                "TEXTFILECOLLISION_SAVETEXTCMD", "TEXTFILECOLLISION_SAVETEXTEXPR",
            }
            assert run["fixture_preconditions"] == COLLISION_DIRECTORIES
            assert run["fixture_preconditions_retained"] is True
        else:
            assert not run["case"].startswith("TEXTFILECOLLISION_")

        folder = root / name
        native_raw = (folder / "archived-native.log").read_bytes()
        assert sha(native_raw) == run["native_log_sha256"]
        streams = {key: (folder / ("candidate-" + key)).read_bytes()
                   for key in run["candidate_stream_sha256"]}
        assert {key: sha(raw) for key, raw in streams.items()} == run["candidate_stream_sha256"]
        native = decode(native_raw, "utf-16")
        encoding = "utf-8" if run["route"]["python_flags"] else "cp932"
        output = decode(streams["stdout.bin"], encoding)
        errors = decode(streams["stderr.bin"], encoding)
        expected_stop = next(((index, match) for index, line in enumerate(native)
                              if (match := NATIVE_FATAL.match(line)) or
                              (match := NATIVE_LOAD.match(line))), None)
        cli = next((match for line in errors if (match := CLI_DIAGNOSTIC.match(line))), None)

        if streams.get("pyemuera-emuera.log") == native_raw:
            result = {"outcome": "native_history_exact", "history_sha256": sha(native_raw),
                      "native_diagnostic_present": expected_stop is not None}
        elif expected_stop and cli:
            index, stop = expected_stop
            native_message = stop.groupdict().get("message") or next(
                (match["message"] for line in native[index + 1:]
                 if (match := NATIVE_DIAGNOSTIC.match(line))), None)
            native_before = body(native[:index])
            if NATIVE_LOAD.match(native[index]) and native_before == ["Now Loading..."] and output == []:
                native_before = []
            candidate_before = body(output)
            same_position = stop["file"].casefold() == cli["file"].casefold() and stop["line"] == cli["line"]
            same_message = native_message == cli["message"]
            result = {
                "outcome": "native_stop_and_body_match" if same_position and same_message and
                native_before == candidate_before else "stop_or_body_difference",
                "native": native_before, "candidate": candidate_before,
                "native_stop": [stop["file"], int(stop["line"]), native_message],
                "candidate_stop": [cli["file"], int(cli["line"]), cli["message"]],
                "matches_position": same_position, "matches_message": same_message,
                "matches_prefault_output": native_before == candidate_before,
            }
        elif not expected_stop and not cli and body(native) == body(output):
            result = {"outcome": "native_output_matches_after_log_notice_removal", "output": body(output)}
        else:
            result = {"outcome": "requires_condition_review", "native": body(native),
                      "candidate": body(output), "candidate_stderr": errors}
        results[name] = {"case_id": run["case"], "candidate_exit": run["candidate_exit"], **result}
        assert result["outcome"] == baseline["outcome"], f"classified outcome changed: {name}"

    assert len(results) == expected
    summary = Counter(row["outcome"] for row in results.values())
    by_group = {}
    for name, row in results.items():
        by_group.setdefault(name.split("/")[0], Counter())[row["outcome"]] += 1
    scoped = {"scope": scope, "cases": expected, "launch_count": expected,
              "counts": summary, "groups": by_group, "launches": results,
              "survey_sha256": receipt["survey_sha256"], "engine_sha256": receipt["engine_sha256"],
              "verification_scope": "Archived verify_outputs.py outcome rules plus per-case retained outcome, candidate exit, route, and complete candidate-stream SHA-256 assertions; changed responses fail even when shape/count remain valid."}
    scoped_path = root / "scoped-readback.json"
    scoped_path.write_text(json.dumps(scoped, indent=2, ensure_ascii=False) + "\n", encoding="utf8")

    if scope == "additional":
        case = results[SURROGATE]
        assert case["outcome"] == "requires_condition_review" and case["candidate_exit"] == 1
        native = case["native"]
        assert native[:2] == case["candidate"] == ["Now Loading...", "ENCODETOUNI_SURROGATE_BEFORE"]
        assert native[2] == "SEARCHBOUND01.ERBの3行目で予期しないエラーが発生しました:Emuera1824+v24"
        message = native[3]
        assert message.startswith("System.ArgumentException:インデックス: 1 で、")
        assert native[4] == "パラメーター名:s"
        assert case["candidate_stderr"] == [
            "ERB/SEARCHBOUND01.ERB:3: E_ARGUMENT: " + message,
            native[4], "  at @SYSTEM_TITLE ERB/SEARCHBOUND01.ERB:3",
        ]
        output_path = root / "additional-verification.json"
        report = {"scope": "additional non-collision replay", "cases": 54, "launch_count": 54,
                  "outputs_classified_by": "Archived verify_outputs.py outcome rules",
                  "surrogate_case_id": "ENCODETOUNI_UTF16_SURROGATE_20261114",
                  "surrogate_native_and_cli_details_match_archived_assertions": True}
    else:
        output_path = root / "collision-verification.json"
        report = {"scope": "directory-collision replay", "cases": 4, "launch_count": 4,
                  "fixture_preconditions_checked": COLLISION_DIRECTORIES,
                  "outcomes": dict(summary)}
    report["scoped_readback_sha256"] = sha(scoped_path.read_bytes())
    report["replay_sha256"] = sha((root / "replay.json").read_bytes())
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    assert __debug__
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_additional.py ADDITIONAL_RUNS")
    verify(Path(sys.argv[1]).resolve(), scope="additional")
