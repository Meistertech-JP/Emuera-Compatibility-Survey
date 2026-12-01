"""Recheck case observations and the exact display exceptions in the four batches."""
import json
from pathlib import Path
import sys

DISPLAY = "display-line-controls-20261113-202"
LAYOUT = {
    "C202_13": "native_shorter_fill_width",
    "C202_14": "native_shorter_fill_width_and_wrap",
    "C202_15": "native_shorter_fill_width_and_wrap",
    "C202_17": "native_shorter_fill_width_and_wrap",
    "C202_18": "native_shorter_fill_width",
}


def bounded(rows, case, terminal=False):
    first, = (i for i, line in enumerate(rows) if line == case + "_BEGIN")
    if terminal:
        return rows[first:]
    last, = (i for i, line in enumerate(rows) if line == case + "_END")
    return rows[first:last + 1]


def verify(root):
    receipt = json.loads((root / "replay.json").read_bytes())
    cases = {}
    for batch, record in receipt.items():
        folder = root / batch
        reference = (folder / "native-history.bin").read_bytes()
        replayed = (folder / "candidate/history.bin").read_bytes()
        engines = record["results"]
        expected = 1 if batch == DISPLAY else 0
        assert all(engines[mode]["exit"] == expected for mode in engines)
        assert all(engines["public"]["archive_exact"].values())
        if batch != DISPLAY:
            assert replayed == reference
        current, native = [raw.decode("utf-16").splitlines() for raw in (replayed, reference)]
        for cid in record["cases"]:
            result = {"batch": batch, "kind": "native_history_byte_match"}
            if batch == DISPLAY:
                case = cid.removeprefix("DISPLAYLINES202_")
                fatal = case == "C202_20"
                n, c = bounded(native, case, fatal), bounded(current, case, fatal)
                result.update(native=n, candidate=c)
                if fatal:
                    assert n[:4] == c and c[-1] == "P>C202_PRE_EMPTY"
                    status = (folder / "candidate/stderr.bin").read_bytes().decode("cp932")
                    error, = [line for line in status.splitlines() if ": E_ARGUMENT:" in line]
                    assert error == "ERB/SEARCHBOUND01.ERB:300: E_ARGUMENT: 空文字列によるDRAWLINEが行われました"
                    assert "エラー内容：空文字列によるDRAWLINEが行われました" in n
                    assert any("SEARCHBOUND01.ERBの300行目" in line for line in n)
                    result.update(kind="native_diagnostic_and_stop_line_match", candidate_diagnostic=error)
                elif case in LAYOUT:
                    assert n[0:3] == c[0:3] and n[-3:] == c[-3:]
                    assert len(c[3:-3]) == 1 and c[3].startswith("".join(n[3:-3]))
                    assert n[3:-3] != c[3:-3]
                    result.update(kind="state_and_execution_match_with_layout_difference",
                                  layout=LAYOUT[case])
                else:
                    assert n == c
                    result["kind"] = "native_selected_history_match"
            cases[cid] = result
    assert len(cases) == 51
    (root / "scoped-readback.json").write_text(json.dumps(cases, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
    from collections import Counter
    print(Counter(row["kind"] for row in cases.values()))


def verify_printlist(root):
    receipt = json.loads((root / "replay.json").read_bytes())
    cases = {}
    for batch, record in receipt.items():
        folder = root / batch
        native = (folder / "native-history.bin").read_bytes()
        current = (folder / "candidate/history.bin").read_bytes()
        assert len(record["input_sha256"]) == 10
        assert all(all(mode["archive_exact"].values()) for mode in record["results"].values())
        if batch.endswith("-main"):
            assert native == current
            assert len(record["cases"]) == 16
            assert all(mode["exit"] == 0 for mode in record["results"].values())
            observation = {"kind": "native_history_byte_match", "batch": batch}
        else:
            assert len(record["cases"]) == 1
            assert all(mode["exit"] == 1 for mode in record["results"].values())
            n, c = [raw.decode("utf-16").splitlines() for raw in (native, current)]
            guard = batch.rsplit("_", 1)[1]
            assert n[:2] == c == ["Now Loading...", "GUARD_ENTER_" + guard]
            assert any("SEARCHBOUND01.ERBの6行目" in line for line in n)
            message = "存在しない登録キャラクタを参照しようとしました"
            assert ("エラー内容：" + message) in n
            error = "ERB/SEARCHBOUND01.ERB:6: E_CHARACTER: " + message
            assert error in (folder / "candidate/stderr.bin").read_bytes().decode("cp932").splitlines()
            observation = {"kind": "native_diagnostic_and_stop_line_match", "batch": batch,
                           "native": n, "candidate": c, "candidate_diagnostic": error}
        for cid in record["cases"]:
            cases[cid] = observation
    assert len(cases) == 18
    (root / "scoped-readback.json").write_text(json.dumps(cases, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
    print("PRINTLIST214: 16 history byte matches, 2 matched diagnostic and stop line")


if __name__ == "__main__":
    assert __debug__
    action = verify_printlist if len(sys.argv) > 2 and sys.argv[2] == "csv" else verify
    action(Path(sys.argv[1]))
