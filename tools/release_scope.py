"""Validate and select the alternate Tk observations stored in a release receipt."""
from collections import Counter
from io import BytesIO
import re
from zipfile import ZipFile

from export_regression import checked, digest, document, require, rows, zip_files

NATIVE = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"
TK_PIN = "fc2d4e832dcc144567f95f34de6f7c82db3b4d686cb6d3e17e5ea9054b61d3c8"
TK_ROUTES = {"tk_display_input": 107, "tk_pointer": 4, "tk_debug": 3}
HELD = frozenset({
    "ACTIVE_ONEINPUTS_COLD_G_FIRST_20261116", "ACTIVE_ONEINPUTS_COLD_T_FIRST_20261116",
    "KEY_RUNTIME10_WARM_GETKEYTRIGGERED_EXPRESSION", "KEY_RUNTIME10_WARM_GETKEY_EXPRESSION",
})
ORDER = ("different_scoped", "unobserved", "environment_difference", "matched_scoped")
WIN_VIEW, WIN_KEY, LINUX = "windows_private_desktop", "windows_replayed_key_state", "linux_xvfb_xtest"


def tk_roster(raw):
    lines = [line for line in raw.splitlines() if document(line)["route"] in TK_ROUTES]
    selected = b"\n".join(lines) + b"\n"
    checked(selected, TK_PIN, "Tk roster")
    result = rows(selected, "id", "Tk roster")
    require(HELD <= result.keys() and Counter(row["route"] for row in result.values()) == TK_ROUTES,
            "Unexpected Tk roster")
    return result


def native_bytes(read_survey, locator):
    archive, marker, member = locator.partition("#")
    raw = read_survey(archive)
    if not marker:
        return raw
    with ZipFile(BytesIO(raw)) as zipped:
        return zipped.read(zip_files(zipped)[member])


def validate_batch(raw, summary, plan, plan_sha, engine, host, interpreter, label):
    indexed = rows(raw, "id", "Tk batch")
    tally = Counter(row["outcome"] for row in indexed.values())
    require(indexed and indexed.keys() <= plan.keys()
            and summary["engine_sha256"] == engine and summary["native_sha256"] == NATIVE
            and summary["implementation"] == interpreter
            and summary["os"] == ("win32" if host == "windows" else "linux")
            and summary["followups_sha256"] == plan_sha and summary["cases_sha256"] == digest(raw)
            and summary["cases"] == summary["ids"] == len(indexed) and tally == summary["outcomes"],
            "Different Tk identity, hashes or totals: " + label)
    runs = set()
    for cid, row in indexed.items():
        checks = row["checks"]
        require(row["route"] == plan[cid]["route"]
                and [item["condition_key"] for item in checks] == plan[cid]["terminal_keys"]
                and checks and {item["outcome"] for item in checks} <= set(ORDER)
                and row["outcome"] == next(o for o in ORDER if any(c["outcome"] == o for c in checks)),
                "Different Tk route, conditions or outcome: " + cid)
        for item in checks:
            require(re.fullmatch(r"[0-9a-f]{16}", item["run"]) is not None
                    and re.fullmatch(r"[0-9a-f]{64}", item["native_log_sha256"]) is not None
                    and (item["log_sha256"] is None or re.fullmatch(r"[0-9a-f]{64}", item["log_sha256"]))
                    and (item["outcome"] != "unobserved" or item.get("reason")),
                    "Invalid Tk comparison check: " + cid)
            runs.add(item["run"])
    require(summary["runs"] == len(runs)
            and summary["conditions"] == sum(len(row["checks"]) for row in indexed.values())
            and summary["alerts"] == [r["id"] for r in indexed.values()
                                       if r["outcome"] in ("different_scoped", "unobserved")]
            and {route: Counter(r["outcome"] for r in indexed.values() if r["route"] == route)
                 for route in TK_ROUTES} == summary["routes"], "Different Tk summary detail: " + label)
    return indexed


def select_batches(batches, roster, host):
    """Return one selected batch per ID and keep all attempted routes in the caller."""
    expected = {WIN_VIEW, WIN_KEY} if host == "windows" else {LINUX}
    require(batches.keys() == expected, "Missing or unexpected Tk input route")
    if host == "linux":
        require(batches[LINUX].keys() == roster.keys(), "Linux Tk roster is incomplete")
        return dict.fromkeys(roster, LINUX)
    view, key = batches[WIN_VIEW], batches[WIN_KEY]
    require(key.keys() == HELD and view.keys() <= roster.keys() and roster.keys() - HELD <= view.keys(),
            "Windows Tk ordinary or special-route roster is incomplete")
    for cid in view.keys() & HELD:
        require(view[cid]["outcome"] == "unobserved"
                and all(item["reason"] == "held_key_requires_windows_input" for item in view[cid]["checks"]),
                "Overlapping Windows input result cannot be replaced: " + cid)
    return {cid: WIN_KEY if cid in HELD else WIN_VIEW for cid in roster}


def input_witness(method, cid, row, facts, canonical_worker):
    if cid not in HELD or row["outcome"] == "unobserved":
        return None
    expected_mode = "held" if cid.startswith("KEY_") else "cold"
    for item in row["checks"]:
        require(item.get("scope") == expected_mode, "Wrong held-key comparison scope: " + cid)
    if method == WIN_KEY:
        key_source = "replayed_shift_a_state_not_physical"
        require(all(facts.get(item["run"], {}).get("key_source") == key_source for item in row["checks"]),
                "Missing or wrong Windows key-state readback: " + cid)
        return key_source
    require(method == LINUX, "Unexpected held-key input route: " + cid)
    for item in row["checks"]:
        witness = facts.get(item["run"])
        require(witness.get("key_source") == "owned_xvfb_xtest" if witness is not None else canonical_worker,
                "Missing or wrong Linux XTest evidence: " + cid)
    return "owned_xvfb_xtest"
