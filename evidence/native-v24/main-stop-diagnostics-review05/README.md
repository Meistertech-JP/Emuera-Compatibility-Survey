# Stop diagnostics in the main scenarios

[日本語](README.ja.md)

This replay checks the stop location and diagnostic text against the saved Emuera 1.824+v24 transcript for the same input in 199 main scenarios. The evidence references pin the file SHA-256 and line number. The comparison removes Native's log prefix, `エラー内容：`, and compares the remaining text verbatim, including spaces.

On Windows, diagnostic text differed in 23 cases with the earlier zipapp `e994fe63…`. The revised zipapp `6c10574b…` matched the Native stop location and diagnostic text in all 199 cases on both Windows and Linux. The first comparison also matched the selected output in 177 cases.

For 13 of the remaining cases, the ERB fixture establishes that each selected `PRINTFORML` produces one logical line. The comparator joins the two specified Native display rows and preserves every space. All 30 affected output lines match on both systems, bringing the count to 190. [Wrap comparison results](confirmed-wraps.jsonl)

For the remaining nine cases, the comparison includes the load warning and its ERB source line. With the REF type and rank warnings fixed, zipapp `efe39c0c…` matched all nine cases from warning to stop on Windows and Linux. The 190 matches above were recorded with the earlier build. [Load warning comparison results](confirmed-load-warnings.jsonl)

[Windows case results](windows-cases.jsonl) · [Linux case results](linux-cases.jsonl) · [Environment, SHA-256 and counts](summary.json)

Run the command from the repository root to compare a selected case with its saved Native transcript. To select all 199 cases, repeat `--case` with each `id` in the case results.

```console
python -B -X utf8 tools/replay_survey.py main --engine ../PyEmuera.pyz --output ../main-stop-replay --case CARRAY_CURRENT_MAXCARRAY_CMD_END_OVERRUN_20261115
```
