# Replaying PyEmuera 3.5.0

[日本語](../ja/replay-350.md) · [Inheritance check](compatibility-baseline.md) · [Existing playlists](../../harness/playlists/README.md)

[TWAITZERO01 measurements and native controls](../../evidence/twaitzero01-350/README.md). Ordinary Enter does not release a zero-duration wait with flag 1. The registered 3.5.0 observation records are linked below.

Against saved Emuera 1.824+v24 observations, all 2,898 main scenarios matched within scope on Windows. Linux had 2,888 matches and 10 environment differences. These counts apply separately to CPython and PyPy. We rechecked 114 display and input scenarios with a pre-release build (pyz `353945e4…`). Other results carry forward from unchanged execution paths. Four Windows held-key cases used replayed key states on an isolated Tk desktop.

The separate PyEmuera regression suite covers 4,423 test IDs. We ran it on CPython with platform-specific skips. Windows passed 4,413 and skipped 10. Linux passed 4,393 and skipped 30. Neither run had failures or errors.

[registered release history](../../compatibility/release-history.html) and [formal regression receipts](../../evidence/version-comparison-3.5.0/2e3f3d6af714835d45b919089637f5d019e8588c9d2cae9bb58b03f6d81ae572/receipts.zip)

Run the [driver](../../tools/replay_350.py) from the Survey root on each target OS with the same frozen zipapp. The examples place the engine next to the Survey directory. Use a new output directory for each interpreter. On Linux, use the isolated guest's local filesystem and collect the results afterwards.

```sh
python -B -X utf8 tools/replay_350.py --plan --output ../plan
python -B -X utf8 tools/replay_350.py --engine ../PyEmuera.pyz --output ../windows-cpython
pypy3 -B -X utf8 tools/replay_350.py --engine ../PyEmuera.pyz --output ../windows-pypy
python3 -B -X utf8 tools/replay_350.py --engine ../PyEmuera.pyz --output ../linux-cpython
pypy3 -B -X utf8 tools/replay_350.py --engine ../PyEmuera.pyz --output ../linux-pypy
```

`--plan` validates the receipts and inputs without launching an engine. For a small selection, append `--case ABS01 --case COLON_FATAL_CHAR1_EXCESS --case SUP_LABEL_AT_EMPTY_NO_20261115`. Selection includes linked successors and both cases of the shared collision and skip probe. Omitting IDs runs 2,898 main scenarios, 114 syntax cases and 83 supplemental modes. Defaults are `--jobs 4 --timeout 30`. The integration owner should pin both commits, the environment and the zipapp digest, then check the recorded digest after each run.

## Interpreting the results

- **Native compatibility** uses the existing `replay_survey.py` compatibility mode. Each playlist retains its own `cases.jsonl`, `summary.json`, condition keys, captures, diagnostics and selected state. Alternate evidence never changes the terminal verdict. This workflow does not launch Native Emuera, interact with the desktop or call external services.
- **Regression screening** compares termination, exit codes, stream sizes and hashes by OS, ID and condition key in each `vs-3.2.0.jsonl`. The [main recomparison](../../evidence/native-v24/main-review06/summary.json), [syntax](../../evidence/native-v24/syntax-diagnostics-review05/latest-replay.json) and [last supplemental follow-up](../../evidence/native-v24/playlist-replays-review05/supplemental.json) use CPython captures of 3.2.0 candidate `15eca211…`. These are distinct from the distributed `091f916d…` and any historical PyPy tests. The existing versions mode defaults to 3.1.0. Agreement with another version cannot establish Native compatibility.
- **Root summary** lists changed terminal outcomes and unavailable runs in `native_alerts`, raw capture changes in `version_changes`, and changed cases with equal normalized analysis checks in `raw_changes_with_same_analysis_checks`. Some historical streams only have public hashes. Review path, banner and clock changes individually.
- **Exit codes** are 0 for a completed plan or no new comparison alerts, 1 for changes, unavailable runs or failed follow-ups, and 2 for input, driver or integrity errors. The driver continues after a playlist returns 1 for unverified cases. A missing root summary means the run is incomplete. P6 acceptance requires a separate review even with exit code 0.

## Choosing additional observations

`followups.jsonl` joins the [fixed 222](../../evidence/version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl) with the [684 follow-ups](../../evidence/native-v24/main-review06/README.md), retaining both histories for 103 shared IDs among 803 unique IDs. `terminal_unverified`, `fixed_222` and `review_684` describe historical evidence. Use the original inputs, scope and limits of each record when following its suggested `route`.

| Saved terminal result | IDs | Action and coverage |
|---|---:|---|
| Unverified | 131 | `separate_check` runs the scoped checks below |
| Unverified | 223 | `confirm_additional_condition` covers real Tk display and input (107), pointer (4), diagnostics or input (48), waits, history and timing (32), persistence (19), stopped state and RNG (13) |
| Matched | 22 | `confirm_additional_condition` covers graphics state (14), debug window (3), final txt07.txt bytes (4) and corrected CONVERT input (1) |
| Matched | 102 | `check_observation_coverage` compares the fixed ledger with current checks for values, argument evaluation, diagnostics and pre-stop effects. Rerun missing observations |
| Matched | 325 | `terminal` replays the main conditions. Investigate any changes or gaps |

`additional.jsonl` covers output before trailing input (18), input or QUIT observer logs (44), QUIT logs with warning locations mapped back to original lines (14), successors (43), live clocks (9), collision and skip (2), and forced waiting (1). Five successors also use explicit calls to otherwise uncalled bodies. Each clock run uses its own interval. The collision and skip checks use archived observer assertions and earlier results. Retain any ordinary `TWAITZERO01` timeout alongside the separate empty-input and Enter probes. Verify JSONL shutdown separately.

Check affected GUI, input and VM behavior on the candidate. Use fresh same-condition captures first and rerun missing observations under their recorded conditions. Document unchanged code and assets, configuration, interpreter, scope and source for any carry-forward. Use an isolated environment for real Tk. The [pointer runner](../../evidence/native-v24/main-review06/pointer-replay/README.md) pins the previous engine and launches Native on Windows, so it remains outside automatic replay. Recheck the ten documented font and width differences. Their scope excludes color, position, compositing and interaction differences. Consider new Native observations only when the preserved ones are insufficient.

## Recheck the recorded observations

This example uses `../run` as the playlist output. Use the same interpreter, OS and pyz as the main run and separate destinations for each command.

```sh
python -B -X utf8 tools/observe_350_readback.py --engine ../PyEmuera.pyz --main ../run/main --output ../readback
python -B -X utf8 tools/observe_350_input.py --engine ../PyEmuera.pyz --followups ../run/followups.jsonl --main ../run/main --output ../input
python -B -X utf8 tools/observe_350_state.py --engine ../PyEmuera.pyz --followups ../run/followups.jsonl --output ../state
python -B -X utf8 tools/observe_350_tk.py --engine ../PyEmuera.pyz --followups ../run/followups.jsonl --output ../tk
```

The first command rechecks 102 cases using saved main captures. The next three cover input and waits (80), persistence and state including stops (51), and Tk (114). These observations supplement existing cases. Match by case ID and input condition.

Use a dedicated environment for Tk. On Linux, set `DISPLAY` to an isolated Xvfb display. Held keys also require Xvfb with `-displayfd` and `libXtst.so.6`. The Windows replay tool does not inject keystrokes. Record the four held-key cases separately only after checking actual key presses and releases on a dedicated desktop.

Do not expect `TWAITZERO01` to exit on its own. The saved probe's 1.5-second window includes interpreter startup. Keep an incomplete attempt unverified if it missed the marker before the wait. Use the same input and comparison in a separate trial. On Linux PyPy we changed only the timeout of the `communicate` call that supplies input to eight seconds in a working copy of the observer. Both inputs yielded the native output up to the wait and required host termination.

## Connecting the product release suite

Use `python -B -X utf8 tools/replay_survey.py regression --mode evidence` to list the saved IDs. The integration owner runs the CPython release suite separately on both platforms. Match its `pyz_sha256` with the corresponding root `engine_sha256`. Compare the keys of `results` with all 4,290 saved IDs and report additions, omissions, failures, errors and skip reasons separately. Keep [earlier build inventories](../../harness/fixtures/regression/README.md) tied to their own builds. Keep product tests, translation and application settings outside the Native contracts.
