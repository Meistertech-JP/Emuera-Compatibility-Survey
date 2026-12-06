# Native-based playlist replays

[日本語](README.ja.md)

Windows and Linux compared PyEmuera 3.2.0 with saved Emuera 1.824+v24 observations. Each comparison used the same artifact on both operating systems. The condition keys and verdicts agreed for each case.

| Playlist | Cases or modes | Match in observed scope | Difference | Unverified |
|---|---:|---:|---:|---:|
| Main scenarios | 2,898 | 1,997 | 25 | 876 |
| Syntax | 114 | 114 | 0 | 0 |
| Supplemental modes | 83 | 83 | 0 | 0 |

Both operating systems replayed all 114 syntax cases and 83 supplemental modes on build `0d22fcfc`. The condition keys, Native expectations and per-observation verdicts agree across the two platforms. [Syntax receipts](../syntax-diagnostics-review05/syntax-replays-0d22fcfc.zip) · [Supplemental receipts](supplemental-replays-0d22fcfc.zip)

The main scenario row counts terminal replays. Retained Tk runs also cover 24 scenarios that remained unverified in the terminal. The runs used the same ERB and configuration and compare returns, state, sampled pixels, or diagnostics at a stop. The Tk collection has 25 matches on the earlier build and two on a corrected build. Three scenarios also matched in the terminal and are counted there. Including those Tk runs gives 2,021 distinct scoped Native matches, 25 differences and 852 unverified cases. [Case IDs and receipts](main.json) · [Tk observation scope](../../review05-graphics-original-tk/README.md)

The initial full run matched 676 cases. The 89 PRINTKD cases compare the entire shared `OUTPUTLOG`, including state markers. The 41 CSV numeric cases use the original ERB, CSV and configuration and compare selected output, argument evaluation order, stop locations and diagnostics recorded in two Native runs. Four additional CSV numeric cases gained checks for their observed output and stop but remain unverified because the original setup did not reach all intended conditions. [PRINTKD evidence](../../printkd212-replay/shared-run.json) · [CSV numeric evidence](../../csvnum-original-results/index.json)

Both operating systems replayed 154 cases with newly bound Native evidence using the same engine artifact and the condition keys from the full run. The follow-up includes 64 FIND, 36 MATCHARRAY, 24 MONEY and 30 CSVTEMPLATEINVOKE cases. [Follow-up receipts for both operating systems](main-followup-f40bb2d9-154.zip)

Candidate `5422d81f` adds 24 compound-assignment cases. The replay compares the entire `OUTPUTLOG` for 20 normal cases and the output before the stop, stop location and diagnostic for four zero-divisor cases. [Compound-assignment evidence](../../compound-248-original-historical/index.json) · [Zero-divisor evidence](../../compound-248-zero-original-historical/index.json)

A targeted follow-up also matched state markers for 16 UCUNIT cases on both systems. The cases use the same ERB and configuration as the saved Native runs. [Native evidence](../../ucunit-gate-charatu-original-historical/index.json) · [Follow-up receipts for both systems](main-ucunit-replays-5422d81f.zip)

A follow-up identified the exact adjacent display rows for 19 wrapped records. One GETSTYLE case compares state markers that the same ERB emits to debug and ordinary output. All 20 cases matched in the observed scope on Windows and Linux. Seven cases remain unverified for ordinary launch because their saved Native values come from the debug console. [Source bindings](main-output-observation-bindings-5422d81f.json) · [Follow-up receipts for both systems](main-output-replays-5422d81f.zip)

Five additional cases compare logical logs, including character conversion, spacing, U+000D, shape representation and returned HTML. Physical alignment and raster drawing need separate observations. [Selected observations](main-logical-output-bindings-5422d81f.json) · [Follow-up receipts for both systems](main-logical-output-replays-5422d81f.zip)

The two SAVETEXT cases now stage the collision directories from the original execution conditions. On both systems the return value was 0, all four arguments were evaluated and RESULTS was preserved, matching Native observations. [Native inputs and observations](../../mixed-text-array-original-historical/index.json) · [Corrected replay receipts](main-savetext-collision-replays-5422d81f.zip)

The shared logs cover 20 VARSET and CVARSET cases, 20 HTML string cases, 18 training cases and four argument evaluation and lookup cases. For HTML strings and training, new Native runs in ordinary and debug modes reproduced the original log bytes. PyEmuera matched the case markers and their order in 62 cases and 100 conditions on both OSes. Native natural exit is outside the observed scope. [Source conditions and logs](main-shared-output-bindings-5422d81f.json) · [Follow-up receipts for both systems](main-shared-output-replays-5422d81f.zip)

Fifteen character-list cases now use the shared execution with all eight original CSV files. The saved runs from both operating systems have byte-identical logs to Native. The follow-up reuses those runs to compare each case’s boundary markers and displayed lines. [CSV and saved-run references](main-printlist-original-csv-bindings-5422d81f.json) · [Per-case comparison receipts](main-printlist-original-csv-replays-5422d81f.zip)

The follow-up adds 33 variadic cases and six increment or decrement cases. Twelve normal variadic cases reuse the saved runs from both operating systems to compare argument order, return values and state. For 21 stopping cases, Native ordinary and debug runs anchor the full marker sequence before the stop, the source location and the diagnostic reason. The fixed engine matched on both operating systems. Six increment and decrement cases were replayed against the corresponding Native records. [Source bindings](main-variadic261-native-bindings-5422d81f.json) · [Normal cases](main-variadic261-values-replays-5422d81f.zip) · [Stops and increment or decrement cases](main-variadic261-stops-replays-5422d81f.zip)

The full replay of `d1ee5355` matched 1,013 cases. The follow-up for `PRINTDWEMPTY01` and `PRINTDWSPACE01` used the original ERB and configuration with one Enter. The entire `OUTPUTLOG`, including the post-wait marker, was byte-identical to the saved Native output on both operating systems. [Replay receipts](main-printdw-replays-d1ee5355.zip) · [Output logs from both operating systems](main-printdw-outputlogs-d1ee5355.zip)

The shared-run follow-up adds 215 cases. Native ordinary and, where required, debug runs reproduced the saved logs for the same input. The comparison reused the saved PyEmuera logs from both operating systems and checked the selected output, return values, state and evaluation order for each case. The cases cover expression values, compound operations, button output, display, CSV and configuration queries, character conversion, and data display. [Evidence for 181 cases](main-original-observation-recomparison-d1ee5355-bindings.json) · [Evidence for 23 cases](main-original-observation-recomparison-23-d1ee5355-bindings.json) · [Evidence for 11 cases](main-original-observation-recomparison-11-d1ee5355-bindings.json)

The same procedure covers 92 more cases. The `>=` and `<=` string comparisons were checked for return values and side-effect order using both their dedicated inputs and the shared operator input. The additional observations cover string and array searches, saved-character queries, display settings, calls, and skip state. [Evidence for 92 cases](main-original-observation-recomparison-92-d1ee5355-bindings.json)

The next follow-up binds 121 cases to saved Native outputs. The case-specific observations include assignments, integer and bitwise operations, save and load operations, transitions, skip behavior, the CP932 length functions, and string slicing. The AWAIT cases compare continuation output. They do not measure wait duration. [Evidence for 121 cases](main-original-observation-recomparison-121-d1ee5355-bindings.json)

The next 101 cases compare Native output with the saved runs on both platforms. The observations cover arithmetic, bit operations, argument order, saved-character operations, and text and image queries. The graphics cases compare the script's logged return values, state and sampled pixels. GUI presentation and timer progression are outside that scope. [Evidence for 101 cases](main-original-observation-recomparison-101-d1ee5355-bindings.json)

Candidate `19383182` adds eight argument-boundary cases and 14 TRYLIST cases. The archived Native logs, inputs and configuration anchor 44 ordinary and debug conditions on Windows and Linux. All 22 cases matched in the observed scope, covering the state after the target, reached points and the recorded evaluation order. [Comparison receipts for both operating systems](main-argbound246-trylist-19383182.zip)

The same candidate matches 47 additional cases in 73 distinct case and condition pairs on each OS. Identical launch conditions reuse a process capture. The archived records cover BAR and HTML guards, SAVENOS, call and loop boundaries, and graphics and font-style return values. The 17 cases with a diagnostic include 16 numbered stops and one script-end diagnostic without a line number. [Archived Native inputs and logs](../../paired-launch-replays-20261127/index.json) · [BAR, HTML and SAVENOS launch receipts](../../barhtml-savenos-original-conditions/index.json) · [Comparison receipts](main-archived-conditions-19383182.zip)

The 20 DISPLAYLINES cases use one shared input under its original ERB filename. Both OSes matched the retained `OUTPUTLOG` lines and state for 14 completed cases and the pre-stop output and diagnostic for the terminal DRAWLINEFORM case. In cases 13, 14, 15, 17 and 18, `LINECOUNT` and the recorded variables match. Differences in the display rows remain unclassified, so those five cases remain unverified. [Archived Native input and display history](../../shared-original-launches/index.json) · [Comparison receipts](main-displaylines202-19383182.zip)

A separate real-Tk run using the same five cases matched the archived Native display rows on Windows. On Linux, measured advances of the selected fallback font account for the observed rule lengths and wrap positions. The five terminal replay conditions remain unverified. [Real-Tk observations and measurements](../../review05-displaylines-tk/README.md)

Two GCLEAR cases and one GQUERY230 case match the retained Native diagnostics, values or evaluation order on both systems using the original ERB filenames and settings. A separate real-Tk comparison covers 27 GUI conditions, including graphics and sprite operations. [Terminal receipts](main-graphics-cli-19383182.zip) · [Real-Tk observations](../../review05-graphics-original-tk/README.md)

Candidate `7c93d0a3` replays nine cases on both systems, covering both forms of `ENCODETOUNI`, expression results followed by a marker, and `PRINT_PALAM`. Six more cases compare retained logs from both systems with the Native originals, including the warnings and the completion marker. [Terminal receipts](main-displays-and-scalars-7c93d0a3.zip) · [Retained warning-log comparisons](main-warning-log-sha-confirmation-d1ee5355.zip) · [Real-Tk observations](../../review05-display-and-scalar-stops/README.md)

The 13 declaration-load cases compare the Native warning location and reason and confirm that loading stops. The three `REF` cases were run on `7c93d0a3` and also compare the printed declaration and stop notice. Ten more cases use the hash-checked stdout and stderr from the saved runs of `d1ee5355` on both systems. [REF receipts](main-ref-load-stops-7c93d0a3.zip) · [Preserved declaration receipts](main-declaration-load-stops-d1ee5355.zip)

For the 18 `ADDSPCHARA` cases, Native ordinary and debug launches reproduced the same saved log. Retained logs from `d1ee5355` on both operating systems matched the recorded state and results for each case. The comparison joins the two display rows of O14 without removing spaces. [Comparison receipts](main-addspchara215-d1ee5355.zip) · [Logs and Native observation receipt](main-addspchara215-d1ee5355-readbacks.zip)

The 52 `PRINTDATA` family cases reuse both operating systems’ retained output from `d1ee5355` to compare execution order, state, stop locations and diagnostics. The seven wait cases replay one archived Enter on `7c93d0a3` and compare the game log for the state and completion markers after the wait. Wait duration is outside the comparison scope. [52 preserved comparisons](main-printdata-d1ee5355.zip) · [Retained streams](main-printdata-d1ee5355-readbacks.zip) · [Seven wait comparisons](main-printdata-wait-7c93d0a3.zip) · [Post-wait logs](main-printdata-wait-7c93d0a3-readbacks.zip)

The 19 MATH254 cases compare numeric results, evaluation order, state or diagnostic stops using retained output from both platforms. Twelve GETCONFIG, GETCONFIGS and STRJOIN error cases compare the evaluation order and selected variables through the diagnostic stop on the current candidate. [MATH254 comparisons](main-math254-d1ee5355.zip) · [Retained streams](main-math254-d1ee5355-readbacks.zip) · [Stopped-state method](stopped-state/README.md) · [Dual-platform stop comparisons](main-stopped-slots-adapter-7c93d0a3.zip) · [Stopped-state captures](main-stopped-slots-adapter-7c93d0a3-readbacks.zip)

Each case receipt identifies its engine by SHA-256. Unverified cases include missing Native observations, unmatched input or launch modes, and output differences whose comparison conditions remain incomplete. The targeted review of 222 cases also uses individual procedures and saved evidence for GUI, clocks and side effects before a stop.

The ten `REFCOMMAND210` cases compare two completed controls and eight diagnostic stops. Fourteen more cases compare complete saved `OUTPUTLOG` records for loops, Unicode, self-copy, character-array search, substring boundaries and text-file loading. These logs were captured before the Native test process was closed. [REF command comparisons](main-refcommand210-d1ee5355.zip) · [Boundary comparisons](main-boundary-logs-d1ee5355.zip) · [Native boundary logs](main-boundary-logs-native-v24.zip)

Saved Native and PyEmuera runs support 39 further cases. Eleven compare all output through a pre-input diagnostic stop, including location and reason. Twenty-eight compare the entire log saved before the input prompt. Later input and process exit are outside that log’s scope. The reference was re-observed under the restored filenames for twenty launch conditions and reproduced the archived log bytes. [Diagnostic comparisons](main-paired42-stops-d1ee5355.zip) · [Pre-input log comparisons](main-paired42-before-input-d1ee5355.zip) · [Native logs under restored filenames](main-paired42-native-aliases.zip)

All three compatibility playlists were replayed on both operating systems with candidate `33617cad`. Thirty Windows cases with a temporary file sharing error or timeout were retried serially. Condition keys, Native source references, and individual observation verdicts agree across the two systems. The 1,064 unverified main scenarios include conditions lacking sufficient Native evidence. [Comparison inputs and totals](review05-33617cad-playlist-summary.json) · [Case receipts](review05-33617cad-playlist-receipts.zip)

Both operating systems compared build `d2b51eeb` against saved Native Emuera logs for 43 assignment operator cases. Twenty-two used the existing replay conditions and 21 used the original ERB and ERH file names. Thirty-three cases matched within the observed scope. The other 10 stopped at the same source location and differed in the diagnostic reason or loader warning. For the nine cases that completed normally, the comparison used the complete saved output logs. [Native logs and inputs](../../operator264-265-historical/index.json) · [Comparison and saved output on both systems](operators264-265-d2b51eeb.zip)

The corrected build `0d22fcfc` matched all 43 cases on both operating systems, including stop locations and diagnostics. The 10 earlier diagnostic differences were also observed when replaying the same inputs on the Windows 3.1.0 release. [Corrected build receipts](operators264-265-0d22fcfc.zip) · [3.1.0 comparison](operators264-265-release310-version-check.json)

For 43 string cases, the recorded input files matched the replay inputs. The retained Native logs and both platform captures from build `d1ee5355` matched the evaluation order and before-and-after state in 37 cases. The other six matched state before the stop, the stop location and its diagnostic reason. [Per-case string comparison](main-string-retained43-d1ee5355.zip)

The original inputs for 14 more assignment cases were replayed on both operating systems with build `0d22fcfc`. The ordered markers before the stop, the stop location and its diagnostic reason matched Native. [Per-case assignment comparison](operator263-0d22fcfc.zip)

Both operating systems replayed all 2,898 main scenarios with build `0d22fcfc`. The condition keys and per-observation verdicts agreed. A follow-up compared saved streams from the same run for 22 more cases. It covered argument evaluation and the stop when a CSV lookup references an undefined character, Unicode text, branches selected by SELECTCASE, and display-buffer return values. [Full replay comparisons](main-replays-0d22fcfc.zip) · [Follow-up comparisons](main-retained-22-0d22fcfc.zip) · [Follow-up streams and sources](main-retained-22-streams-0d22fcfc.zip)

The original inputs for eight more Unicode cases reproduced the archived Native logs byte for byte. Build `0d22fcfc` matched six within the observed scope and differed in the displayed diagnostics for the two empty-string `UNICODEBYTE` cases. Build `657d600e` matched the pre-stop state, stop line, exception type, text and parameter name on both platforms. [Eight Native reruns and comparisons before the fix](main-ucunit8-original-0d22fcfc.zip) · [Two cases after the fix](main-unicodebyte2-657d600e.zip)

Both platforms replayed 58 CSV cases under their original ERB and CSV filenames. Thirty-three matched. Twenty-four differed in the spacing of the terminal's log-save notice, and one differed because the Native saved log wrapped 33 lines. All 58 matched the indexed script output, and the stopping location and reason matched in all 54 diagnostic stops. The complete-output verdict retains the differences. [Case results and output on both platforms](main-csv-restored58-0d22fcfc.zip) · [Original filenames and Native evidence](main-csv-restored58-sources.zip)

Both operating systems replayed the 29 affected conditions across 23 cases with build `657d600e`. The comparison agreed for every observation on both platforms. Twenty cases matched within the observed scope. Three cases remain unverified because some conditions lack the necessary Native observations. [Per-case comparisons on both platforms](main-unicodebyte-affected23-657d600e.zip)

Replaying the 25 CSV presentation differences on Windows with the same build and `--ambiguous-width 2` matched the Native output for all 24 cases with spacing differences in the log-save notice. The case with line wrapping in the Native saved log still differed. All 25 presentation differences remain under the default replay settings.

Of the 4,248 product regression tests run against the same build, 4,237 passed and 11 were skipped on Windows, and 4,222 passed and 26 were skipped on Linux. Both platforms reported zero failures and errors. The test skipped in both standard runs passed when run separately on Windows with its Native-window check enabled. [Per-test results and execution conditions](../../version-comparison-3.2.0/review05-657d600e-formal/summary.json)

Six diagnostic-stop cases for JUMP, JUMPFORM, GOTOFORM and TRYCCALL replayed on both platforms with their original `SEARCHBOUND01.ERB` filename, contents and configuration. All six matched Native evaluation order, pre-stop values, the file and line, and the diagnostic reason. The comparison covers the stop and its preceding script output. [Receipts for both platforms](main-boundary242-restored6-657d600e.zip) · [Earlier comparison conditions](main-boundary242-restored6-previous-contracts.jsonl)

For the CSV case with wrapped saved output, the Windows reference GUI matched the original Native log byte for byte. Tk on Linux selected a fallback font, and the log wrapped at different positions. The record includes both raw logs, measured text widths and the line mapping. [Real GUI comparison](csv-outputlog-tk-657d600e/README.md)

Both platforms ran eight background operations in real Tk using the original inputs. Every saved `OUTPUTLOG` matched Native byte for byte. State markers matched on both platforms for five display cases. All display rows matched on Windows. Linux differed in the wrap positions and in the number of characters used to fill the width of separator lines. The evidence includes the raw logs and actual Tk measurement responses. [Background and display comparisons](../../review05-uiquery-display-original-tk/README.md)

The normal reference GUI startup replayed three unfocused input and window-state cases and two window-size cases. With the original 760 × 461 pixel drawing area, all five saved logs matched Native byte for byte on both platforms. [Input-state and viewport comparisons](../../review05-passive-input-viewport-tk/README.md)

- [Main scenario record and SHA-256](main.json) · [Per-case receipts for both operating systems](main-replays-d1ee5355.zip)
- [Supplemental record and SHA-256](supplemental.json) · [Per-mode receipts for both operating systems](supplemental-replays-d1ee5355.zip)
- [Syntax evidence](../syntax-diagnostics-review05/README.md)

```console
python -B tools/replay_survey.py main --engine /path/to/PyEmuera.pyz --output main-replay
python -B tools/replay_survey.py supplemental --engine /path/to/PyEmuera.pyz --output supplemental-replay
```
