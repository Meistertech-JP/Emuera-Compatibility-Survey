"""Validate newly registered cases, runs, observations and comparisons."""
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath

RECORDS = "compatibility/records.jsonl"
CHANNELS = {
    "stdout", "stderr", "display_history", "html_readback", "outputlog",
    "state", "debugger", "gui", "pixels", "input_wait", "diagnostic", "save_file",
}
FIXTURE_ROLES = {"erb", "erh", "csv", "config", "input", "initial_save", "fixture"}
KINDS = ("artifact", "case", "run", "observation", "comparison", "scope_correction")
FIELDS = {
    "artifact": {"path", "bytes", "sha256", "role", "condition_id", "provenance"},
    "case": {"targets", "requirement_ids", "condition_id", "purpose", "expected_channels"},
    "run": {"case_id", "engine_sha256", "condition_id", "fixture", "evidence", "execution"},
    "observation": {"run_id", "channel", "status", "evidence", "scope"},
    "comparison": {"observations", "requirement_ids", "rule", "scope"},
    "scope_correction": {"case_id", "previous_sha256", "scope", "reason"},
}
OPTIONAL = {
    "case": {"related_case_id", "related_case_ids"},
    "run": {"archive_row", "repeat_of"},
    "observation": {"correction", "selector", "value"},
    "comparison": {"regression", "verdict"},
}


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        demand(key not in result, f"duplicate JSON field: {key}")
        result[key] = value
    return result


def no_constant(value):
    raise ValueError(f"invalid JSON value: {value}")


def json_rows(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line, object_pairs_hook=strict_object, parse_constant=no_constant)


def lookup(root, file, key):
    name = root / file
    rows = {}
    for row in json_rows(name):
        identity = key(row)
        demand(identity not in rows, f"{file}: duplicate identity {identity}")
        rows[identity] = row
    return rows


def sha_ok(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def text(value):
    return isinstance(value, str) and bool(value.strip())


def labels(value):
    return isinstance(value, dict) and set(value) == {"ja", "en"} and all(map(text, value.values()))


def distinct(values):
    return isinstance(values, list) and all(map(text, values)) and len(values) == len(set(values))


def historical_cases(case):
    """Read the historical case IDs attached to a registered condition."""
    if "related_case_ids" in case:
        return case["related_case_ids"]
    if "related_case_id" in case:
        return [case["related_case_id"]]
    return []


def stable(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def verify_artifact(root, entry):
    path = entry["path"]
    demand(isinstance(path, str) and "\\" not in path and ":" not in path, f"unsafe artifact path: {path}")
    parts = PurePosixPath(path)
    demand(parts.as_posix() == path and len(parts.parts) > 1 and parts.parts[0] == "evidence"
           and ".." not in parts.parts, f"unsafe artifact path: {path}")
    local = root
    for part in parts.parts:
        local /= part
        demand(not local.is_symlink() and not getattr(local, "is_junction", lambda: False)(),
               f"indirect artifact path: {path}")
    demand(local.resolve().is_relative_to(root) and local.is_file(), f"missing artifact: {path}")
    raw = local.read_bytes()
    demand(type(entry["bytes"]) is int and len(raw) == entry["bytes"] and sha_ok(entry["sha256"])
           and hashlib.sha256(raw).hexdigest() == entry["sha256"], f"artifact identity mismatch: {path}")
    demand(all(text(entry[key]) for key in ("role", "condition_id", "provenance")), f"artifact metadata: {path}")
    return raw


def selected_value(raw, selector):
    demand(isinstance(selector, dict) and set(selector) <= {"encoding", "pointer", "line"},
           "invalid observation selector")
    encoding = selector.get("encoding", "utf-8")
    demand(encoding in ("utf-8", "utf-8-sig", "utf-16", "utf-16-le", "cp932", "ascii"),
           "unsupported observation encoding")
    demand(not ("pointer" in selector and "line" in selector), "ambiguous observation selector")
    value = raw.decode(encoding)
    if "pointer" in selector:
        pointer = selector["pointer"]
        demand(isinstance(pointer, str) and (not pointer or pointer.startswith("/"))
               and not re.search(r"~(?![01])", pointer),
               "invalid JSON pointer")
        value = json.loads(value, object_pairs_hook=strict_object, parse_constant=no_constant)
        tokens = pointer[1:].split("/") if pointer else ()
        for part in tokens:
            token = part.replace("~1", "/").replace("~0", "~")
            if isinstance(value, list):
                demand(re.fullmatch(r"0|[1-9][0-9]*", token), "invalid JSON array index")
                index = int(token)
                demand(index < len(value), "JSON array index outside capture")
                value = value[index]
            else:
                demand(isinstance(value, dict) and token in value, "JSON pointer does not resolve in capture")
                value = value[token]
    if "line" in selector:
        number = selector["line"]
        demand(type(number) is int and number > 0, "invalid observation line number")
        lines = value.splitlines(keepends=True)
        demand(number <= len(lines), "observation line outside capture")
        value = lines[number - 1]
    return value


def archival_binding(run, source, artifacts):
    """Bind a replay to the same explicitly identified files in a retained run row."""
    demand(run["case_id"] == source["case_id"] and bool(source["engine_sha256"]),
           f"{run['id']}: archived record belongs to a different case or unknown build")
    keys = {(item["path"], item.get("sha256")): item["role"] for item in source["pointers"]}
    source_inputs = {
        (path, digest) for path, digest in keys
        if PurePosixPath(path).suffix.lower() in {".erb", ".erh", ".csv", ".config"}
    }
    fixture = {(artifacts[aid]["path"], artifacts[aid]["sha256"]) for aid in run["fixture"]}
    demand(source_inputs and source_inputs <= fixture <= keys.keys(),
           f"{run['id']}: archived fixture binding absent or different")
    if "archive_row" in run:
        demand(run["engine_sha256"] == source["engine_sha256"], f"{run['id']}: archived build mismatch")
        for aid in run["evidence"]:
            asset = artifacts[aid]
            key = (asset["path"], asset["sha256"])
            role = keys.get(key, "").split(".")[-1]
            channel = {"history": "display_history", "log": "outputlog"}.get(role, role)
            demand(key not in fixture and channel == asset["role"] and channel in CHANNELS,
                   f"{run['id']}: unbound archived channel or output")


class Records:
    def __init__(self, root):
        root = Path(root).resolve()
        groups = {kind: {} for kind in KINDS}
        self.artifacts = groups["artifact"]
        self.cases = groups["case"]
        self.runs = groups["run"]
        self.observations = groups["observation"]
        self.comparisons = groups["comparison"]
        self.scope_corrections = {}
        identities = set()
        for row in json_rows(root / RECORDS):
            kind, identity = row["kind"], row["id"]
            demand(kind in groups and text(identity) and identity not in identities, f"duplicate or unknown record: {identity}")
            fields = row.keys() - {"kind", "id"}
            demand(FIELDS[kind] <= fields <= FIELDS[kind] | OPTIONAL.get(kind, set()), f"{identity}: unexpected fields")
            identities.add(identity)
            groups[kind][identity] = row
        self.by_case = defaultdict(lambda: {"runs": [], "observations": [], "comparisons": []})
        self.engines = {}
        if not identities:
            return
        targets = lookup(root, "cases/targets.jsonl", lambda r: (r["k"], r["n"]))
        requirements = lookup(root, "cases/requirements.jsonl", lambda r: r["requirement"]["i"])
        baseline = lookup(root, "cases/cases.jsonl", lambda r: r["case_id"])
        if groups["scope_correction"]:
            archived = json.loads((root / "results/related-case-observations.json").read_bytes())
            for correction in groups["scope_correction"].values():
                cid = correction["case_id"]
                demand(cid in archived and cid not in self.scope_corrections, f"{cid}: missing or multiple prior scopes")
                original = {lang: archived[cid][lang] for lang in ("ja", "en")}
                demand(hashlib.sha256(stable(original).encode("utf-8")).hexdigest() == correction["previous_sha256"],
                       f"{cid}: wrong prior scope digest")
                demand(labels(correction["scope"]) and labels(correction["reason"]), f"{cid}: invalid scope correction")
                self.scope_corrections[cid] = correction
        archive = {}
        archive_uses = defaultdict(set)
        if any("archive_row" in r or "repeat_of" in r for r in self.runs.values()):
            archive = lookup(root, "compatibility/runs.jsonl", lambda r: r["row_id"])
            for source in archive.values():
                for pointer in source["pointers"]:
                    archive_uses[pointer["path"]].add(source["case_id"])
        engine_doc = json.loads((root / "compatibility/engines.json").read_bytes())
        for engine in engine_doc["engines"]:
            for build in engine["builds"]:
                digest = build["sha256"]
                demand(sha_ok(digest) and digest not in self.engines, f"invalid or duplicate engine digest: {digest}")
                self.engines[digest] = engine["engine"]
        for cid, case in self.cases.items():
            demand(cid not in baseline, f"duplicate case: {cid}")
            typed = [tuple(target) for target in case["targets"]]
            demand(typed and len(typed) == len(set(typed)) and all(t in targets for t in typed), f"{cid}: unknown case target")
            req = case["requirement_ids"]
            demand(distinct(req) and req and all(r in requirements and tuple(requirements[r]["target"]) in typed
                                               for r in req), f"{cid}: unknown or unrelated requirement")
            channels = case["expected_channels"]
            demand(distinct(channels) and channels and set(channels) <= CHANNELS and labels(case["purpose"])
                   and text(case["condition_id"]), f"{cid}: invalid case condition")
            parents = historical_cases(case)
            demand(not ("related_case_id" in case and "related_case_ids" in case),
                   f"{cid}: use one form of historical case links")
            demand(distinct(parents) and ("related_case_ids" not in case or parents)
                   and all(parent in baseline for parent in parents), f"{cid}: invalid historical case links")
        raw = {aid: verify_artifact(root, artifact) for aid, artifact in self.artifacts.items()}
        path_roles = {}
        for artifact in self.artifacts.values():
            path = artifact["path"]
            role = artifact["role"]
            demand(path_roles.setdefault(path, role) == role, f"conflicting channel or fixture roles for {path}")
        executions = set()
        capture_owners = {}
        archived_rows = set()
        conditions = {}
        for rid, run in self.runs.items():
            cid, condition = run["case_id"], run["condition_id"]
            demand(cid in self.cases or cid in baseline, f"{rid}: unknown case: {cid}")
            demand(run["engine_sha256"] in self.engines, f"{rid}: unknown engine")
            demand(text(condition) and (cid not in self.cases or self.cases[cid]["condition_id"] == condition),
                   f"{rid}: invalid case condition")
            self.verify_assignments(rid, condition, run["fixture"], run["evidence"])
            demand(all(self.artifacts[aid]["role"] in FIXTURE_ROLES for aid in run["fixture"])
                   and not (set(run["fixture"]) & set(run["evidence"])),
                   f"{rid}: invalid fixture roles")
            binding = (cid, frozenset(run["fixture"]))
            demand(conditions.setdefault(condition, binding) == binding, f"{rid}: different fixture or case for condition")
            execution = run["execution"]
            if cid in baseline:
                refs = [run[key] for key in ("archive_row", "repeat_of") if key in run]
                demand(len(refs) == 1 and refs[0] in archive, f"{rid}: missing or unknown archived condition")
                source = archive[refs[0]]
                archival_binding(run, source, self.artifacts)
                if "archive_row" in run:
                    demand(execution == {} and refs[0] not in archived_rows, f"{rid}: duplicate or rewritten archived execution")
                    archived_rows.add(refs[0])
                    execution = dict(environment="recorded archive", outcome=source["recorded_as"], record_id=refs[0])
                    run["execution"] = execution
            else:
                demand(not ({"archive_row", "repeat_of"} & run.keys()), f"{rid}: archival condition requires a historical case")
            for aid in run["evidence"]:
                path = self.artifacts[aid]["path"]
                demand(capture_owners.setdefault(path, rid) == rid, f"{rid}: capture already assigned to another execution")
            demand(isinstance(execution, dict) and set(execution) >= {"environment", "outcome", "record_id"}
                   and all(text(execution[k]) for k in ("environment", "outcome", "record_id")), f"{rid}: invalid execution")
            identity = (cid, condition, run["engine_sha256"], execution["record_id"])
            demand(identity not in executions, f"{rid}: duplicate execution")
            executions.add(identity)
            self.by_case[cid]["runs"].append(run)
        for oid, obs in self.observations.items():
            demand(obs["run_id"] in self.runs, f"{oid}: unknown run")
            run = self.runs[obs["run_id"]]
            demand(obs["channel"] in CHANNELS and labels(obs["scope"]), f"{oid}: invalid observation channel or scope")
            demand(obs["status"] in ("observed", "unobserved", "unreachable"), f"{oid}: invalid observation status")
            expected = self.cases.get(run["case_id"], {}).get("expected_channels")
            demand(expected is None or obs["channel"] in expected, f"{oid}: channel outside case intent")
            demand(distinct(obs["evidence"]) and set(obs["evidence"]) <= set(run["evidence"]), f"{oid}: evidence outside run")
            if obs["status"] == "observed":
                primary = [aid for aid in obs["evidence"] if self.artifacts[aid]["role"] == obs["channel"]]
                demand(len(primary) == 1, f"{oid}: expected exactly one capture of the declared channel")
                actual = selected_value(raw[primary[0]], obs.get("selector", {}))
                if "archive_row" in run and len(archive_uses[self.artifacts[primary[0]]["path"]]) > 1:
                    source = archive[run["archive_row"]]
                    markers = source["details"].get("markers", [])
                    demand(isinstance(actual, str) and bool(actual.splitlines())
                           and all(marker in markers for marker in actual.splitlines()),
                           f"{oid}: selected output is outside the archived case markers")
                if "value" in obs:
                    demand(stable(actual) == stable(obs["value"]), f"{oid}: value differs from the selected capture")
                obs["value"] = actual
            else:
                demand(obs.get("value") is None, f"{oid}: unobserved value must be null")
                obs["value"] = None
            demand("correction" not in obs or labels(obs["correction"]), f"{oid}: correction reason must be bilingual")
            self.by_case[run["case_id"]]["observations"].append(obs)
        for mid, comparison in self.comparisons.items():
            refs = comparison["observations"]
            demand(distinct(refs) and len(refs) == 2 and all(x in self.observations for x in refs), f"{mid}: invalid comparison targets")
            left, right = (self.observations[ref] for ref in refs)
            a, b = (self.runs[o["run_id"]] for o in (left, right))
            cid = a["case_id"]
            demand(a["id"] != b["id"] and cid == b["case_id"] and a["condition_id"] == b["condition_id"]
                   and left["channel"] == right["channel"], f"{mid}: incompatible case, condition or channel")
            demand(set(a["fixture"]) == set(b["fixture"]), f"{mid}: different fixture assignments")
            typed = (self.cases[cid]["targets"] if cid in self.cases else
                     [[t["kind"], t["name"]] for t in baseline[cid]["targets"]])
            req = comparison["requirement_ids"]
            demand(distinct(req) and all(r in requirements and requirements[r]["target"] in typed for r in req),
                   f"{mid}: unknown or unrelated requirement")
            if cid in self.cases:
                declared = self.cases[cid]["requirement_ids"]
            else:
                declared = [key for key, item in requirements.items()
                            if cid in item["requirement"].get("caseLinks", {}).values()
                            or any(x["case"] == cid for x in item["requirement"].get("roles", []))]
            demand(set(req) <= set(declared), f"{mid}: requirement is not bound to this case condition")
            demand(labels(comparison["scope"]) and comparison["rule"] == "exact", f"{mid}: invalid comparison rule or scope")
            verdict = "insufficient"
            if left["status"] == right["status"] == "observed":
                verdict = "matched" if stable(left["value"]) == stable(right["value"]) else "different"
            if "verdict" in comparison:
                demand(comparison["verdict"] == verdict, f"{mid}: verdict does not follow from observations")
            comparison["verdict"] = verdict
            if "regression" in comparison:
                regression = comparison["regression"]
                demand(req and isinstance(regression, dict) and set(regression) == {"expected_observation_id"}
                       and regression["expected_observation_id"] in refs and verdict != "insufficient",
                       f"{mid}: invalid regression expectation")
            self.by_case[cid]["comparisons"].append(comparison)

    def verify_assignments(self, identity, condition, fixture, evidence):
        demand(bool(fixture), f"{identity}: fixture is missing")
        for group in (fixture, evidence):
            demand(distinct(group) and all(a in self.artifacts and
                   self.artifacts[a]["condition_id"] == condition for a in group),
                   f"{identity}: missing, duplicate or different-condition artifact")

    def presentation(self):
        result = {}
        for cid in sorted(self.cases.keys() | self.by_case.keys()):
            group = self.by_case[cid]
            artifacts = {aid: self.artifacts[aid] for run in group["runs"]
                         for aid in run["fixture"] + run["evidence"]}
            result[cid] = {
                "case": self.cases.get(cid),
                "related_case_ids": historical_cases(self.cases.get(cid, {})),
                "runs": [{**run, "engine": self.engines[run["engine_sha256"]]} for run in group["runs"]],
                "observations": group["observations"], "comparisons": group["comparisons"],
                "artifacts": artifacts,
            }
        return result


def load(root):
    return Records(root)
