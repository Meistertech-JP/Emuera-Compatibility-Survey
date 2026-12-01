"""Canonical case records and lossless adapters for the existing offline reader."""
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from current_case_routes import RELATED_SCOPES, ROUTE_SOURCE, SAVED_BOUNDARY_PREVIEW, execution_route_links


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def read_rows(path):
    with path.open(encoding="utf8") as stream:
        for number, line in enumerate(stream, 1):
            try:
                yield json.loads(line)
            except ValueError as exc:
                raise ValueError(f"{path}:{number}") from exc


def write_rows(path, rows):
    with path.open("x", encoding="utf8", newline="\n") as stream:
        for row in rows:
            stream.write(encode(row) + "\n")


def unique(items, key):
    result = {}
    for row in items:
        value = key(row)
        if value in result:
            raise ValueError(f"duplicate identity: {value}")
        result[value] = row
    return result


def read(root, path):
    return json.loads((root / path).read_bytes())


def asset_refs(groups, convert):
    return {role: [convert(value) for value in values] for role, values in groups.items()}


class EvidenceRecords:
    """Reuse exact fields in checked public records without copying transcripts."""
    def __init__(self, root):
        self.root = root.resolve()
        self.document = lru_cache(maxsize=128)(self._document)

    def _document(self, path, digest):
        source = (self.root / path).resolve()
        if not source.is_relative_to(self.root / "evidence"):
            raise ValueError(f"Invalid public evidence path: {path}")
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Changed evidence: {path}")
        return json.loads(data)

    def record(self, link):
        node = self.document(link["record_path"], link["sha256"])
        for token in link["record_pointer"][1:].split("/"):
            token = token.replace("~1", "/").replace("~0", "~")
            node = node[int(token)] if isinstance(node, list) else node[token]
        return node

    def compact(self, link):
        pointer = link.get("record_pointer", "")
        if (link.get("record_path") != link.get("path") or not pointer.startswith("/")
                or not link.get("path", "").startswith("evidence/")
                or not link["path"].endswith(".json") or not link.get("sha256")):
            return link
        if not ("preview" in link or "observation_files" in link):
            return link
        record = self.record(link)
        if not isinstance(record, dict):
            return link
        result = dict(link)
        for field, source_key in (("preview", "preview"), ("observation_files", "files")):
            if field in link and source_key in record and link[field] == record[source_key]:
                result[field] = {"$field": source_key}
        return result

    def expand(self, link):
        for key, value in list(link.items()):
            if isinstance(value, dict) and set(value) == {"$field"}:
                link[key] = self.record(link)[value["$field"]]
        return link


REQUIREMENT_FIELDS = {
    "t": "verification_requirement", "status": "text_status", "ja": "ja",
    "plain": "plain_ja", "hash": "original_text_sha256",
    "derivedHash": "derived_text_sha256", "roles": "case_roles",
}


def migrate(root, data, dest, codecs):
    """One-time import. The destination must be empty of catalog data files."""
    dest.mkdir(exist_ok=True)
    ids = [f"A{i:05d}" for i in range(len(data['rawAssets']))]
    def artifacts():
        for aid, asset in zip(ids, data["rawAssets"]):
            row = {"id": aid, **asset}
            if row["path"] in codecs:
                row["preview"] = {"decode": codecs[row["path"]]}
            yield row
    write_rows(dest / "artifacts.jsonl", artifacts())
    records = EvidenceRecords(root)
    def cases():
        for case in data["scenarios"]:
            evidence = dict(case["rawEvidence"])
            for key in ("inputs", "outputs"):
                evidence[key] = asset_refs(evidence[key], ids.__getitem__)
            evidence["supplemental_links"] = [records.compact(link) for link in evidence["supplemental_links"]]
            yield {"case_id": case["i"], "historical_verdict": case["v"], "targets": case["t"], "evidence": evidence}
    write_rows(dest / "cases.jsonl", cases())
    targets = []
    requirements = []
    for original in data["targets"]:
        row = dict(original)
        # Reference text and classifications use the established editorial files.
        for field in ("ref", "g", "sg"):
            del row[field]
        for req in row.pop("r"):
            req = {field: value for field, value in req.items() if field not in REQUIREMENT_FIELDS}
            requirements.append({"target": [row["k"], row["n"]], "requirement": req})
        targets.append(row)
    write_rows(dest / "targets.jsonl", targets)
    write_rows(dest / "requirements.jsonl", requirements)
    # Keep original reference resources in place. Only materialized views without
    # a lossless single-source equivalent require rows in the projection store.
    sources = {
        "referenceSources": ("reference/sources.json", None),
        "glossary": ("reference/glossary.json", None),
        "genres": ("reference/genres.json", "genres"),
        "relatedCaseObservations": (RELATED_SCOPES, None),
        "grammar": ("results/survey.json", "grammar_cases"),
        "supplemental": ("results/survey.json", "supplemental_items"),
        "supplementalModes": ("results/survey.json", "supplemental_modes"),
    }
    layout = {}
    def projections():
        for section, value in data.items():
            if section in ("targets", "scenarios", "rawAssets"):
                layout[section] = {"table": section}
            elif section in sources:
                path, field = sources[section]
                raw = read(root, path)
                if value != (raw if field is None else raw[field]):
                    raise ValueError(path)
                layout[section] = {"path": path, "field": field}
            else:
                layout[section] = {"mapping": isinstance(value, dict)}
                pairs = value.items() if isinstance(value, dict) else enumerate(value)
                for key, item in pairs:
                    # Split named sub-collections too, keeping every observation
                    # individually accessible and original ordering reproducible.
                    if isinstance(value, dict) and isinstance(item, (list, dict)):
                        kind = "map" if isinstance(item, dict) else "list"
                        yield [section, key, kind, None]
                        for idx, child in (item.items() if kind == "map" else enumerate(item)):
                            yield [section, key, idx, child]
                    else:
                        yield [section, key, None, item]
    write_rows(dest / "reader-projections.jsonl", projections())
    (dest / "reader-layout.json").write_bytes((encode(layout) + "\n").encode("utf8"))


def load(root):
    base = root / "cases"
    layout = read(base, "reader-layout.json")
    assets = unique(read_rows(base / "artifacts.jsonl"), lambda a: a["id"])
    for asset in assets.values():
        preview = asset.get("preview")
        if isinstance(preview, dict):
            path = (root / asset["path"]).resolve()
            if not any(path.is_relative_to((root / area).resolve()) for area in ("evidence", "harness/fixtures")):
                raise ValueError(path)
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != asset["sha256"]:
                raise ValueError(f"Changed artifact: {asset['path']}")
            asset["preview"] = raw.decode(preview["decode"])
    positions = {aid: i for i, aid in enumerate(assets)}
    cases = unique(read_rows(base / "cases.jsonl"), lambda r: r["case_id"])
    route_links = execution_route_links(root)
    if not route_links.keys() <= cases.keys():
        raise ValueError("An execution route refers to an unknown historical case")
    scenarios = []
    records = EvidenceRecords(root)
    for cid, row in cases.items():
        evidence = row["evidence"]
        for group in ("inputs", "outputs"):
            evidence[group] = asset_refs(evidence[group], positions.__getitem__)
        links = []
        route = route_links.get(cid)
        for link in evidence["supplemental_links"]:
            if link.get("source") == ROUTE_SOURCE:
                if route is not None:
                    links.append(route)
                    route = None
            else:
                links.append(records.expand(link))
        if route is not None:
            links.append(route)
        evidence["supplemental_links"] = links
        scenarios.append({"i": cid, "v": row["historical_verdict"], "t": row["targets"], "rawEvidence": evidence})
    targets = unique(read_rows(base / "targets.jsonl"), lambda t: (t["k"], t["n"]))
    reqs = unique(read_rows(base / "requirements.jsonl"), lambda r: r["requirement"]["i"])
    translations = unique(read_rows(root / "reference/requirements_ja.jsonl"), lambda row: row["requirement_id"])
    def typed(row):
        return row["typed_key"]["kind"], row["typed_key"]["name"]
    descriptions = unique(read(root, "reference/entries.json")["entries"], typed)
    genres = unique(read(root, "reference/target-genres.json")["targets"], typed)
    memberships = defaultdict(list)
    for item in reqs.values():
        target = tuple(item["target"])
        if target not in targets:
            raise ValueError(target)
        req = item["requirement"]
        for linked_case in req["caseLinks"].values():
            if linked_case not in cases:
                raise ValueError(f"{req['i']}: unknown case {linked_case}")
        source = translations[req["i"]]
        if target != typed(source):
            raise ValueError(req["i"])
        fields = {k: source[v] for k, v in REQUIREMENT_FIELDS.items()}
        memberships[target].append({"i": req["i"], **fields, **req})
    for key, target in targets.items():
        case_ids, evidence = target.pop("c"), target.pop("ev")
        for linked_case in case_ids:
            if linked_case not in cases:
                raise ValueError(f"{key}: unknown case {linked_case}")
        genre = genres[key]
        target.update(g=genre["primary"], sg=genre["secondary"], c=case_ids, r=memberships[key],
                      ev=evidence, ref=descriptions[key])
    # The historical Rename CSV parser probe is supplementary to the 694 targets.
    auxiliary = {("parser_preprocessing", "_Rename.csv duplicate key last wins")}
    allowed = targets.keys() | auxiliary
    for row in scenarios:
        for target in row["t"]:
            if (target["kind"], target["name"]) not in allowed:
                raise ValueError(target)
    tables = {"targets": list(targets.values()), "scenarios": scenarios, "rawAssets": [{k: v for k, v in asset.items() if k != "id"} for asset in assets.values()]}
    result = {}
    for section, spec in layout.items():
        if "table" in spec:
            result[section] = tables[spec["table"]]
        elif "path" in spec:
            obj = read(root, spec["path"])
            result[section] = obj if spec["field"] is None else obj[spec["field"]]
        else:
            result[section] = {} if spec["mapping"] else []
    for section, key, index, value in read_rows(base / "reader-projections.jsonl"):
        group = result[section]
        if isinstance(group, list):
            if key != len(group):
                raise ValueError((section, key))
            group.append(value)
        elif key not in group:
            if index is None:
                group[key] = value
            elif index in ("map","list"):
                group[key] = {} if index == "map" else []
            else:
                raise ValueError((section, key, index))
        elif isinstance(group[key], list) and index == len(group[key]):
            group[key].append(value)
        elif isinstance(group[key], dict) and index not in group[key]:
            group[key][index] = value
        else:
            raise ValueError((section, key, index))
    from compatibility_records import load as load_registered
    registered = load_registered(root)
    related = result["relatedCaseObservations"]
    for case_id, correction in registered.scope_corrections.items():
        related[case_id] = {**related[case_id], **correction["scope"], "scope_correction": correction}
    # The same saved preview is rendered in both HTML readers. Keep its
    # recorded text and identify it as evidence alongside the current scope.
    for scenario in scenarios:
        if scenario["i"] in related:
            for link in scenario["rawEvidence"]["supplemental_links"]:
                if (link.get("source") in ("case_bound_observation_boundary", "case_bound_successor_boundary")
                        and link.get("preview")):
                    link["preview"] = f"{SAVED_BOUNDARY_PREVIEW}\n\n{link['preview']}"
    for case_id, case in registered.cases.items():
        case_targets = [{"kind": kind, "name": name} for kind, name in case["targets"]]
        scenarios.append({"i": case_id, "v": "", "t": case_targets, "rawEvidence": {
            "inputs": {"byte_match_only": [], "shared_inputs": [], "case_linked_evidence": []},
            "outputs": {}, "supplemental_links": [],
        }})
        for kind, name in case["targets"]:
            targets[(kind, name)]["c"].append(case_id)
    if registered.by_case or registered.cases:
        result["registeredCases"] = registered.presentation()
    boundaries = unique(read_rows(base / "c2-boundaries.jsonl"), lambda row: row["case_id"])
    if not boundaries.keys() <= cases.keys():
        raise ValueError("A stop-boundary decision refers to an unknown historical case")
    result["acceptedStopBoundaries"] = boundaries
    return result
