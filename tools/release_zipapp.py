"""Bind measured and distributed zipapps to a documentation-only difference."""
from io import BytesIO
import re
from zipfile import ZipFile

from export_regression import digest, require, zip_files
from file_set_manifest import collision_key, safe_relative

R06_COMMIT = "7b0c1cd9b1f590838a9a7113e704cbfe0a2ad99b"
R06_FORMAL_COUNT = 4423
ALLOWED = frozenset({"README_ja.md", "COMPATIBILITY_ja.md"})
MEMBER = "zipapp-comparison.json"
SCHEMA = "pyemuera.zipapp-members.v1"
ROLES = ("measurement", "distribution")
METADATA = ("date_time", "compress_type", "flag_bits", "create_system", "create_version",
            "extract_version", "internal_attr", "external_attr", "extra", "comment")


def validate_evidence(evidence, identity, *, require_difference=False):
    require(set(evidence) == {"schema", *ROLES, "changed_members"} and evidence["schema"] == SCHEMA,
            "Unexpected zipapp comparison receipt")
    members = {}
    for role in ROLES:
        item = evidence[role]
        pins = item["members"]
        require(set(item) == {"pyz_sha256", "members"} and item["pyz_sha256"] == identity[role]["pyz_sha256"]
                and re.fullmatch(r"[0-9a-f]{64}", item["pyz_sha256"]) and isinstance(pins, dict) and pins,
                "Zipapp comparison has a different " + role + " SHA-256")
        names = {collision_key(safe_relative(name)) for name in pins}
        require(len(names) == len(pins) and all(re.fullmatch(r"[0-9a-f]{64}", pin) for pin in pins.values()),
                "Invalid zipapp member inventory")
        members[role] = pins
    a, b = (members[role] for role in ROLES)
    require(a.keys() == b.keys(), "Measured and distributed zipapp member sets differ")
    changed = sorted(name for name, pin in a.items() if pin != b[name])
    require(evidence["changed_members"] == changed, "Zipapp difference list differs from its member inventories")
    same = identity["measurement"]["pyz_sha256"] == identity["distribution"]["pyz_sha256"]
    require(not same or not changed, "Identical zipapp SHA-256 has different members")
    require((same and not require_difference) or (not same and set(changed) == ALLOWED),
            "Zipapp difference must be limited to README_ja.md and COMPATIBILITY_ja.md")
    return evidence


def compare_zipapps(measured, distributed, *, require_difference=False):
    result = {"schema": SCHEMA}
    layouts = []
    for role, raw in zip(ROLES, (measured, distributed), strict=True):
        with ZipFile(BytesIO(raw)) as archive:
            files = zip_files(archive)
            require(len(files) == len(archive.infolist()), "Directory entry in zipapp")
            layouts.append((archive.comment, [(name, tuple(getattr(info, key) for key in METADATA))
                                              for name, info in files.items()]))
            result[role] = {"pyz_sha256": digest(raw),
                            "members": {name: digest(archive.read(info)) for name, info in files.items()}}
    require(layouts[0] == layouts[1], "Measured and distributed zipapp metadata or member order differs")
    left, right = (result[role]["members"] for role in ROLES)
    result["changed_members"] = sorted(name for name, pin in left.items() if pin != right.get(name))
    return validate_evidence(result, result, require_difference=require_difference)


def bind_source_members(evidence, source_layouts):
    """Match every zipapp member to its bytes in the corresponding product source."""
    for role in ROLES:
        layout = source_layouts[role]
        pins = evidence[role]
        require(layout["PyEmuera.pyz"] == pins["pyz_sha256"], "Source has a different " + role + " zipapp")
        for name, sha in pins["members"].items():
            path = "tools/zipapp_inputs/__main__.py" if name == "__main__.py" else name
            require(layout.get(path) == sha, f"Zipapp member differs from {role} source: {name}")
