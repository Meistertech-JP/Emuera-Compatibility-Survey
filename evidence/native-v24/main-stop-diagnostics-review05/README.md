# Stop diagnostics in the main scenarios

[日本語](README.ja.md)

This replay checks the stop location and diagnostic text against the saved Emuera 1.824+v24 transcript for the same input in 199 main scenarios. The evidence references pin the file SHA-256 and line number. The comparison removes Native's log prefix, `エラー内容：`, and compares the remaining text verbatim, including spaces.

On Windows, diagnostic text differed in 23 cases with the earlier zipapp `e994fe63…`. The revised zipapp `6c10574b…` matched the Native stop location and diagnostic text in all 199 cases on both Windows and Linux. In 177 cases, the selected output lines matched as well. For the other 22 cases, load warnings or output lines still require verification. Both systems returned the same comparison results.

[Windows case results](windows-cases.jsonl) · [Linux case results](linux-cases.jsonl) · [Environment, SHA-256 and counts](summary.json)

Run the command from the repository root to compare a selected case with its saved Native transcript. To select all 199 cases, repeat `--case` with each `id` in the case results.

```console
python -B -X utf8 tools/replay_survey.py main --engine ../PyEmuera.pyz --output ../main-stop-replay --case CARRAY_CURRENT_MAXCARRAY_CMD_END_OVERRUN_20261115
```
