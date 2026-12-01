"""Resolve public execution-route links from the route index."""
from functools import cache
import hashlib
import json
from pathlib import PurePosixPath
import re


ROUTE_INDEX = "evidence/execution-routes-521/index.json"
RELATED_SCOPES = "results/related-case-observations.json"
ROUTE_SOURCE = "portable_execution_route"
SAVED_BOUNDARY_PREVIEW = "保存された観測境界の抜粋 / Recorded observation boundary excerpt"


def _pointer_tokens(pointer):
    if not isinstance(pointer, str) or not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
        raise ValueError(f"Invalid JSON pointer: {pointer!r}")
    return [token.replace("~1", "/").replace("~0", "~") for token in pointer[1:].split("/")]


def _pointer_record(document, tokens):
    for token in tokens:
        if isinstance(document, list) and re.fullmatch(r"0|[1-9][0-9]*", token):
            document = document[int(token)]
        elif isinstance(document, dict):
            document = document[token]
        else:
            raise ValueError("Invalid JSON pointer segment")
    if not isinstance(document, dict):
        raise ValueError("JSON pointer does not select a record")
    return document


def execution_route_links(root):
    root = root.resolve()

    @cache
    def source(path):
        relative = PurePosixPath(path)
        if (path != relative.as_posix() or relative.is_absolute() or ".." in relative.parts
                or "\\" in path or ":" in path
                or not (path.startswith("evidence/") or path in (RELATED_SCOPES, "results/survey.json"))):
            raise ValueError(f"Invalid execution-route path: {path}")
        candidate = (root / relative).resolve()
        area = "evidence" if path.startswith("evidence/") else "results"
        if not candidate.is_relative_to(root / area):
            raise ValueError(f"Invalid execution-route path: {path}")
        raw = candidate.read_bytes()
        return raw, hashlib.sha256(raw).hexdigest()

    def check_digest(path, expected):
        if source(path)[1] != expected:
            raise ValueError(f"Changed execution-route source: {path}")

    @cache
    def document(path):
        return json.loads(source(path)[0])

    book = document(ROUTE_INDEX)
    route_digest = source(ROUTE_INDEX)[1]
    if book["schema"] != 1:
        raise ValueError(f"Unsupported execution-route schema: {book['schema']}")

    links = {}
    for case_id, row in book["cases"].items():
        refs = {}
        input_refs = row["input"]["refs"] if row["input"] is not None else []
        output_refs = row["output"]["refs"] if row["output"] is not None else []
        for ref in (*input_refs, *output_refs, *row["later"]):
            path, pointer, digest = ref["path"], ref["pointer"], ref["sha256"]
            try:
                check_digest(path, digest)
                tokens = _pointer_tokens(pointer)
                doc = document(path)
                record = _pointer_record(doc, tokens)
                if path == RELATED_SCOPES:
                    if (len(tokens) != 3 or tokens[:2] != [case_id, "scope_records"]
                            or not isinstance(doc[case_id]["scope_records"], list)):
                        raise ValueError("Pointer does not select a scope record for this case")
                    check_digest(record["path"], record["sha256"])
            except (IndexError, KeyError, OSError, TypeError, ValueError) as exc:
                raise ValueError(f"{case_id}: invalid execution-route reference {path}#{pointer}: {exc}") from exc
            refs[path, pointer] = {"path": path, "sha256": digest, "case_pointer": pointer}

        replay = row.get("replay")
        procedure = book["procedures"][replay] if replay else {}
        guide = procedure.get("documentation", "evidence/execution-routes-521/README.md")
        token = case_id.replace("~", "~0").replace("/", "~1")
        links[case_id] = {
            "path": ROUTE_INDEX, "record_path": ROUTE_INDEX, "sha256": route_digest,
            "record_pointer": f"/cases/{token}", "collection": "execution-routes-521",
            "source": ROUTE_SOURCE, "availability": "public_derived",
            "role": "ケース別の照合・再実行手順 / Case verification and replay instructions",
            "verification_path_ja": procedure.get("documentation_ja", guide),
            "verification_path_en": guide, "route_sources": list(refs.values()),
        }
    return links
