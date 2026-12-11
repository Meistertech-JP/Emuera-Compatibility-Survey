# Replay playlists

In Native compatibility mode, `summary.json` identifies the Native expectations, comparator modules and selected case conditions by SHA-256 under `replay_inputs`. It also records whether the candidate ran or its saved output was reused. The OS and Python under `comparison_host` describe the host running the comparator.

[日本語](README.ja.md) · [Survey home](../../README.md)

The review-05 candidate `59492793` ran the formal suite on Windows and Alpine Linux with the same zipapp. Each system covered 4,268 test IDs with zero failures and errors. In the main playlist, each system recorded 2,214 matches within the observed scope, zero differences and 684 unverified cases. All 114 grammar cases and 83 supplemental modes matched within the observed scope. [Native-based replay receipts](../../evidence/native-v24/playlist-replays-review05/final-59492793.json) · [Formal regression receipts and skip reasons](../../evidence/version-comparison-3.2.0/review05-59492793-formal/summary.json)

[Stop diagnostics in 199 main scenarios](../../evidence/native-v24/main-stop-diagnostics-review05/README.md) records the Windows and Linux checks of diagnostic location and text, and shows where the selected output also matched.

Run these commands from the survey root. Supply a PyEmuera zipapp and a new directory for each result. The examples put the engines and results beside the survey checkout.

Native compatibility and observation modes stage fixtures in the system temporary directory. Saved logs and comparison records go to `--output`.

| Playlist | Scope |
| --- | --- |
| `main` | All 2,898 main scenarios. Cases sharing the same ERB, configuration and inputs can refer to one execution. Some cases cover a stop boundary. |
| `regression` | The zipapp's SHA-256 selects its formal test IDs and fixtures. Release 3.1.0 has 3,925 IDs. The IDs vary between 3.2.0 builds. Use `list` to see the count for the build you are running. |
| `syntax` | All 114 separately registered grammar cases. Diagnostics and stop locations are observations for invalid input. |
| `supplemental` | All 83 registered execution modes across 16 supplementary items. The ledger also describes the four items without an independent executable mode. |

```console
python -B tools/replay_survey.py list
python -B tools/replay_survey.py main --engine ../engines/3.2.0.pyz --output ../replay-results/main
python -B tools/replay_survey.py regression --engine ../engines/3.2.0.pyz --output ../replay-results/regression
python -B tools/replay_survey.py syntax --engine ../engines/3.2.0.pyz --output ../replay-results/syntax
python -B tools/replay_survey.py supplemental --engine ../engines/3.2.0.pyz --output ../replay-results/supplemental
```

The default for the main, grammar and supplemental playlists is a comparison against **saved observations from Emuera 1.824+v24** bound to the same fixture and input condition. To see the options, run `python -B tools/replay_survey.py syntax --help` or use the corresponding playlist name.

| Operation | Comparison or observation |
| --- | --- |
| `--mode compatibility` (default) | Saved Native observations bound to the same condition |
| `--mode native` | Run the pinned Native executable on an isolated Windows desktop and save the observed log |
| `--mode versions` | Compare with the saved PyEmuera 3.1.0 baseline. Use `--baseline` to run another build |
| `regression` | Run PyEmuera’s product-specific release suite |

```console
python -B tools/replay_survey.py main --mode versions --engine ../engines/3.2.0.pyz --output ../replay-results/versions
python -B tools/replay_survey.py main --mode native --native ../engines/Emuera1824+v24.exe --lock-dir ../locks --case COVCONVERT03 --output ../replay-results/native
```

Native observation uses an existing lock directory shared with other Native or timing runners. This operation runs fixtures that write the log themselves. Use the survey’s dedicated harness for input sequences and analysis-mode conditions.

## Native comparison rules

For the 24 supplemental modes with complete Native transcripts, the comparator checks every line. It makes the fixture root relative in analysis progress and warning lines, converts CRLF to LF, and preserves any additional CR, whitespace, and line order. An independent adapter can expose the analysis log with the game-relative `analysis_log` and its `analysis_log_encoding`. [Receipts and Native re-observation](../../evidence/native-v24/supplemental-analysis-review05/README.md)

The supplemental modes compare substitution and continuation output, preprocessor and label warnings, load rejection, and macro behavior against the preserved Native observations. See the [case-level receipts for all 83 modes on Windows and Linux](../../evidence/native-v24/supplemental-diagnostics-review05/README.md).

The [main](../../cases/native-expectations/main.jsonl), [grammar](../../cases/native-expectations/syntax.jsonl) and [supplemental](../../cases/native-expectations/supplemental.jsonl) expectations identify the original evidence path, SHA-256, encoding and line number. Decoding uses the specified encoding and maps CRLF line endings to LF. Spaces, values and the order of checked lines are preserved. A stop-location comparison covers the filename and line number. A stop-reason comparison uses the exact message after the Native error label and the message from a single diagnostic reported by the adapter. The result remains unverified if the adapter cannot identify a comparable diagnostic. Side effects before the stop have their own observation points.

For division and remainder of the minimum signed 64-bit integer by `-1`, the comparison uses the exact Native arithmetic-overflow message printed after the unexpected-error heading. The stack trace is outside the comparison scope.

`matched_scoped` describes agreement within the stated observations. Missing evidence, unavailable values and text differences that cannot be attributed to execution semantics, such as GUI wrapping, are `unverified`. Add `--version-engine` to the default comparison to evaluate a second implementation against the same Native observations. Improvements and regressions require determinate results for both engines.

Use `--compatibility-capture-zip` with `--capture-platform windows` or `linux` to compare a published set of raw PyEmuera observations against the current Native expectations. The replay checks the candidate SHA-256, condition keys and stream hashes. The result identifies the host that captured the observations and the host that performed the comparison.

```console
python -B tools/replay_survey.py main --engine ../PyEmuera.pyz --compatibility-capture-zip evidence/native-v24/playlist-replays-review05/main-replays-f742fd56.zip --capture-platform linux --output ../replay-results/linux-recomparison
```

Native can wrap a single print into multiple log lines in the sprite position and value or evaluation-order traces. The `logical_output_line` check requires a unique starting marker. It accepts the adjacent lines recorded by Native or their exact concatenation on one line, including all leading and trailing spaces. The `actual` field retains the lines observed in the candidate.

For another engine, use `--adapter` with a JSON definition. In the example, `{engine}` is the selected executable, `{game}` is the staged fixture directory and `{arguments}` expands to the fixture’s arguments. The game directory is the working directory, and the original tape goes to stdin. Map engine-specific switches in the runner.

```json
{"argv":["/path/to/runner","{engine}","{game}","{arguments}"],"stdout_encoding":"utf-8"}
```

To expose a saved log, specify a game-relative `outputlog` and `outputlog_encoding`. For a diagnostic, an adapter can set `"diagnostics": "survey-json"` and a game-relative `"diagnostic_file"`. The UTF-8 file contains `{"stop":{"file":"MAIN.ERB","line":7,"message":"…"}}` with the observed ERB or ERH basename, a one-based line number and the message. Preserve any meaningful message whitespace. Use `{"stop":null}` when absence of a stop has been observed. If no file is provided by the runner, the diagnostic remains unverified. The result directory preserves the diagnostic record and its SHA-256. The bundled PyEmuera adapter interprets its stderr format.

Some error cases also specify selected variables at the stop. An adapter can supply a game-relative `selected_state_file` containing a UTF‑8 JSON object such as `{"RESULT:0":777,"RESULTS:0":"SENTINEL"}`. Supply exactly the variables listed in the case expectation and preserve their integer or string types. If the state cannot be observed, omit the file and the case remains unverified. For these cases the built-in PyEmuera adapter reads the values before releasing the ERB frame. The input and normal diagnostic are unchanged. [Native sources and capture method](../../evidence/native-v24/playlist-replays-review05/stopped-state/README.md)

An adapter may include `"kind":"header_load"` for a header-loading rejection matching the Native warning. Use `"kind":"unexpected_runtime"` for an observed unexpected stop such as a null-reference exception or the array-bounds exception produced by a negative `VARSIZE` dimension. Supply the observed message and location. Leave `kind` absent for a regular runtime stop.

Use `"kind":"erb_load"` for a declaration that stops ERB loading before the script starts. Record the declaration diagnostic, including its filename, line number and reason. The bundled adapter can read a declaration error from stderr or, when the loader reports a general stop there, pair it with the specific warning printed on stdout.

For the script-end diagnostic recorded by TRYJUMPFORM02, supply `{"stop":{"kind":"script_end","message":"予期しないスクリプト終端です"}}`. The Native record includes the function-end heading and reason, with no file or line number.

The CONVERT `OUTPUTLOG` stop and Unicode `STRLENU` stop have separate condition keys for the original and corrected observers. The originals cover output and diagnosis up to the stop. The corrected observers cover the radix-1 rejection and the four Unicode slices through the completion marker, respectively.

For the `#FUNCTION` and `#FUNCTIONS` header cases, the comparator requires a Native loader warning immediately followed by an ERH load abort. The built-in PyEmuera adapter compares the header rejection location. Diagnostic wording, unprinted state after the stop, and natural Native process exit are outside this check's scope.

## Inputs and recorded results

In `review-05-current`, 147 of the 222 cases with additional observations had an `unverified` Native comparison in the default main replay on both Windows and Linux. List the cases or query a case's recorded scope, evidence paths and SHA-256 digests, JSON pointers, and follow-up case IDs without launching an engine.

```console
python -B -X utf8 tools/replay_survey.py main --mode evidence
python -B -X utf8 tools/replay_survey.py main --mode evidence --case CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116
python -B -X utf8 tools/case_database.py query CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116 --db ../survey.sqlite3
python -B -X utf8 tools/replay_survey.py regression --mode evidence --case test_assignment_v24_r2.AssignmentV24.test_array_all_sources_precede_one_destination_resolution
```

The saved-results CLI and browser select the latest registered review for all four playlists. Supplementary observations retain their original ledger reference. SQLite also keeps the earlier results under their own build hash. A default main replay includes a read-only query command in `saved_evidence.query_argv` in `cases.jsonl` for applicable cases. [Both-platform results and the 222 fixed follow-ups](../../evidence/version-comparison-3.2.0/review-05-03f8e194/README.md)

For a selected main case, `native_playlist_replay` links the saved comparison under the playlist conditions. `registered_followups` links recorded observations under their own conditions, including real GUI runs. An output check using `before_native_stop` compares every displayed row before the recorded Native diagnostic. The stop location and reason have separate checks.

In the case browser, expand **Saved supplementary evidence** under **3.2.0 review-05 · Windows and Linux results**. Use **Formal product regression · saved results** to look up a formal test ID. `recorded_path_only` identifies a location recorded at the time. Rebuild an existing SQLite index from the current files before querying it. [Earlier main replay summary](../../evidence/version-comparison-3.2.0/review-05-current/summary.json)

To register a follow-up, put `main.jsonl`, `syntax.jsonl`, `supplemental.jsonl`, `regression.jsonl`, and the corresponding `native-expectations/` under `evidence/version-comparison-3.2.0/review-05-<identifier>/`. Record the ledger counts and SHA-256 digests, both-host Native comparison counts, registered product digests, and an integer `review_generation` higher than the existing generations in `summary.json`. Start at `2` for the first follow-up. After adding the receipts and sources to the Git index, run `python -B tools/update_survey.py --tracked --database ../survey.sqlite3` as part of integration.

The JSONL files hold the grammar cases, supplementary items and execution modes. Each mode links to its parent items. Open the [survey browser](../../docs/survey-browser.html) to read results by case and version. [Grammar cases](../../cases/syntax.jsonl) · [Supplementary items](../../cases/supplemental-items.jsonl) · [Supplementary modes](../../cases/supplemental-modes.jsonl)

To regenerate both the HTML and a searchable SQLite database from JSON and JSONL, run the following command from the survey root. [Developer guide](../../docs/en/developers.md)

```console
python -B tools/update_survey.py --database ../survey.sqlite3
```

To look up the stop location and observations for each version of a grammar case, run:

```console
python -B tools/case_database.py query GRAMMAR_ABS_BRACKET_20261116 --suite syntax --db ../survey.sqlite3 --json
```

The formal regression playlist requires Python 3.11 or newer and a pyz with a SHA-256 registered in the release inventory. The [release inventory](../../cases/regression-inventories/index.json) identifies the release-specific tests and the matching engine.

When two builds share a version number, `list` shows the full SHA-256 alongside that version. Pass the zipapp for the build you want to `--engine`.

The following figures describe the previous build. Its three source archives contain the zipapp with SHA-256 `2747acdd6dc15bd4081c2a66c6bef67c40e62cd5be187631e14047d8ddbf00e2`. The source ZIP used for the four initial playlists was `3fe1b9b9ceb0ff0ff2b7a144d5551583afd4706e8e41bef7b9a4210907e5b9b9`, with reference GUI tree `6a7711ebb6081386faf9e6cf6f4d0cb88e86eeb032e69264da7a89346ab70e30`. The intermediate source ZIP with updated guides was `2cedefa1a9aacdcea7f3e2357e48b8d894fdc0e62f935b65e7713c7ff8d2dc12`. The distributed source ZIP after the hover correction is `54989d33c4d6e2abce7dfc6e10723113d0b4436a9fcfddb4cf9d08c32a41a734`, with reference GUI tree `fcc2fa4bbcf233ec370ee937e25e4eb381f9d015b875e65dbddefb52c2204132`. A normal `regression --engine` restores all 4,057 files from this distribution. The earlier 4,071-ID click-input build and the 4,098-ID frozen candidate use distinct zipapps. [Replay of the final PyEmuera 3.2.0 pre-release candidate](../../evidence/version-comparison-3.2.0/final-candidate/README.md)

When JSONL is used to read an ERB-observable value, record how the value was obtained. Use the corresponding Native observation under the same conditions for the compatibility verdict. Protocol behavior and loading translation settings are covered by the product regression playlist. Rendering performance measured with the same operations in both engines can be reported separately from compatibility verdicts.

## Focused retesting with another zipapp

The counts shown by `list` describe the cases available for replay. Use the `--engine` and `--output` examples above to run all four playlists. Each focused verdict identifies the zipapp, product source and condition used in that measurement. When referring to an earlier full run, check the measured build hash and the stated reason for retaining each playlist. [Initial full-run records](../../evidence/version-comparison-3.2.0/final-candidate/summary.json) · [Initial exceptions and their follow-ups](../../evidence/version-comparison-3.2.0/final-candidate/initial-failures.json)

The default main playlist uses the restored input conditions in [recovered.jsonl](../fixtures/main/recovered.jsonl). Each omitted fixture is checked against its historical digest. Its restored condition has a separate identity. The saved version replay continues to use its own fixture.

The Windows replay covered 19 cases from the external scalar tests. For 17 cases, build `6c2a940d` matched the recorded values under one input condition per case. Fourteen of these cases have a second condition with no verdict. For the two GETNUM cases, build `42d69048` used the original CSV filenames and matched all four recorded lines up to `INPUT`. The input tape ends there. [Case results and build hashes](../../evidence/review05-external-scalar-subset/index.json)
