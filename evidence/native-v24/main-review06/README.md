# Main scenario follow-up

[日本語](README.ja.md)

This follow-up uses Emuera 1.824+v24 to review the 684 main cases left unverified in review-05. The original 2,898 cases, condition keys and comparison records are preserved. [Original replay receipts](../playlist-replays-review05/README.md)

`cases.jsonl` records the case ID, original gaps, recomparison on both operating systems, condition-specific values and evidence from alternate routes. It retains measured differences even when other observations in the same case are still missing. Original diagnostic messages remain traceable when the stop location and cause agree. [Case records](cases.jsonl) · [Counts and SHA-256 references](summary.json)

The terminal recomparison uses saved execution streams from Windows and Linux. Native observations identify the input and condition under which they were measured. Actual GUI, live clock, text save format and added observer routes carry their own conditions. Linux font differences are identified where the available fonts and measured viewport explain them.

Run the following from the Survey root to inspect a case. The command reference also shows these records under “Native-based replay on both operating systems” for each main scenario.

```sh
python -B -X utf8 tools/replay_survey.py main --mode evidence --case UIQUERY237_mousex_expr_normal
```

[Alternate-route evidence](alternate-captures.zip) · [Recomparison receipts](recomparison.zip) · [Offline command reference](../../../docs/survey-browser.html)
