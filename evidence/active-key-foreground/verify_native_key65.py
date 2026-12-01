"""Verify sampled Native key state and its binding to the original probe inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

GROUP = "evidence/active-key-foreground"
EXPECTED_SAMPLES = {"GETKEY": 299, "GETKEYTRIGGERED": 303}
NATIVE_SHA256 = "14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(archive):
    manifest = {r["path"]: (r["size"], r["sha256"]) for r in
                json.loads(archive.read("manifests/public-file-set.json"))["files"]}

    def checked(path, expected=None):
        raw = archive.read(path)
        checksum = sha256(raw).hexdigest()
        require(manifest[path] == (len(raw), checksum), path)
        require(expected is None or checksum == expected, path)
        return raw

    sample = json.loads(checked(f"{GROUP}/native-key65-sampling.json"))
    prior = json.loads(checked(f"{GROUP}/index.json"))["cases"]
    survey = json.loads(checked("results/survey.json"))
    verdicts = {row["case_id"]: row["scenario_verdict"] for row in survey["main_scenarios"]}
    require(sample["schema"] == "native-key65-foreground-sampling-v1", "schema")
    require(sample["native_sha256"] == NATIVE_SHA256, "engine")
    require(sample["input_injected"] is False and sample["input_desktop_restored"] is True, "desktop")
    require(set(sample["runs"]) == set(EXPECTED_SAMPLES), "run inventory")
    result = {}
    for name, run in sample["runs"].items():
        ids = sorted(f"ACTIVE_NATIVE_PARTIAL_{name}_{condition}_20261115"
                     for condition in ("BOUNDS", "RELEASED65"))
        require(sorted(run["cases"]) == ids, name)
        require(run["planned_key"] == 65 and run["native_exe_pid_observed_as_foreground"] is True, name)
        require(run["natural_exit_observed"] is False, name)
        for cid in ids:
            require(prior[cid]["fixture"] == name and prior[cid]["files"] == run["fixture_and_log"], cid)
            require(prior[cid]["engine_sha256"]["native"] == NATIVE_SHA256, cid)
            require(prior[cid]["historical_verdict"] == verdicts[cid] == "unverified", cid)
        raw = {ref["label"]: checked(ref["path"], ref["sha256"]) for ref in run["fixture_and_log"]}
        require(len(raw) == 3, name)
        history = raw["Shared identical output"].decode("utf-16").splitlines()
        require(f"DONE {name}_ACTIVE_RELEASED01" in history, name)
        require(f"AFTER {name}_ACTIVE_RELEASED65 ACTIVE=1 A=1 B=65 C=0 R=701" in history, name)
        samples = run["samples_ms_and_pressed"]
        require(len(samples) == EXPECTED_SAMPLES[name], name)
        require(all(pressed is False for _, pressed in samples), name)
        times = [moment for moment, _ in samples]
        intervals = [right - left for left, right in zip(times, times[1:])]
        # Consecutive polls can share one timestamp at the recorder's clock resolution.
        require(times[0] >= 0 and all(delta >= 0 for delta in intervals), name)
        require(max(intervals) == 16 and times[-1] == run["done_ms"], name)
        result[name] = {"samples": len(samples), "sample_start_ms": times[0],
                        "last_sample_ms": times[-1], "max_interval_ms": max(intervals)}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey_zip", type=Path)
    args = parser.parse_args()
    with ZipFile(args.survey_zip) as archive:
        print(json.dumps(verify(archive)))
