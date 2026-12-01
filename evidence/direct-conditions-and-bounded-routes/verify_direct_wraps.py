"""Prove the eleven known Native wraps using the original PRINTFORML statements."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

CASE_OVERRIDES = {
    "MATHMETHOD_MAX_ownmethod_missing_normal_20261116",
    "MATHMETHOD_MIN_ownmethod_missing_normal_20261116",
    "INRANGE_PARENT_20261116_array-expression-end_past_extent",
    "INRANGE_PARENT_20261116_array-expression-reverse_3_1",
    "INRANGE_PARENT_20261116_array-expression-start_negative",
    "INRANGE_PARENT_20261116_chara-expression-empty_2_2",
    "INRANGE_PARENT_20261116_chara-expression-end_past_extent",
    "INRANGE_PARENT_20261116_chara-expression-reverse_3_1",
    "INRANGE_PARENT_20261116_chara-expression-start_negative",
    "INRANGE_PARENT_20261116_chara-method-end_past_extent",
    "INRANGE_PARENT_20261116_chara-method-start_negative",
}


def digest(buf):
    return sha256(buf).hexdigest()


def decode(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp932")


def main(survey, run_dir):
    report = json.loads((run_dir / "scoped-readback.json").read_bytes())
    assert digest(survey.read_bytes()) == report["survey_sha256"]
    cases = {}
    with ZipFile(survey) as archive:
        for label, row in report["launches"].items():
            if row["outcome"] not in {"stop_or_body_difference", "requires_condition_review"}:
                continue
            case = row["case_id"]
            assert case in CASE_OVERRIDES and case not in cases
            group, _, step = label.split("/")
            index = json.loads(archive.read(f"evidence/{group}/index.json"))
            r = index["cases"][case]
            input_paths = r.get("conditions", {"0": r})[step]["inputs"]
            ref, = [ref for n, ref in input_paths.items() if n.endswith(".ERB")]
            fixture = archive.read(ref["path"])
            assert ref["sha256"] == digest(fixture)
            statements = list(enumerate(decode(fixture).splitlines(), 1))
            left, right = 0, 0
            joins = []
            native, candidate = row["native"], row["candidate"]
            for line in candidate:
                if line == native[left]:
                    left += 1
                else:
                    first, second = native[left:left+2]
                    assert line == first + second
                    if case.startswith("MATHMETHOD_"):
                        token = "AFTER GROUP=1 "
                        assert first.startswith(token) and ("ORDER=" in line) and second in ("=1234", "1234")
                    else:
                        condition = case.removeprefix("INRANGE_PARENT_20261116_")
                        prefix, _, _ = line.partition(" ")
                        assert prefix in ("PRE", "AFTER")
                        token = prefix + " " + condition + " "
                        assert first.startswith(token) and " DATA=" in first and re.fullmatch("[,0-9]+", second)
                    source_line, = [number for number, text in statements
                                    if text.strip().startswith("PRINTFORML " + token)]
                    joins.append({"native_indices_zero_based": [left, left + 1], "result_index": right,
                                  "physical_source_line": source_line, "joined_line": line})
                    left += 2
                right += 1
            assert left == len(native) and joins
            if row["outcome"] == "stop_or_body_difference":
                assert row["matches_position"] and row["matches_message"]
            else:
                assert row["candidate_exit"] == 0
            cases[case] = {"source": ref, "wraps": joins, "matches_visible_content": True,
                           "original_breaks_retained": True, "outcome": row["outcome"]}
    assert set(cases) == CASE_OVERRIDES
    result = {"survey_sha256": report["survey_sha256"], "cases": cases}
    (run_dir / "wrap-readback.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf8")
    print("11 conditions have matching observable values after joining recorded Native wraps.")


if __name__ == "__main__":
    assert __debug__
    main(*(Path(arg) for arg in sys.argv[1:]))
