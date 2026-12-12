"""Compare only the saved Emuera scope, separately from PyEmuera-specific observations."""
import json
from pathlib import Path
import re
import runpy
import sys
from zipfile import ZipFile

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
NATIVE = EVIDENCE / "native-v24/main-review06"
POINTER = runpy.run_path(str(NATIVE / "pointer-replay/replay.py"))
MATCH = "matched_scoped"
DIFF = "different_scoped"
ENV = "environment_difference"


def pointer(cid, spec, facts, raw, actual):
    observed, verify = POINTER["observed"], POINTER["check_values"]
    axis, form = spec["axis"], spec["form"]
    saved = observed(raw, cid)
    verify(saved, [v for _, v, _ in saved], form)
    # Recheck the archived Native origin witness without starting the Native executable.
    with ZipFile(NATIVE / "alternate-captures.zip") as archive:
        row, = [r for r in json.loads(archive.read("pointer/native/geometry.json")) if r["axis"] == axis]
        window, = [w for w in row["launch"]["observation"]["windows"] if (w["width"], w["height"]) == (760, 461)]
        coordinate = -window[axis] - (window["height"] if axis == "y" else 0)
        witness = observed(archive.read(f"pointer/native/{axis}/outputlog.bin"), row["case"])
        verify(witness, [coordinate] * 2, "expr")
    replies = facts["positions"]
    if facts["requests"] != 2 or len(replies) != 2:
        return False
    if sys.platform == "win32":
        origin = dict(zip(("x", "y"), (-v for v in facts["canvas_root"])))
        if facts["cursor_available"] or replies != [origin, origin]:
            return False
    offset = facts["viewport"]["height"] if axis == "y" else 0
    verify(observed(actual, cid), [p[axis] - offset for p in replies], form)
    return True


def classic(cid, before, now, viewport):
    _, target, arg = cid.split("_")
    if target.startswith("CLIENT"):
        dim = target[6:]
        prefix = dim + "243 V="
        if prefix + str(viewport[dim.lower()]) not in now:
            return False
    elif target == "ISACTIVE":
        prefix = ("ACTIVE243 ", "ACTIVE_END243 ")
    else:
        prefix = f"KEY243 {target} KEY={arg} "
    def extract(lines):
        return [v for v in lines if v.startswith(prefix)]
    return (not viewport["focused"] and "DONE243" in now and bool(extract(before))
            and extract(before) == extract(now))


def graphic_error(cid, raw, actual, diagnostic):
    ref = EVIDENCE / "review05-graphics-original-tk/cases" / cid / "native-diagnostic.json"
    if not ref.exists():
        return False
    expected = json.loads(ref.read_bytes())["observation"]
    if not expected or not raw.startswith(actual):
        return False
    tail = raw[len(actual):].decode("utf-16le").splitlines()
    header = f"{expected['file']}の{expected['line']}行目"
    return (len(tail) >= 3 and tail[1].startswith(header) and any(expected["reason"] in s for s in tail[2:])
            and diagnostic == dict(file="ERB/" + expected["file"], line=expected["line"],
                                   diagnostic_message=expected["reason"]))


def display(cid, before, now, facts):
    marker = cid.split("_", 1)[1]

    def section(lines):
        begin = lines.index(marker + "_BEGIN")
        return lines[begin + 1:lines.index(marker + "_END", begin)]

    a, b = section(before), section(now)
    if a == b:
        return MATCH
    unit = {"13": "-", "14": "-", "15": "x1/2", "17": "x{ZZ202H(1)}", "18": "ab"}[marker[-2:]]
    count, width, extra = facts["widths"][unit]
    prefix = "P>" if marker[-2:] in ("14", "15", "17") else ""
    if (not width <= 757 < extra or a[:2] != b[:2] or a[-2:] != b[-2:]
            or "".join(b[2:-2]) != prefix + unit * count or len(b) != len(a)):
        return DIFF
    if prefix:
        first, more = facts["wraps"][b[2]]
        if not first <= 757 < more:
            return DIFF
    return ENV


def html(before, now, facts):
    if len(now) != len(before) or len(now) != 9 or now[:2] != before[:2] or now[-1] != before[-1]:
        return DIFF
    for i, unit in ((2, "-"), (4, "-"), (6, "ab")):
        count, width, extra = facts["widths"][unit]
        first, more = facts["wraps"][now[i]]
        if not (width <= 757 < extra and first <= 757 < more):
            return DIFF
        prefix = before[i].split("LEN=")[0]
        if now[i] + now[i+1] != f"{prefix}LEN={count * len(unit)} TEXT=[{unit * count}]":
            return DIFF
    return ENV


def no_arial(cid, before, now):
    alt = before.copy()
    for tag in ("known", "dynamic_known"):
        pos = alt.index(tag + "=1")
        alt[pos] = tag + "=0"
        if cid.endswith("-command"):
            alt[pos+1] = alt[pos+1].replace("R=1,", "R=0,")
    return alt == now


def held(lines):
    # HELD samples vary with scheduling. Require the two final releases and all evaluation counts.
    summary, = [s for s in lines if s.startswith("HELD_CAPTURE ")]
    blocks = [s for s in lines if s.startswith("HELD_BLOCK ")]
    n = len(blocks)
    if n < 3 or summary != f"HELD_CAPTURE N={n} MAXPOS={n-2} REL=2 H={8+4*n} R0=701 R1=861116 INPUT=[A]":
        raise ValueError("Capture summary")
    for i, value in enumerate(blocks):
        down = int(i < n - 2)
        if value != f"HELD_BLOCK I={i} AP=1 AQ=1 V0={down} V1=0 V2={down} V3=0 H={12+4*i}":
            raise ValueError("Held sample")
    return lines[:lines.index(summary)] + lines[lines.index(blocks[-1])+1:]


def compare_log(cid, spec, facts, raw, actual):
    mode = spec["mode"]
    viewport = facts["viewport"]
    before, now = (s.decode("utf16").splitlines() for s in (raw, actual))
    diag = facts.get("diagnostic")
    if mode == "timed":
        if facts["ends"] or facts["wait"] != "integer":
            return DIFF
        timeout = not spec["inputs"] or cid in ("TINPUTEMPTY01", "TONEINPUTEMPTY01")
        if ("input.expired" if timeout else "input.accepted") not in facts["events"]:
            return DIFF
    elif facts["ends"] != 1:
        return DIFF
    if mode in ("graphics", "pointer", "display", "font", "html") and viewport["width"] != 757:
        return DIFF
    if mode == "display":
        if not diag or diag["file"] != "ERB/SEARCHBOUND01.ERB" or diag["line"] != 300 or "DRAWLINE" not in diag["diagnostic_message"]:
            return DIFF
        return display(cid, before, now, facts)
    if diag:
        return MATCH if mode == "graphics" and graphic_error(cid, raw, actual, diag) else DIFF
    if cid.startswith("CLASSIC243_"):
        return MATCH if classic(cid, before, now, viewport) else DIFF
    if cid.startswith(("CLICONSOLE228", "HOST247", "FONTCLIENT223_client", "FONTCLIENT223_height", "CLIENTDIM247")):
        if (viewport["width"], viewport["height"]) != (760, 461):
            return DIFF
    if mode == "pointer":
        return MATCH if pointer(cid, spec, facts, raw, actual) else DIFF
    if mode == "debug" and not (facts["debug_mapped"] and facts["console"] == spec["console"]):
        return DIFF
    if mode == "passive" and cid.startswith("UIQUERY237") and viewport["focused"]:
        return DIFF
    if mode == "skip":
        if facts["right_click_wait"] != "wait" or "input.expired" not in facts["events"]:
            return DIFF
        previous = json.loads((EVIDENCE / "review05-menu-and-active/linux-right-click.json").read_bytes())
        for pair in previous["physical_wraps"]:
            a, b = pair["rows"]
            if a in now and now[now.index(a)+1:now.index(a)+2] == [b]:
                i = now.index(a)
                now[i:i+2] = [a+b]
        return MATCH if before == now else DIFF
    if mode == "active":
        start = "STATE ACTIVE=0 PHASE=0 R0=701 R1=861116"
        return MATCH if before[before.index(start):] == now[now.index(start):] else DIFF
    if mode == "released":
        def normalize(lines):
            return [re.sub(r" POLLS=\d+$", "", s) if s.startswith("ACTIVATION ") else s for s in lines]
        return MATCH if normalize(before) == normalize(now) else DIFF
    if mode == "cold":
        def sample(lines):
            # Native and X11 may split the INPUT=[A] suffix at different columns.
            start, = [i for i, s in enumerate(lines) if s.startswith("COLD_SAMPLE ")]
            end = lines.index("COLD_DUMP_NOT_AUTO_PASS", start + 1)
            return lines[:start] + ["".join(lines[start:end])] + lines[end:]
        return MATCH if sample(before) == sample(now) else DIFF
    if mode == "held":
        return MATCH if held(before) == held(now) and now[-1] == "HELD_DUMP_COMPLETE" else DIFF
    if cid == "TINPUTINVALIDRETRY01":
        if not re.fullmatch(r"残り (?:[0-9]|[12][0-9]|30)\.[0-9]", now[1]):
            return DIFF
        return MATCH if before[:1]+before[2:] == now[:1]+now[2:] else DIFF
    if raw == actual:
        return MATCH
    if mode == "html":
        return html(before, now, facts)
    if mode == "font" and not facts["arial"] and no_arial(cid, before, now):
        return ENV
    return DIFF


def compare(cid, spec, facts, raw, actual):
    if facts.get("unobserved") or facts.get("callback_error") or not facts.get("viewable") or not actual:
        return dict(outcome="unobserved", reason=facts.get("unobserved") or facts.get("callback_error") or "no_visible_log",
                    native_prefix=bool(actual and raw.startswith(actual)))
    try:
        status = compare_log(cid, spec, facts, raw, actual)
    except (ValueError, IndexError, KeyError):
        status = DIFF
    return dict(outcome=status, raw_equal=raw == actual, scope=spec["mode"])
