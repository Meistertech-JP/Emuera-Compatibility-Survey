"""Build or verify portable Survey history from the pinned product receipts."""
import argparse
from collections import Counter
from contextlib import closing
from functools import cache
from hashlib import sha256
from html import escape
from io import BytesIO
import json
import os
from pathlib import Path
import sqlite3
from urllib.parse import quote
from zipfile import BadZipFile, ZipFile

from export_regression import checked, checkout_reader, digest, document, encode, require, rows, zip_files
from file_set_manifest import safe_relative
from release_followup import INHERITED_ROSTERS
from release_scope import HELD, LINUX, input_witness, native_bytes, select_batches, tk_roster, validate_batch
from release_zipapp import (MEMBER as ZIPAPP_MEMBER, R06_COMMIT, R06_FORMAL_COUNT, bind_source_members,
                            compare_zipapps, validate_evidence)

INVENTORY_INDEX = "cases/regression-inventories/index.json"
OUTPUT = "compatibility/release-history.html"
SCHEMA = """
CREATE TABLE IF NOT EXISTS release_builds (
    source_sha256 TEXT PRIMARY KEY, version TEXT NOT NULL, product_commit TEXT NOT NULL,
    measured_pyz_sha256 TEXT NOT NULL, distribution_pyz_sha256 TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS release_regression (
    source_sha256 TEXT NOT NULL REFERENCES release_builds(source_sha256),
    platform TEXT NOT NULL, test_id TEXT NOT NULL, outcome TEXT NOT NULL, reason TEXT,
    PRIMARY KEY(source_sha256, platform, test_id)
);
CREATE INDEX IF NOT EXISTS release_regression_id ON release_regression(test_id);
CREATE TABLE IF NOT EXISTS release_main (
    source_sha256 TEXT NOT NULL REFERENCES release_builds(source_sha256),
    case_id TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(source_sha256, case_id)
);
CREATE INDEX IF NOT EXISTS release_main_id ON release_main(case_id);
CREATE VIEW IF NOT EXISTS release_publications AS
    SELECT version, source_sha256 AS evidence_source_sha256, measured_pyz_sha256,
           distribution_pyz_sha256 AS display_input_pyz_sha256,
           json_extract(payload, '$.publication.source_zip_sha256') AS source_sha256,
           json_extract(payload, '$.publication.pyz_sha256') AS pyz_sha256,
           json_extract(payload, '$.publication.commit') AS product_commit,
           json_extract(payload, '$.publication.survey_version') AS survey_version
    FROM release_builds WHERE json_extract(payload, '$.publication') IS NOT NULL;
"""


def _bound_inventory(read, index, role, version):
    source = role["source_zip_sha256"]
    engine = role["pyz_sha256"]
    entry = index["engines"][engine]
    entry = entry.get("previous_sources", {}).get(source, entry)
    inventory = document(checked(read("cases/regression-inventories/" + entry["inventory"]),
                                 entry["inventory_sha256"], entry["inventory"]))
    require(inventory["engine_sha256"] == engine and inventory["source_zip_sha256"] == source
            and inventory["version"] == version and len(inventory["test_ids"]) == entry["count"]
            and inventory["test_ids"] == sorted(set(inventory["test_ids"])), "Unbound release source")
    return inventory


def _readers(root, overlay):
    read = checkout_reader(Path(root).resolve())
    overlay_reader = checkout_reader(Path(overlay).resolve()) if overlay else None

    def registered(name):
        if overlay_reader:
            try:
                return overlay_reader(name)
            except FileNotFoundError:
                pass
        return read(name)
    return read, registered


def _zipapp_evidence(summary, member):
    ref = summary.get("zipapp_comparison")
    if ref is None:
        demand_same = summary["measurement"]["pyz_sha256"] == summary["distribution"]["pyz_sha256"]
        require(summary.get("review") != "review-06" and
                (not summary.get("distribution_documents_only") or demand_same),
                "Missing zipapp comparison for the registered distribution")
        return None
    candidate_same = (summary.get("review") in INHERITED_ROSTERS
                     and summary.get("same_pyz_bytes") is True
                     and summary["measurement"]["pyz_sha256"] == summary["distribution"]["pyz_sha256"]
                     and not summary.get("distribution_documents_only"))
    require((summary.get("distribution_documents_only") or candidate_same)
            and ref["member"] == ZIPAPP_MEMBER, "Unexpected zipapp comparison binding")
    raw = checked(member(ZIPAPP_MEMBER), ref["sha256"], ZIPAPP_MEMBER)
    return validate_evidence(document(raw), summary,
                             require_difference=summary.get("review") == "review-06")


def _validate_candidate_shape(summary, measured, distributed, formal_count):
    require(summary.get("review") in INHERITED_ROSTERS
            and summary.get("same_pyz_bytes") is True
            and not summary.get("distribution_documents_only")
            and measured["pyz_sha256"] == distributed["pyz_sha256"]
            and measured["source_zip_sha256"] == distributed["source_zip_sha256"]
            and measured.get("commit") == distributed.get("commit") == summary["product_commit"]
            and formal_count == INHERITED_ROSTERS[summary["review"]],
            "Candidate measured/distributed identity or formal roster differs")
    proof = summary.get("observation_inheritance")
    require(isinstance(proof, dict) and proof.get("review") == summary["review"]
            and proof.get("inherits_review") == "review-01"
            and proof.get("performance_oracle") is False,
            "Candidate lacks explicit inherited-observation provenance")


def _validate_candidate_formal_report(report, inventory, summary):
    require(report.get("test_ids") == inventory["test_ids"]
            and report.get("successful") is True
            and report.get("scope_manifest_sha256") == inventory["scope_manifest_sha256"]
            and report.get("release_320_additions_sha256") == inventory["release_320_additions_sha256"]
            and report.get("release_350_additions_sha256") == inventory["release_350_additions_sha256"]
            and report.get("release_additions_sha256") == inventory["release_additions_sha256"]
            and report.get("origin_binding") == {
                "redacted": True,
                "suffix": "PyEmuera.pyz/pyemuera/__init__.py",
                "import_member_sha256": summary["import_member_sha256"]}
            and "origin" not in report,
            "Candidate formal identity, scope, or redacted origin differs")


def _publication(read, index, source, summary, measured):
    # The observation rows keep their original key. A publication only
    # references those rows after a document-only rebuild.
    ref = index["publications"][source]
    pub = document(checked(read(ref["path"]), ref["sha256"], ref["path"]))
    target = {"3.5.0": ("review-06", "1.3.0"), "3.6.0": ("review-03", "1.4.0")}
    require(pub["schema"] == "pyemuera.publication.v1"
            and target.get(summary["version"]) == (summary["review"], pub["survey_version"])
            and pub["version"] == summary["version"] and pub["inherited_from"] == source
            and pub["history_sha256"] == index["release_histories"][source]["sha256"]
            and pub["formal_engine"] == summary["measurement"]["pyz_sha256"]
            and pub["display_input_engine"] == summary["distribution"]["pyz_sha256"],
            "Publication evidence refers to a different execution")
    final = _bound_inventory(read, index, pub, pub["version"])
    require(final["product_commit"] == pub["commit"] and final["test_ids"] == measured["test_ids"],
            "Public build has a different commit or regression roster")
    return pub


def load_history(root, overlay=None):
    """Read the same index/receipts for the registered view and an isolated preview."""
    read, registered = _readers(root, overlay)
    index = document(registered(INVENTORY_INDEX))
    publications = index.get("publications", {})
    require(publications.keys() <= index.get("release_histories", {}).keys(), "Unknown observation source")
    for source, ref in sorted(index.get("release_histories", {}).items()):
        summary = document(checked(registered(ref["path"]), ref["sha256"], ref["path"]))
        version = summary["version"]
        require(summary["schema"] == "pyemuera.release-history.v1"
                and summary["status"] in ("preview", "candidate", "release")
                and source == summary["distribution"]["source_zip_sha256"], "Unbound release history")
        if summary["status"] == "candidate":
            require(version == "3.6.0", "Unexpected candidate version")
        if summary["status"] == "preview" and overlay is None:
            raise ValueError("Preview registration requires an overlay")
        measured = _bound_inventory(registered, index, summary["measurement"], version)
        distributed = _bound_inventory(registered, index, summary["distribution"], version)
        tree_role = summary.get("product_tree_role", "distribution")
        require(tree_role in ("measurement", "distribution"), "Unknown product tree role")
        product = measured if tree_role == "measurement" else distributed
        require(product["product_commit"] == summary["product_commit"], "Unbound product commit")
        same = measured["engine_sha256"] == distributed["engine_sha256"]
        require(summary.get("same_pyz_bytes", same) == same, "Mislabelled measured and distributed zipapps")
        if summary.get("distribution_documents_only"):
            require(tree_role == "measurement", "Unbound document-only distribution")
            commit = summary["distribution"].get("commit")
            require(same or (commit and commit != summary["product_commit"]), "Missing distinct distribution commit")
            if commit:
                require(distributed["product_commit"] == commit, "Unbound distribution commit")
        if summary.get("review") == "review-06":
            require(summary.get("distribution_documents_only") and summary["product_commit"] == R06_COMMIT
                    and len(measured["test_ids"]) == len(distributed["test_ids"]) == R06_FORMAL_COUNT
                    and measured["test_ids"] == distributed["test_ids"], "Different R06 commit or formal test IDs")
        archive = summary["archive"]
        with ZipFile(BytesIO(checked(registered(archive["path"]), archive["sha256"], archive["path"]))) as bundle:
            require(zip_files(bundle).keys() == archive["members"].keys(), "Unexpected release history archive members")
            def member(name):
                return checked(bundle.read(name), archive["members"][name], name)

            _zipapp_evidence(summary, member)
            formal = {}
            ids = set(measured["test_ids"])
            for platform in ("windows", "linux"):
                report = document(member(platform + ".json"))
                payload = report["results"]
                outcomes = Counter(item["outcome"] for item in payload.values())
                require(payload.keys() == ids and outcomes == Counter(summary["formal"][platform]["outcomes"])
                        and report["original_file_sha256"] == summary["formal"][platform]["original_sha256"]
                        and report["test_count"] == len(ids) and report["version"] == version
                        and report["suite"] == measured["suite"]
                        and report["pyz_sha256"] == summary["measurement"]["pyz_sha256"]
                        and report["source_zip_sha256"] == summary["measurement"]["source_zip_sha256"]
                        and outcomes.keys() <= {"PASS", "SKIP", "FAIL", "ERROR"}
                        and all(item.get("reason") for item in payload.values() if item["outcome"] == "SKIP"),
                        "Unbound formal receipt: " + platform)
                if summary.get("review") in INHERITED_ROSTERS:
                    try:
                        _validate_candidate_formal_report(report, measured, summary)
                    except ValueError as exc:
                        raise ValueError(f"{exc}: {platform}") from exc
                formal[platform] = payload
            main = rows(member("main.jsonl"), "id", "release main")
            roster = rows(read("cases/cases.jsonl"), "case_id", "canonical main")
            require(main.keys() == roster.keys() and len(main) == summary["main"]["cases"],
                    "Release history covers a different main roster")
            if version == "3.6.0":
                from release_followup import replay_scope, totals as followup_totals
                if summary.get("review") in INHERITED_ROSTERS:
                    from release_followup import supplementary_replay
                    supplementary_replay(read, summary, member)
                    _validate_candidate_shape(summary, summary["measurement"], summary["distribution"], len(ids))
                    require(distributed["product_commit"] == measured["product_commit"] == summary["product_commit"],
                            "Candidate inventory commit mismatch")
                    require(measured["test_ids"] == distributed["test_ids"]
                            and summary.get("zipapp_comparison"),
                            "Candidate release inventories or zipapp receipt differ")
                else:
                    require(summary["distribution_documents_only"] and summary["zipapp_comparison"]
                            and measured["test_ids"] == distributed["test_ids"]
                            and len(ids) == 4449, "Follow-up test inventory changed")
                replayed = replay_scope(registered, index, summary, member, root)
                require(main == replayed and summary["main"]["effective"] == followup_totals(replayed),
                        "Follow-up decisions do not match the Native evidence")
            if summary.get("review") == "review-06":
                totals, decisions = effective_350(main, member)
                require(totals == summary["main"]["effective"] and
                        all(decisions[k] == row["effective"] for k, row in main.items()),
                        "Effective main results differ from their evidence")
        if source in publications:
            pub = _publication(registered, index, source, summary, measured)
            summary["publication"] = {k: pub[k] for k in ("commit", "survey_version", "source_zip_sha256",
                                                          "runtime_zip_sha256", "pyz_sha256", "restoration")}
            summary["publication"]["receipt"] = publications[source]
        yield source, summary, formal, main


def effective_350(main, member):
    """Resolve the bounded 3.5.0 evidence without changing historical outcomes."""
    name = "paired-320-350/review-02.json"
    receipt = document(member(name))
    marker = receipt["markers"]
    cid = marker["case_id"]
    require(cid == "TWAITZERO01" and name in main[cid]["paired_320_350_evidence"]
            and marker["verdict"] == "matched_scoped" and not marker["regression"]
            and marker["matched_markers"] == marker["comparisons"] == 32
            and marker["host_stopped"] == 24 and marker["continued"] == 8,
            "Incomplete TWAIT control evidence")
    decisions = {key: {} for key in main}
    totals = {}
    for platform, tag in (("windows-cpython", "Wcp"), ("windows-pypy", "Wpp"),
                          ("linux-cpython", "Lcp"), ("linux-pypy", "Lpp")):
        counts = Counter()
        previous = rows(member("historical-350/" + platform + ".jsonl"), "id", platform)
        previous = {k: row for k, row in previous.items() if row["suite"] == "main"}
        require(previous.keys() == main.keys(), "Historical main scenarios differ")
        for key, row in main.items():
            outcome = previous[key]["comparison"]
            require(outcome == row["historical_350"][platform]["comparison"],
                    "Historical comparison differs: " + key)
            if key == cid:
                require(outcome == "host_stopped_partial", "Wait probe differs")
                outcome = marker["verdict"]
                basis = "paired_wait_control"
            else:
                basis = "retained"
            if tag in row["current_alternate"]:
                require(row["current_alternate"][tag]["outcome"] == outcome,
                        "A new observation needs individual review: " + key)
                basis = "rechecked_tk"
            decisions[key][tag] = {"outcome": outcome, "basis": basis}
            counts[outcome] += 1
        require(dict(counts) == receipt["effective_comparisons"][platform]["main"],
                "Resolved outcomes disagree with the paired comparison")
        totals[tag] = dict(counts)
    return totals, decisions


def insert_history(connection, histories):
    # Execute statements individually so this is also safe inside the catalog build transaction.
    for statement in SCHEMA.split(";"):
        if statement.strip():
            connection.execute(statement)
    for source, summary, formal, main in histories:
        connection.execute("INSERT INTO release_builds VALUES (?,?,?,?,?,?)", (
            source, summary["version"], summary["product_commit"], summary["measurement"]["pyz_sha256"],
            summary["distribution"]["pyz_sha256"], encode(summary).decode()))
        connection.executemany("INSERT INTO release_regression VALUES (?,?,?,?,?)", (
            (source, platform, test, row["outcome"], row.get("reason"))
            for platform, data in formal.items() for test, row in data.items()))
        connection.executemany("INSERT INTO release_main VALUES (?,?,?)", (
            (source, case, encode(row).decode()) for case, row in main.items()))


def query_history(connection, case_id, *, regression=False):
    if not connection.execute("SELECT 1 FROM sqlite_master WHERE name='release_builds'").fetchone():
        return {}
    if regression:
        result = {}
        for source, platform, outcome, reason in connection.execute(
                "SELECT source_sha256,platform,outcome,reason FROM release_regression "
                "WHERE test_id=? ORDER BY source_sha256,platform", (case_id,)):
            result.setdefault(source, {})[platform] = {"outcome": outcome, "reason": reason}
        return result
    return {source: document(payload) for source, payload in connection.execute(
        "SELECT source_sha256,payload FROM release_main WHERE case_id=? ORDER BY source_sha256", (case_id,))}


def render_history(histories, evidence_base, survey_base):
    data = [{
        "source": source, "summary": summary, "formal": formal, "main": main,
    } for source, summary, formal, main in histories]
    def base(path):
        return escape(quote(path.replace(os.sep, "/").rstrip("/") + "/", safe="/.:"), quote=True)

    body = (Path(__file__).resolve().parent / "release_history_view.html").read_text(encoding="utf-8")
    return body.replace("__BASE__", base(evidence_base), 1).replace("__SURVEY_BASE__", base(survey_base), 1).replace(
        "__DATA__", encode(data).decode().replace("<", r"\u003c"), 1).encode()


def build_views(root, overlay, database, html):
    """Generate independently auditable views without rebuilding the full Survey catalog."""
    histories = list(load_history(root, overlay))
    if not histories:
        raise ValueError("No release history registered")
    if database.exists() or html.exists():
        raise FileExistsError("Choose new output paths")
    def relative(path):
        try:
            return os.path.relpath(Path(path).absolute(), html.parent.absolute())
        except ValueError:  # Windows drives can differ.
            return Path(path).absolute().as_uri()

    rendered = render_history(histories, relative(overlay or root), relative(root))
    with database.open("xb"):
        pass
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute("PRAGMA foreign_keys=ON")
        insert_history(conn, histories)
        require(conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                and not conn.execute("PRAGMA foreign_key_check").fetchall(), "Release history SQLite check failed")
    with html.open("xb") as output:
        output.write(rendered)
    return {"releases": len(histories), "html_sha256": sha256(rendered).hexdigest()}


ASSETS = "harness/fixtures/regression/"


def verify_assets(read, index, summary):
    checked(read(ASSETS + "layout.json"), index["layout_sha256"], "layout.json")
    objects_raw = checked(read(ASSETS + "objects.zip"), index["objects_sha256"], "objects.zip")
    baseline_raw = checked(read("cases/regression-baseline.zip"), index["survey_baseline_sha256"], "regression baseline")
    with ZipFile(BytesIO(objects_raw)) as objects, ZipFile(BytesIO(baseline_raw)) as baseline:
        base = {"object": objects, "survey": baseline}
        checked_objects = set()
        layouts = {}
        roles = ["measurement", "distribution"]
        if "publication" in summary:
            roles.append("publication")
        for role in roles:
            identity = summary[role]
            inventory = _bound_inventory(read, index, identity, summary["version"])
            engine, source = identity["pyz_sha256"], identity["source_zip_sha256"]
            entry = index["engines"][engine]
            entry = entry.get("previous_sources", {}).get(source, entry)
            name = entry["fixture"]
            with ZipFile(BytesIO(checked(read(ASSETS + name), entry["fixture_sha256"], name))) as delta:
                members = zip_files(delta)
                layout = document(delta.read("layout.json"))
                files = layouts[role] = layout["members"]
                require(files["PyEmuera.pyz"] == engine and files[inventory["runner"]] == inventory["runner_sha256"],
                        "Fixture refers to a different engine or runner")
                scopes = {
                    "test-scope-native56-v2.json": "scope_manifest_sha256",
                    "release-3.2.0-additions.json": "release_320_additions_sha256",
                    "release-3.5.0-additions.json": "release_additions_sha256",
                }
                if summary["version"] == "3.6.0":
                    scopes.update({"release-3.5.0-additions.json": "release_350_additions_sha256",
                                   "release-3.6.0-additions.json": "release_additions_sha256"})
                    require(scopes.values() and set(scopes.values()) <= inventory.keys(),
                            "Incomplete versioned test scope")
                for scope, field in scopes.items():
                    if field in inventory:
                        require(files["tests/fixtures/public_suite/" + scope] == inventory[field],
                                "Fixture test scope differs: " + scope)
                counts = identity["restoration"] if role == "publication" else summary["restoration"][role]
                require(len(files) == counts["restored"] == counts["byte_matched"],
                        "Fixture restoration count differs")
                local = {"layout.json"}
                for path, sha in files.items():
                    safe_relative(path)
                    if path == "PyEmuera.pyz":
                        continue
                    kind, key = layout["sources"].get(sha, ("object", sha))
                    if kind == "engine":
                        safe_relative(key)
                    elif kind == "candidate":
                        local.add(key)
                        checked(delta.read(members[key]), sha, path)
                    elif (kind, key, sha) not in checked_objects:
                        raw = read(ASSETS + key) if kind == "notice" else base[kind].read(key)
                        checked(raw, sha, path)
                        checked_objects.add((kind, key, sha))
                require(local == members.keys(), "Unreferenced or missing delta objects")
    measured, sealed = layouts["measurement"], layouts["distribution"]
    differences = {name: {"measurement": measured.get(name), "distribution": sealed.get(name)}
                   for name in (measured.keys() | sealed.keys()) if measured.get(name) != sealed.get(name)}
    require(differences == summary["source_changes"], "Fixture source revisions differ from the receipt")
    return layouts


def _verify_scoped(member, read, summary, main):
    current = summary["main"]["current"]
    review06 = summary.get("review") == "review-06"
    if review06:
        require(set(current) == {"Wcp", "Wpp", "Lcp", "Lpp"}
                and all("batches" in env and env["cases"] == 114
                        and env["engine_sha256"] == summary["distribution"]["pyz_sha256"]
                        for env in current.values()), "R06 Tk receipts must use the sealed distribution zipapp")
    if not any("batches" in env for env in current.values()):
        return
    require(set(current) == {"Wcp", "Wpp", "Lcp", "Lpp"}, "Missing Tk environment")
    plan = member("current/followups.jsonl")
    roster = tk_roster(plan)
    cache_read = cache(read)
    native = cache(lambda name: native_bytes(cache_read, name))
    for label, env in current.items():
        host = "windows" if label.startswith("W") else "linux"
        interpreter = "CPython" if label.endswith("cp") else "PyPy"
        require(env["os"] == host and env["implementation"] == interpreter
                and env["engine_sha256"] in {summary[role]["pyz_sha256"]
                                             for role in ("measurement", "distribution")},
                "Unbound Tk release environment")
        batches = {}
        for method, refs in env["batches"].items():
            raw_summary = document(member(refs["summary_member"]))
            data = validate_batch(member(refs["cases_member"]), raw_summary, roster, digest(plan),
                                  env["engine_sha256"], host, interpreter, label)
            batches[method] = data
            require(refs["outcomes"] == raw_summary["outcomes"] and env["python"] == raw_summary["python"],
                    "Different Tk batch metadata")
            hashes = {}
            for row in data.values():
                for check in row["checks"]:
                    checked(native(check["native"]), check["native_log_sha256"], check["native"])
                    require(hashes.setdefault(check["run"], check["log_sha256"]) == check["log_sha256"],
                            "Conflicting Tk log digests")
            facts = {}
            for run, proof in refs["run_evidence"].items():
                require(run in hashes, "Tk run evidence has no comparison")
                if "log_member" in proof:
                    checked(member(proof["log_member"]), hashes[run], run)
                if "facts_member" in proof:
                    facts[run] = document(member(proof["facts_member"]))
                    require(facts[run].get("engine_sha256", env["engine_sha256"]) == env["engine_sha256"]
                            and facts[run].get("log_sha256") == hashes[run], "Different Tk run facts")
            worker = "observe_350_tk_worker.py"
            canonical_pin = refs.get("canonical_linux_worker_sha256")
            canonical = (method == LINUX and canonical_pin is not None
                         and canonical_pin == raw_summary["observers"].get(worker)
                         and canonical_pin == digest(cache_read("tools/" + worker)))
            witnessed = {}
            for cid in data.keys() & HELD:
                witness = input_witness(method, cid, data[cid], facts, canonical)
                if witness:
                    witnessed[cid] = witness
            require(witnessed == refs["held_input_witness"], "Different held-key attribution")
            require(refs["log_hash_only_runs"] == sum(pin is not None and "log_member" not in
                    refs["run_evidence"].get(run, {}) for run, pin in hashes.items()), "Tk log coverage differs")
        selected = select_batches(batches, roster, host)
        outcomes = Counter()
        for cid, method in selected.items():
            row = batches[method][cid]
            require(main[cid]["current_alternate"][label] == {**row, "selected_batch": method,
                    "attempts": {name: data[cid] for name, data in batches.items() if cid in data}},
                    "Selected Tk history disagrees with an original batch")
            outcomes[row["outcome"]] += 1
        require(len(selected) == env["cases"] and outcomes == env["outcomes"]
                and {cid for cid, row in main.items() if label in row["current_alternate"]} == selected.keys(),
                "Tk history roster or outcomes differ")


def _publication_document(name, version):
    if version == "3.6.0" and name in {"COMPATIBILITY_ja.md", "docs/platforms_ja.md",
                                       "docs/platforms_en.md", "docs/validation.md"}:
        return True
    return name in {"PyEmuera.pyz", "SHA256SUMS.txt", "README.md", "README_ja.md", "README_en.md",
                    "CHANGELOG.md", "CHANGELOG_ja.md", "README_DEVELOPERS_ja.md",
                    "docs/features.md", "docs/features_ja.md", "packaging/public/CHANGELOG_ja.txt",
                    "packaging/public/README_en.txt", "packaging/public/README_ja.txt",
                    "packaging/public/HOW_TO_USE_ja.txt", "packaging/public/KNOWN_ISSUES_ja.txt"}


def verify(root, overlay=None, *, require_release=False, html=None, zipapps=None):
    read, registered = _readers(root, overlay)
    index = document(registered(INVENTORY_INDEX))
    histories = list(load_history(root, overlay))
    require(histories, "No release history in this inventory index")
    binary_receipt = compare_zipapps(*zipapps) if zipapps is not None else None
    binary_matched = False
    if require_release:
        # A publication supplements the original receipts. Keep older candidates
        # of the same version available for replay without counting them again.
        published = {row["version"] for _, row, _, _ in histories if "publication" in row}
        require(all(row["status"] != "preview" and row["version"] in published
                    for _, row, _, _ in histories), "Missing publication or preview present")
    for source, summary, _, main in histories:
        layouts = verify_assets(registered, index, summary)
        if "publication" in summary:
            target = summary["publication"]
            ref = target["receipt"]
            pub = document(checked(registered(ref["path"]), ref["sha256"], ref["path"]))
            a, b = layouts["distribution"], layouts["publication"]
            changes = {n: [a[n], b[n]] for n in a.keys() & b.keys() if a[n] != b[n]}
            require(a.keys() == b.keys() and changes == pub["source_changes"]
                    and all(_publication_document(n, summary["version"]) for n in changes), "Unexpected publication source change")
            proof = validate_evidence(pub["zipapp_comparison"],
                                      {"measurement": summary["measurement"], "distribution": target},
                                      require_difference=True)
            bind_source_members(proof, {"measurement": layouts["measurement"], "distribution": b})
            if binary_receipt == proof:
                binary_matched = True
        for ref in summary["main"]["references"].values():
            checked(read(ref["path"]), ref["sha256"], ref["path"])
        ref = summary["archive"]
        with ZipFile(BytesIO(registered(ref["path"]))) as archive:
            def member(name):
                return checked(archive.read(name), ref["members"][name], name)

            for name in ref["members"]:
                member(name)
            evidence = _zipapp_evidence(summary, member)
            if evidence:
                bind_source_members(evidence, layouts)
                if binary_receipt and all(binary_receipt[role]["pyz_sha256"] == summary[role]["pyz_sha256"]
                                          for role in ("measurement", "distribution")):
                    require(binary_receipt == evidence, "Stored zipapp comparison differs from the supplied zipapps")
                    binary_matched = True
            if summary["source_changes"]:
                relation = document(member("source-relation.json"))
                require(relation["formal_source"] == summary["measurement"]["source_zip_sha256"]
                        and relation["final_source"] == summary["distribution"]["source_zip_sha256"]
                        and relation["changes"] == {path: {"formal": v["measurement"], "final": v["distribution"]}
                                                    for path, v in summary["source_changes"].items()},
                        "Source revision receipt differs")
            _verify_scoped(member, read, summary, main)
    require(binary_receipt is None or binary_matched, "No registered zipapp comparison matches the supplied pair")
    if html is not None:
        require(overlay is None and html.resolve() == (root / OUTPUT).resolve(),
                "The generated HTML check uses the canonical Survey path")
        require(html.read_bytes() == render_history(histories, "..", ".."), "Release history HTML differs")
    return len(histories)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("verify",))
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--overlay", type=Path)
    parser.add_argument("--require-release", action="store_true")
    parser.add_argument("--check-html", action="store_true")
    parser.add_argument("--measurement-pyz", type=Path)
    parser.add_argument("--distribution-pyz", type=Path)
    args = parser.parse_args()
    if (args.measurement_pyz is None) != (args.distribution_pyz is None):
        parser.error("Pass both --measurement-pyz and --distribution-pyz")
    try:
        zipapps = ((args.measurement_pyz.read_bytes(), args.distribution_pyz.read_bytes())
                   if args.measurement_pyz else None)
        count = verify(args.root, args.overlay, require_release=args.require_release,
                       html=args.root / OUTPUT if args.check_html else None, zipapps=zipapps)
    except (BadZipFile, OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Release history verification failed: {error}\n")
    print(f"Verified release histories: {count}")


if __name__ == "__main__":
    main()
