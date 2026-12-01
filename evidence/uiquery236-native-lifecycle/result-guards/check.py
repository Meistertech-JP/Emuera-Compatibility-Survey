"""Verify the CBG result-variable observations and their source links offline."""

import json
from pathlib import Path
import runpy


FOLDER = Path(__file__).resolve().parent
ROOT = FOLDER.parents[2]


def verify():
    common = runpy.run_path(str(ROOT / "harness/verify_paired_observations.py"))
    evidence = common["Evidence"](ROOT)
    prefix = FOLDER.relative_to(ROOT).as_posix()
    original_dir = "evidence/graphics-38-cases-20261117"

    def data(path):
        return json.loads(evidence.load(path))

    index = data(f"{prefix}/index.json")
    historical = {row["case_id"]: row for row in data(f"{original_dir}/cases.json")["cases"]}
    previous = data("evidence/graphics-typed-results/observations.json")["requirements"]
    source_requirements = {
        row["requirement_id"]: row
        for row in map(json.loads, evidence.load("reference/requirements_ja.jsonl").splitlines())
    }
    catalog = {
        row["requirement"]["i"]: row["requirement"]
        for row in map(json.loads, evidence.load("cases/requirements.jsonl").splitlines())
    }
    assert len(index["cases"]) == 2
    results = {}
    for cid, case in index["cases"].items():
        old = historical[cid]
        assert old["historical_verdict"] == case["historical_verdict"]
        assert old["original"]["fixture"] == case["source_fixture"]
        assert old["original"]["config"] == case["configuration"]
        assert old["original"]["native_executable_sha256"] == index["native_executable_sha256"]
        assert case["input_steps"] == case["initial_assets"] == []
        config = case["configuration"]
        evidence.load(f"{original_dir}/{config['path']}", config["sha256"])
        source = case["source_fixture"]
        original = evidence.load(f"{original_dir}/{source['path']}", source["sha256"])
        fixture = evidence.load(f"{prefix}/{cid}/guard-observation.ERB", case["fixture_sha256"])
        lines = original.decode("utf-8-sig").splitlines(keepends=True)
        for target in reversed(old["original"]["fixture_target_mentions"]):
            name, = target["targets"]
            line = target["line"]
            assert lines[line - 1].strip() == target["text"]
            assert lines[line].startswith(f"PRINTFORML STEP236 {name} ")
            lines.insert(line + 1, f"PRINTFORML GUARD236 {name} S=[%RESULTS%]\r\n")
            lines[line - 1:line - 1] = ["RESULT=701\r\n", f"RESULTS '= \"GUARD_{name}\"\r\n"]
        assert "".join(lines).encode("utf-8-sig") == fixture
        assert len(case["runs"]) == 2
        logs = [evidence.load(f"{prefix}/{cid}/{run['log']}", run["sha256"]) for run in case["runs"]]
        assert logs[0] == logs[1]
        for run in case["runs"]:
            assert run["desktop_closed"] and run["outcome"] == "forced_termination" and run["exit_code"] is None
        observed = logs[0].decode("utf-16").splitlines()
        assert observed.count("DONE236") == 1 and len(case["requirements"]) == 8
        for rid, requirement in case["requirements"].items():
            name = requirement["target"]
            kind = requirement["invocation_kind"]
            result = {"expression_function": 701, "method_as_command": 1}[kind]
            expected = [f"STEP236 {name} V=1 R={result}", f"GUARD236 {name} S=[GUARD_{name}]"]
            assert requirement["observation"] == expected
            assert all(observed.count(row) == 1 for row in expected)
            assert observed.index(expected[1]) == observed.index(expected[0]) + 1 < observed.index("DONE236")
            provenance = source_requirements[rid]
            assert provenance["typed_key"] == {"kind": kind, "name": name}
            assert provenance["original_text_sha256"] == requirement["original_requirement_sha256"]
            prior = previous[requirement["prior_availability_requirement"]]
            assert prior["typed_key"] == provenance["typed_key"]
            cli = prior["public_3_0_rejection"]
            assert cli["case_id"] == requirement["public_3_0_direct_rejection_case"]
            diag = requirement["public_3_0_direct_rejection_diagnostic"]
            assert cli["diagnostic"] == diag
            public_input = common["split"](evidence.load(cli["source_path"], cli["source_sha256"]))
            assert public_input[cli["fixture_line"] - 1].strip() == cli["fixture_call"]
            assert diag in common["split"](evidence.load(cli["stderr_path"], cli["stderr_sha256"]))
            view = catalog[rid]["observation"]
            assert view["record"] == f"{prefix}/index.json" and view["typed_key"] == provenance["typed_key"]
            assert view["groups"] == [
                {"case": cid, "runs": [{"engine": "Emuera1824+v24", "lines": expected}]},
                {"case": cli["case_id"], "runs": [{"engine": "PyEmuera 3.0.0", "lines": [diag]}]},
            ]
            assert rid not in results
            results[rid] = expected
    assert len(results) == 16
    return results


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
