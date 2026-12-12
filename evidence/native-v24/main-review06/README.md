# Main scenario follow-up

[日本語](README.ja.md)

This follow-up uses Emuera 1.824+v24 to review the 684 main cases left unverified in review-05. The original 2,898 cases, condition keys and comparison records are preserved. [Original replay receipts](../playlist-replays-review05/README.md)

`cases.jsonl` records the case ID, original gaps, recomparison on both operating systems, condition-specific values and evidence from alternate routes. It retains measured differences even when other observations in the same case are still missing. Original diagnostic messages remain traceable when the stop location and cause agree. [Case records](cases.jsonl) · [Counts and SHA-256 references](summary.json)

The terminal recomparison uses saved execution streams from Windows and Linux. Native observations identify the input and condition under which they were measured. Actual GUI, live clock, text save format and added observer routes carry their own conditions. Linux font differences are identified where the available fonts and measured viewport explain them.

The additional observation archive contains Native output, condition keys, the SHA-256 of each original file and references to both OS capture receipts. Runs with the original scripts compare the full saved transcript or the stop location, reason and all output before the stop. Where `OUTPUTLOG` was inserted before `QUIT`, the receipt records each insertion point and the file hashes before and after the change. Line inputs were posted only to the test process’s input field on its isolated desktop. The receipt records the submitted values and the output after the observed operation. [Additional Native observations and comparison receipts](native-unattended-followup.zip)

Run the following from the Survey root to inspect a case. The command reference also shows these records under “Native-based replay on both operating systems” for each main scenario.

```sh
python -B -X utf8 tools/replay_survey.py main --mode evidence --case UIQUERY237_mousex_expr_normal
```

[Alternate-route evidence](alternate-captures.zip) · [Recomparison receipts](recomparison.zip) · [Offline command reference](../../../docs/survey-browser.html)

Two recovered Native ERBs and replay instructions cover the four pointer coordinate cases. [Pointer replay](pointer-replay/README.md)

The corrupt text `global.sav` runs used the same bytes as Native on both platforms. The transcripts show which variables changed before the error and what happened afterward. The earlier JSON corruption runs are preserved as separate format conditions. [Text save comparison receipts](native-text-global-followup.zip)

The corrected engine's captures on both platforms cover `SWAP` operand types and index evaluation, as well as the corrected stop diagnostics. Restoring the missing `IFCHAIN269` header reproduced the saved Native log. The case view shows the earlier condition results and the engine SHA-256 used for supplemental executions. [Command follow-up comparisons](corrected-command-observations.zip)

For fixtures with a trailing `INPUT` pause, the transcript comparison ends after the target operation and before that input. Timed input receipts compare results and the side effects of default arguments in the actual GUI on both platforms. [Before trailing input](native-before-terminal-input.zip) · [Loop and array observations](native-loop-array-followup.zip) · [Timed input observations](native-timed-tk-followup.zip)

An empty timed integer submission waited until the deadline and resumed with the default value in Native and both reference GUIs. [Empty timed submissions](native-timed-empty-integer-followup.zip)

After `DELDATA` refused to delete a read-only save, a fresh process ran `CHKDATA`. Native and both hosts kept the text slot visible with the same corrupt-file code and reason. The JSON-format check also kept the corrupt slot visible after rejection. [Delete failure and restart observations](read-only-delete-followup.zip)

The save observations cover the global round trip, missing files, negative slot numbers and a directory collision. Each condition identifies the Windows and Linux builds used. [Save state and diagnostic observations](save-state-04-observations.zip)

The inactive key observations bind the original conditions to saved receipts for both hosts. An out-of-range second argument to `COLOR_FROMRGB` stops evaluation before the third argument. The `AWAIT` experiments record the continuation marker, measured wall-clock spans and their difference from the zero-duration control. [Inactive key queries](classic243-inactive-exact-receipts-review06.zip) · [Color argument evaluation](color-argument-order-followup.zip) · [AWAIT timing](await-clock-followup.zip)

The character queries, invalid `CONVERT` radix and `ABS` of the minimum signed 64-bit integer compare the Native stop location, reason and output reached under each condition. [Character operations and expression stops](character-expression-stops-followup.zip)

The `LOADCHARA` receipts identify each storage layout and compare the stop location and diagnostic for two invalid file types. The `PICKUPCHARA` and Unicode observer receipts distinguish continuing branches from diagnostic stops. The HTML conversion and label jump transcripts end before the final wait. [State readbacks](native-state-readback-followup.zip) · [HTML conversion and label jumps](native-html-and-label-followup.zip)

The assignment, exchange and increment/decrement receipts compare diagnostics, evaluation order and selected post-fault variables. Character save and separate-process load receipts compare selected fields that Native reads from the distinct saved representations. [Post-fault state](stopped-state-04-observations.zip) · [Character save and restore](persist-savechara-05-observations.zip)

After restoring typed wait input to the logical history, eight wait and print cases were compared against Native using the recorded inputs. Both hosts reproduced the saved history through the target marker. Other receipts cover range queries, loop-condition evaluation, `THROW`, `UNICODEBYTE` on an empty string, and a single-choice `DATALIST`. [Wait input replay](wait-original-after-repair.zip) · [Loops and range queries](loop-and-range-followup.zip) · [Diagnostic stops and DATALIST](stop-and-datalist-followup.zip)

The original five `UPCHECK` conditions cover update targets, array boundaries, and `SKIPDISP`. The rename test checks the expansion before the trailing input. The four width-conversion cases compare diagnostics before execution. The `TWAIT 0,1` receipts cover suspension before the next ERB statement and API shutdown on both hosts. [UPCHECK and rename](upcheck-and-rename-followup.zip) · [Width-conversion diagnostics](methodstyle-width-check-06-observations.zip) · [Forced wait](twait-zero-suspension-followup.zip)

Additional records cover normal and debug-mode `ASSERT`, normal-mode debug output, and the visible history at `OUTPUTLOG` before an input. The four CSV tests check both command and expression forms up to the undefined-character diagnostic, including the earlier successful return and argument side effects. [Debug and log observations](disabled-debug-and-log-followup.zip) · [CSV optional arguments](csv-optional-original-stops.zip)

The additional GUI comparisons cover retrying integer input, accepting a dynamic string default, and reading client dimensions. The waiting-print receipts retain each condition separately and mark incomplete cases. Header observations cover both character-save warnings in nonbinary mode and state restoration in binary mode. [Input in Tk](line-input-tk-06-observations.zip) · [Client dimensions](classic243-dimension-scoped.zip) · [Waiting print](printwait-siblings-06-observations.zip) · [Header diagnostics](decl28-header-diagnostics-06-observations.zip)

The wait comparisons include releasing WAITANYKEY without an extra Enter, the 500 ms forced wait, and the two PRINT cases that stop on division by zero. Additional records cover saves, stopped variables, the debug window, and preservation of the output-log target when a write fails. The four invalid RAND arguments include all 625 saved RNG slots at the pre-stop observation points. [Key and timed waits](key-and-timed-wait-followup.zip) · [Waiting print and stop diagnostics](printwait-c15-and-printw01-06-observations.zip) · [Printing, saves and stops](compact-native-observations-06.zip) · [Debug window](debugclear-tk-followup.zip) · [Output-log failures](skip-and-collision-followup.zip) · [RAND state](rand-live-state-platform-complete.zip)

The five client-area cases include Windows and Linux Tk logs for a 760×461 canvas. Six key-query cases compare values, argument evaluation and RESULT in an unfocused Tk window. The two maximum RAND bounds use the original debug launch and compare the result destinations and 625 state words before and after the query. [Client area](fontclient-clientdim-06-observations.zip) · [Unfocused key queries](uiquery237-inactive-tk-25de20c-observations.zip) · [RAND at the maximum bound](rand-maxvalue-platform-result.md)

The active-key cases compare focus transitions, argument evaluation and state preservation. The warm trace records a held Shift+A and its release on both hosts. [Active and held keys](active-warm-06-observations.zip) · [RAND diagnostics and saved state on Windows](rand-live-windows-stop-readback.zip)

For the timed integer retry, the original ERB was recovered separately from its recorded tape. Native and both actual Tk runs rejected ABC and then returned 7. The individual countdown values are retained. [Recovered timed input](tinput-recovered-06-observations.zip)
