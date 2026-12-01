"""Check the case-bound observations in the sealed fixed-input runs."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def decode(raw):
    for encoding in ("utf-16",) if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else ("utf-8-sig", "cp932"):
        try:
            return raw.decode(encoding).splitlines()
        except UnicodeError:
            continue
    raise ValueError("Invalid evidence encoding")


def verify_frozen_inputs(records, files):
    recovery = json.loads((HERE / "frozen-input-recovery.json").read_bytes())
    assert recovery["schema"] == "invocation-paired-23-frozen-inputs/1"
    assert set(recovery["batches"]) == set(records["batches"])
    for name, provenance in recovery["batches"].items():
        run = records["batches"][name]
        refs = provenance["archived_files"]
        assert refs["invocation.json"]["sha256"] == run["original_cli_invocation_sha256"]
        assert provenance["historical_cli"]["exit_code"] == run["runs"]["release"]["exit_code"]
        assert provenance["historical_cli"]["arguments"] == ["--debug", "."]
        cases = sorted(cid for cid, row in records["cases"].items() if row["batch"] == name)
        assert provenance["case_ids"] == cases
        expected = dict(run["input_sha256"])
        expected["runner.stdout.bin"] = run["runs"]["release"]["stdout_sha256"]
        expected["runner.stderr.bin"] = run["runs"]["release"]["stderr_sha256"]
        destinations = {"runner.stdout.bin": "release.stdout", "runner.stderr.bin": "release.stderr"}
        parents = set()
        for label, ref in refs.items():
            member = ref["member"]
            assert member.startswith("command-coverage-20261111/evidence/") and member.endswith("/" + label)
            parents.add(member[:-(len(label) + 1)])
            if label == "invocation.json":
                continue
            assert ref["sha256"] == expected.pop(label)
            packaged_name = destinations.get(label, label.replace("/", "__"))
            raw, _ = files[HERE / run["run_directory"] / packaged_name]
            assert (len(raw), sha256(raw).hexdigest()) == (ref["bytes"], ref["sha256"])
        assert not expected and len(parents) == 1 and next(iter(parents)).endswith("/py")



def main():
    records = json.loads((HERE / "index.json").read_bytes())
    files = {}
    matches = []
    for cid, row in records["cases"].items():
        assert len(row["files"]) == 7
        batch = records["batches"][row["batch"]]
        process = batch["runs"]["native"]
        assert process["desktop_closed"] and not process["input_sent"]
        assert batch["original_cli_streams_and_exit_match"] and not batch["original_cli_input_hashes_recorded"]
        assert batch["runs"]["candidate"]["exit_code"] == 0
        raw_by_role = {}
        for ref in row["files"]:
            path = (ROOT / ref["path"]).resolve()
            assert path.is_relative_to(HERE / batch["run_directory"]), cid
            if path not in files:
                raw = path.read_bytes()
                if len(raw) != ref["size"] or sha256(raw).hexdigest() != ref["sha256"]:
                    raise ValueError(f"invalid {path.name}")
                files[path] = (raw, ref)
            raw, first_ref = files[path]
            assert ref == first_ref and ref["role"] == path.name
            raw_by_role[ref["role"]] = raw
        for side, filename in (("native", "native.log"), ("release", "release.stdout"), ("candidate", "candidate.stdout")):
            raw_lines = decode(raw_by_role[filename])
            if cid.startswith("SPRITEABSENT_"):
                markers = [line for line in raw_lines if line.startswith("AFTER=") or line == "DONE"]
            else:
                labels = [line.partition(" ")[0] for line in row["markers"]["native"]]
                markers = [line for line in raw_lines if line.partition(" ")[0] in labels]
            assert markers == row["markers"][side], (cid, side)
        assert row["markers"]["native"] == row["markers"]["saved_native"] == row["markers"]["candidate"]
        matches.append(row["markers"]["native"] == row["markers"]["release"])
        assert row["release_match"] == matches[-1]
    assert len(matches) == records["counts"]["cases"] == 23
    assert sum(matches) == records["counts"]["release_marker_matches"]
    verify_frozen_inputs(records, files)
    print(json.dumps({"cases_verified": len(matches), "members_verified": len(files),
                      "public_3_0_observable_differences": len(matches) - sum(matches)}))


if __name__ == "__main__":
    main()

