"""Read pinned Native observations and compare only their specified fields."""
from hashlib import sha256
import json
from pathlib import PurePosixPath
import re
from zipfile import ZipFile

NATIVE_SHA256 = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
ENCODINGS = {"utf-8", "utf-8-sig", "utf-16", "utf-16-le", "cp932", "ascii"}
NATIVE_STOP = re.compile(r"^([^/\\]+?\.ER[HB])の(\d+)行目でエラーが発生しました:Emuera1824\+v24$", re.I)
NATIVE_UNEXPECTED_STOP = re.compile(r"^([^/\\]+?\.ERB)の([1-9]\d*)行目で予期しないエラーが発生しました:Emuera1824\+v24$", re.I)
NATIVE_SCRIPT_END = ("関数の終端でエラーが発生しました:Emuera1824+v24", "予期しないスクリプト終端です")
NATIVE_MACRO_READ_FAULT = "System.NullReferenceException:オブジェクト参照がオブジェクト インスタンスに設定されていません。"
NATIVE_INDEX_READ_FAULT = "System.IndexOutOfRangeException:インデックスが配列の境界外です。"
PYEMUERA_OUTPUTLOG_WARNING = (
    "[PyEmuera warning] OUTPUTLOG writes the bounded text history under .pyemuera/logs; review it before sharing."
)
NATIVE_ARITHMETIC_OVERFLOW = "System.OverflowException:算術演算の結果オーバーフローが発生しました。"
NATIVE_UTF16_SCALAR_REASON = re.compile(
    r"^System\.ArgumentException:インデックス: [0-9]+ で、(?:"
    r"上位サロゲートに先導されない下位サロゲート文字が見つかりました。入力がこのエンコードにないか、|"
    r"下位サロゲートを後ろに伴わない上位サロゲート文字が見つかりました。入力がこのエンコードにないか、または)"
    r"有効な Unicode \(UTF-16\) 文字が含まれていません。$"
)
NATIVE_UTF16_SCALAR_PARAMETER = "パラメーター名:s"
NATIVE_UNICODEBYTE_FAULT = (
    "System.ArgumentOutOfRangeException:インデックスが範囲を超えています。"
    "負でない値で、コレクションのサイズよりも小さくなければなりません。",
    "パラメーター名:startIndex",
)
NATIVE_REASON = "エラー内容："
NATIVE_READER_REASON = "MinorShift.Emuera.Sub.CodeEE:"
NATIVE_ARGUMENT_EXCEPTION = "System.ArgumentException:"
NATIVE_ERH_UNSUPPORTED = "この機能は現バージョンでは使えません"
NATIVE_ERH_INVALID_HEADER = "ヘッダーの中に#で始まらない行があります"
NATIVE_ERH_WARNING = re.compile(r"^警告Lv2:([^/\\]+?\.ERH):([1-9]\d*)行目:(.+)$", re.I)
NATIVE_ERH_ABORT = "ERHの読み込み中にエラーが発生したため処理を終了しました"
NATIVE_ERB_WARNING = re.compile(r"^警告Lv2:([^/\\]+?\.ERB):([1-9]\d*)行目:(.+)$", re.I)
NATIVE_ERB_ABORT = "ERBコードに解釈不可能な行があるためEmueraを終了します"
PYEMUERA_STOP = re.compile(r"^([^\r\n]+?):(\d+): (E_[A-Z_]+): (.+)$")
DIAGNOSTIC_CHANNELS = {
    "stop_location": "diagnostic", "stop_reason": "diagnostic_message",
    "erh_load_rejection": "erh_load_rejection",
    "erh_header_line_rejection": "erh_header_line_rejection", "unexpected_stop": "unexpected_stop",
    "script_end": "script_end", "utf16_scalar_stop": "utf16_scalar_stop",
    "unexpected_index_stop": "unexpected_index_stop",
    "erb_load_stop": "erb_load_stop", "erh_load_stop": "erh_load_stop",
    "unicodebyte_stop": "unicodebyte_stop",
}


def identity(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(raw).hexdigest()


def evidence_path(root, name):
    path = PurePosixPath(name)
    if (path.is_absolute() or not path.parts or path.parts[0] != "evidence" or
            path.as_posix() != name or "\\" in name or ":" in name or ".." in path.parts):
        raise ValueError(f"Invalid Native evidence path: {name!r}")
    local = (root / path).resolve()
    if not local.is_relative_to(root):
        raise ValueError(f"Native evidence leaves the Survey: {name!r}")
    return local


def expected_lines(root, source, cache):
    path = evidence_path(root, source["path"])
    member = source.get("member")
    encoding = source["encoding"]
    if encoding not in ENCODINGS:
        raise ValueError("Invalid Native evidence encoding")
    address = path, member, source["sha256"], encoding
    if address not in cache:
        if member is None:
            raw = path.read_bytes()
        else:
            with ZipFile(path) as archive:
                matches = [ref for ref in archive.infolist() if ref.filename == member]
                if len(matches) != 1:
                    raise ValueError(f"Missing or ambiguous Native archive member: {member!r}")
                raw = archive.read(matches[0])
        if sha256(raw).hexdigest() != source["sha256"]:
            raise ValueError(f"Native evidence digest mismatch: {source['path']}")
        cache[address] = lines(raw.decode(encoding))
    return cache[address]


def expected_line(root, source, cache):
    index = source["line"]
    if type(index) is not int or index < 1:
        raise ValueError("Invalid Native line selector")
    content = expected_lines(root, source, cache)
    if index > len(content):
        raise ValueError(f"Native observation line is out of bounds: {source['path']}")
    return content[index - 1]


def selected_state(raw):
    def unique(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("Duplicate selected-state key")
        return fields

    state = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(state, dict) or not state or any(
        not name or type(value) not in (int, str) for name, value in state.items()
    ):
        raise ValueError("Selected state must map variable names to integers or strings")
    return state


def lines(text):
    # Strip only the carriage return in CRLF. U+0085, U+2028, lone CR,
    # trailing spaces and blank lines can all be observable.
    return text.replace("\r\n", "\n").split("\n")


def utf16_scalar_stop(location, message, parameter):
    stop = NATIVE_UNEXPECTED_STOP.fullmatch(location)
    if stop and NATIVE_UTF16_SCALAR_REASON.fullmatch(message) and parameter == NATIVE_UTF16_SCALAR_PARAMETER:
        return [stop[1].casefold(), int(stop[2]), message, parameter]
    return None


def load(root, suite, conditions, *, content=None):
    """Read only case-bound contracts. A historical verdict never supplies a value."""
    path = root / "cases/native-expectations" / (suite + ".jsonl")
    contracts, cache = {}, {}
    if content is None:
        if not path.is_file():
            return contracts
        content = path.read_bytes()
    case_ids = {case for case, _ in conditions}
    for line in content.splitlines():
        row = json.loads(line)
        key = row["id"], row["condition_key"]
        eligible = key in conditions or (key[1] is None and key[0] in case_ids)
        if (key in contracts or not eligible or (key[1] is None and row["checks"]) or
                row["native_sha256"] != NATIVE_SHA256 or
                not row["scope_ja"] or not row["scope_en"] or not isinstance(row["checks"], list) or
                not isinstance(row["missing"], list) or any(not isinstance(s, str) or not s for s in row["missing"])):
            raise ValueError(f"Invalid Native expectation for {row['id']}")
        checks = []
        for check in row["checks"]:
            kind = check["kind"]
            channel = check["channel"]
            if kind == channel == "selected_state":
                source = check["expected"]
                path = evidence_path(root, source["path"])
                raw = path.read_bytes()
                if set(source) != {"path", "sha256"} or sha256(raw).hexdigest() != source["sha256"]:
                    raise ValueError(f"Invalid Native selected state for {row['id']}")
                checks.append(dict(check, value=selected_state(raw)))
                continue
            if kind == "transcript" and channel in ("analysis_log", "outputlog", "stdout"):
                if "prefix" in check or "line" in check["expected"]:
                    raise ValueError("A Native transcript must bind the entire evidence member")
                checks.append(dict(check, value=expected_lines(root, check["expected"], cache)))
                continue
            if kind == "before_native_stop" and channel == "stdout":
                source = check["expected"]
                stop = expected_line(root, source, cache)
                if ("prefix" in check or source["line"] <= 1
                        or not (NATIVE_STOP.fullmatch(stop) or NATIVE_UNEXPECTED_STOP.fullmatch(stop))):
                    raise ValueError(f"Missing boundary for the Native stop transcript for {row['id']}")
                before = expected_lines(root, source, cache)[:source["line"] - 1]
                checks.append(dict(check, value=before + [""]))
                continue
            if kind == "marker_sequence" and channel in ("stdout", "outputlog"):
                prefix = check.get("prefix")
                if not isinstance(prefix, str) or not prefix or "line" in check["expected"]:
                    raise ValueError("A Native marker sequence needs a prefix and an entire source log")
                markers = [line for line in expected_lines(root, check["expected"], cache) if line.startswith(prefix)]
                if not markers:
                    raise ValueError("The Native source log has no lines with the declared marker prefix")
                checks.append(dict(check, value=markers))
                continue
            if kind in ("wrapped_output_line", "logical_output_line") and channel in ("stdout", "outputlog"):
                source = check["expected"]
                first = expected_line(root, source, cache)
                start = source["line"]
                if "last_line" in source:
                    end = source["last_line"]
                    if "continuation_line" in source or type(end) is not int or not 1 <= end - start <= 7:
                        raise ValueError("A wrapped Native output line must bind two to eight adjacent display rows")
                else:
                    end = source.get("continuation_line")
                    if type(end) is not int or end != start + 1:
                        raise ValueError("A wrapped Native output line must bind two adjacent display rows")
                parts = [first]
                parts.extend(expected_line(root, dict(source, line=index), cache)
                             for index in range(start + 1, end + 1))
                if not all(parts):
                    raise ValueError("A wrapped Native output line requires non-empty rows")
                if kind == "logical_output_line":
                    prefix = check.get("prefix")
                    if not isinstance(prefix, str) or not prefix or not first.startswith(prefix):
                        raise ValueError("A logical Native output line requires its starting marker")
                    if sum(row.startswith(prefix) for row in expected_lines(root, source, cache)) != 1:
                        raise ValueError("A logical Native output marker must identify one row")
                    checks.append(dict(check, line="".join(parts), physical_rows=parts))
                else:
                    if "prefix" in check:
                        raise ValueError("A wrapped Native output line cannot specify a prefix")
                    checks.append(dict(check, line="".join(parts)))
                continue
            if not ((kind in DIAGNOSTIC_CHANNELS and channel == DIAGNOSTIC_CHANNELS[kind]) or
                    (kind in ("line", "rendered_line") and channel in ("stdout", "outputlog"))):
                raise ValueError(f"Unsupported Native comparison rule: {kind}")
            line = expected_line(root, check["expected"], cache)
            prefix = check.get("prefix")
            if prefix is not None and (not prefix or not line.startswith(prefix)):
                raise ValueError(f"Native line conflicts with its prefix for {row['id']}")
            if kind == "stop_location":
                location = NATIVE_STOP.fullmatch(line) or NATIVE_UNEXPECTED_STOP.fullmatch(line)
                if not location:
                    raise ValueError(f"Unrecognized Native stop location for {row['id']}")
                checks.append(dict(check, value=[location[1].casefold(), int(location[2])]))
            elif kind == "stop_reason":
                wrappers = (NATIVE_REASON, NATIVE_READER_REASON, NATIVE_ARGUMENT_EXCEPTION)
                reason = next((line.removeprefix(wrapper) for wrapper in wrappers
                               if line.startswith(wrapper)), "")
                if line in (NATIVE_ARITHMETIC_OVERFLOW, NATIVE_MACRO_READ_FAULT):
                    reason = line
                if not reason:
                    raise ValueError(f"Unrecognized Native stop reason for {row['id']}")
                checks.append(dict(check, value=reason))
            elif kind == "script_end":
                following = dict(check["expected"], line=check["expected"]["line"] + 1)
                if (line, expected_line(root, following, cache)) != NATIVE_SCRIPT_END:
                    raise ValueError(f"Unrecognized Native script-end diagnostic for {row['id']}")
                checks.append(dict(check, value=list(NATIVE_SCRIPT_END)))
            elif kind in ("utf16_scalar_stop", "unicodebyte_stop"):
                source = check["expected"]
                reason = expected_line(root, dict(source, line=source["line"] + 1), cache)
                parameter = expected_line(root, dict(source, line=source["line"] + 2), cache)
                if kind == "utf16_scalar_stop":
                    value = utf16_scalar_stop(line, reason, parameter)
                else:
                    stop = NATIVE_UNEXPECTED_STOP.fullmatch(line)
                    value = ([stop[1].casefold(), int(stop[2]), reason, parameter]
                             if stop and (reason, parameter) == NATIVE_UNICODEBYTE_FAULT else None)
                if value is None:
                    raise ValueError(f"Unrecognized Native diagnostic for {row['id']}: {kind}")
                checks.append(dict(check, value=value))
            elif kind == "erb_load_stop":
                source = check["expected"]
                stop = NATIVE_ERB_WARNING.fullmatch(line)
                declaration = expected_line(root, dict(source, line=source["line"] + 1), cache)
                abort = expected_line(root, dict(source, line=source["line"] + 2), cache)
                if not stop or not declaration.startswith(("#DIM ", "#DIMS ")) or abort != NATIVE_ERB_ABORT:
                    raise ValueError(f"Unrecognized Native ERB declaration load stop for {row['id']}")
                checks.append(dict(check, value=[stop[1].casefold(), int(stop[2]), stop[3]]))
            elif kind == "erh_load_stop":
                source = check["expected"]
                stop = NATIVE_ERH_WARNING.fullmatch(line)
                abort = expected_line(root, dict(source, line=source["line"] + 1), cache)
                if not stop or abort != NATIVE_ERH_ABORT:
                    raise ValueError(f"Unrecognized Native ERH load stop for {row['id']}")
                checks.append(dict(check, value=[stop[1].casefold(), int(stop[2]), stop[3]]))
            elif kind in ("erh_load_rejection", "erh_header_line_rejection", "unexpected_stop", "unexpected_index_stop"):
                pattern, message, confirmation = {
                    "erh_load_rejection": (NATIVE_ERH_WARNING, NATIVE_ERH_UNSUPPORTED, NATIVE_ERH_ABORT),
                    "erh_header_line_rejection": (NATIVE_ERH_WARNING, NATIVE_ERH_INVALID_HEADER, NATIVE_ERH_ABORT),
                    "unexpected_stop": (NATIVE_UNEXPECTED_STOP, None, NATIVE_MACRO_READ_FAULT),
                    "unexpected_index_stop": (NATIVE_UNEXPECTED_STOP, None, NATIVE_INDEX_READ_FAULT),
                }[kind]
                stop = pattern.fullmatch(line)
                following = dict(check["expected"], line=check["expected"]["line"] + 1)
                if not stop or (message is not None and stop[3] != message) or expected_line(root, following, cache) != confirmation:
                    msg = "ERH loader rejection" if kind.startswith("erh_") else "unexpected stop"
                    raise ValueError(f"Unrecognized Native {msg} for {row['id']}")
                checks.append(dict(check, value=[stop[1].casefold(), int(stop[2])]))
            else:
                checks.append(dict(check, line=line))
        contracts[key] = dict(row, checks=checks)
    return contracts


def compare(contract, observation):
    if observation is None:
        return {"outcome": "execution_unavailable", "checks": []}
    if not contract:
        return {"outcome": "unverified", "checks": [],
                "missing": ["No Native observation is bound to this exact fixture and input condition."]}
    results = []
    cursors = {}
    for check in contract["checks"]:
        actual = observation.get(check["channel"])
        channel = check["channel"]
        if check["kind"] in DIAGNOSTIC_CHANNELS or check["kind"] == "selected_state":
            expected = check["value"]
            matches = [] if actual is None else [actual]
            outcome = ("unverified" if actual is None else "matched" if actual == expected else "different")
        elif check["kind"] == "logical_output_line":
            expected = check["line"]
            physical = check["physical_rows"]
            rows = [] if actual is None else lines(actual)
            starts = [i for i, row in enumerate(rows) if row.startswith(check["prefix"])]
            matches = [rows[i] for i in starts]
            outcome = "unverified" if actual is None or len(starts) > 1 else "different"
            if len(starts) == 1:
                start = starts[0]
                matches = rows[start:start + 1] if rows[start] == expected else rows[start:start + len(physical)]
                if start > cursors.get(channel, -1) and (matches == [expected] or matches == physical):
                    outcome = "matched"
                    cursors[channel] = start + len(matches) - 1
        elif check["kind"] in ("transcript", "marker_sequence", "before_native_stop"):
            expected = check["value"]
            matches = [] if actual is None else lines(actual)
            if check["kind"] == "marker_sequence":
                matches = [line for line in matches if line.startswith(check["prefix"])]
            outcome = ("unverified" if actual is None else "matched" if matches == expected else "different")
        else:
            expected = check["line"]
            prefix = check.get("prefix")
            candidates = [] if actual is None else [
                (index, line) for index, line in enumerate(lines(actual))
                if (line.startswith(prefix) if prefix is not None else line == expected)]
            matches = [line for _, line in candidates]
            if actual is None or (prefix is not None and len(candidates) > 1):
                outcome = "unverified"
            else:
                next_index = next((index for index, line in candidates
                                   if index > cursors.get(channel, -1) and line == expected), None)
                outcome = "different" if next_index is None else "matched"
                if next_index is not None:
                    cursors[channel] = next_index
                elif check["kind"] == "rendered_line":
                    outcome = "text_difference_unclassified"
        results.append({"outcome": outcome, "expected": expected, "actual": matches,
                        "source": check["expected"], "channel": channel})
    states = {row["outcome"] for row in results}
    if "different" in states:
        decision = "different"
    elif states == {"matched"} and not contract["missing"]:
        decision = "matched_scoped"
    else:
        decision = "unverified"
    return {"outcome": decision, "checks": results, "missing": contract["missing"],
            "scope_ja": contract["scope_ja"], "scope_en": contract["scope_en"]}


def change_from_native(current, previous):
    """Recognize a direction only when both builds have determinate Native results."""
    if previous is None:
        return "not_requested"
    return {("matched_scoped", "different"): "regression",
            ("different", "matched_scoped"): "compatibility_improvement",
            ("matched_scoped", "matched_scoped"): "no_change_in_scope",
            ("different", "different"): "both_differ_from_native"}.get((previous, current), "undetermined")


def pyemuera_diagnostics(stderr, exit_code, stdout=None):
    if stderr is None:
        return {}
    physical = lines(stderr)
    stops = [match for line in physical if (match := PYEMUERA_STOP.fullmatch(line))]
    if len(stops) != 1:
        if not stops and exit_code == 1 and len(physical) >= 2:
            unicodebyte = [
                [stop[1].casefold(), int(stop[2]), reason, parameter]
                for line, reason, parameter in zip(physical, physical[1:], physical[2:])
                if (reason, parameter) == NATIVE_UNICODEBYTE_FAULT
                and (stop := NATIVE_UNEXPECTED_STOP.fullmatch(line))
            ]
            if len(unicodebyte) == 1:
                return {"unicodebyte_stop": unicodebyte[0]}
            if len(physical) >= 3 and (fault := utf16_scalar_stop(*physical[:3])) is not None:
                return {"utf16_scalar_stop": fault}
            runtime_lines = physical[1:] if physical[0] == PYEMUERA_OUTPUTLOG_WARNING else physical
            if len(runtime_lines) >= 2 and (stop := NATIVE_UNEXPECTED_STOP.fullmatch(runtime_lines[0])):
                location = [stop[1].casefold(), int(stop[2])]
                if runtime_lines[1] == NATIVE_MACRO_READ_FAULT:
                    return {"unexpected_stop": location}
                if runtime_lines[1] == NATIVE_INDEX_READ_FAULT:
                    return {"unexpected_index_stop": location}
            if physical[1] == NATIVE_ERH_ABORT and (stop := NATIVE_ERH_WARNING.fullmatch(physical[0])):
                location = [stop[1].casefold(), int(stop[2])]
                result = {"erh_load_stop": [*location, stop[3]]}
                if stop[3] == NATIVE_ERH_INVALID_HEADER:
                    result["erh_header_line_rejection"] = location
                return result
            tail = physical[-3:-1] if physical[-1] == "" else physical[-2:]
            if tuple(tail) == NATIVE_SCRIPT_END:
                return {"script_end": list(NATIVE_SCRIPT_END)}
        return {"diagnostic": [], "diagnostic_message": "", "script_end": [],
                "erb_load_stop": [], "erh_load_stop": []} if not stops and exit_code == 0 else {}
    stop = stops[0]
    name = PurePosixPath(stop[1].replace("\\", "/")).name.casefold()
    location = [name, int(stop[2])]
    diagnostic = {"diagnostic": location, "diagnostic_message": stop[4]}
    if exit_code == 1 and name.endswith(".erb"):
        if stop[3] == "E_INDEX" and stop[4] == NATIVE_INDEX_READ_FAULT:
            diagnostic["unexpected_index_stop"] = location
        if stop[3] == "E_ARGUMENT" and stop[4] == "UNICODEBYTE requires a nonempty string":
            diagnostic["unicodebyte_stop"] = [*location, stop[4]]
        if stop[3] in ("E_DECLARATION", "E_TYPE") and stdout is not None and lines(stdout) == ["Now Loading...", ""]:
            diagnostic["erb_load_stop"] = [*location, stop[4]]
        elif stop[3] == "E_LOAD" and stop[4] == NATIVE_ERB_ABORT and stdout is not None:
            printed = lines(stdout)
            if len(printed) == 5 and printed[0] == "Now Loading..." and printed[3:] == [NATIVE_ERB_ABORT, ""]:
                warning = NATIVE_ERB_WARNING.fullmatch(printed[1])
                if (warning and [warning[1].casefold(), int(warning[2])] == location
                        and printed[2].startswith(("#DIM ", "#DIMS "))):
                    diagnostic["erb_load_stop"] = [*location, warning[3]]
    if (exit_code == 1 and name.endswith(".erh") and stop[3] == "E_UNSUPPORTED" and
            stop[4] in ("ERH directive #FUNCTION", "ERH directive #FUNCTIONS")):
        diagnostic["erh_load_rejection"] = location
    if name.endswith(".erh"):
        at_loader = (exit_code == 1 and stop[3] in ("E_DECLARATION", "E_TYPE") and
                     stdout is not None and lines(stdout) == ["Now Loading...", ""])
        diagnostic["erh_load_stop"] = [*location, stop[4]] if at_loader else []
    return diagnostic
