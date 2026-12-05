# Native-based playlist replays

[日本語](README.ja.md)

Windows and Linux ran the same PyEmuera 3.2.0 artifact against saved Emuera 1.824+v24 observations. Every case had the same condition keys and verdict on both operating systems.

| Playlist | Cases or modes | Match in observed scope | Difference | Unverified |
|---|---:|---:|---:|---:|
| Main scenarios | 2,898 | 830 | 0 | 2,068 |
| Syntax | 114 | 114 | 0 | 0 |
| Supplemental modes | 83 | 83 | 0 | 0 |

The initial full run matched 676 cases. The 89 PRINTKD cases compare the entire shared `OUTPUTLOG`, including state markers. The 41 CSV numeric cases use the original ERB, CSV and configuration and compare selected output, argument evaluation order, stop locations and diagnostics recorded in two Native runs. Four additional CSV numeric cases gained checks for their observed output and stop but remain unverified because the original setup did not reach all intended conditions. [PRINTKD evidence](../../printkd212-replay/shared-run.json) · [CSV numeric evidence](../../csvnum-original-results/index.json)

Both operating systems replayed 154 cases with newly bound Native evidence using the same engine artifact and the condition keys from the full run. The follow-up includes 64 FIND, 36 MATCHARRAY, 24 MONEY and 30 CSVTEMPLATEINVOKE cases. [Follow-up receipts for both operating systems](main-followup-f40bb2d9-154.zip)

The 2,068 unverified cases still require observations bound to their execution conditions. The targeted review of 222 cases also uses individual procedures and saved evidence for GUI, clocks and side effects before a stop.

- [Main scenario record and SHA-256](main.json) · [Per-case receipts for both operating systems](main-replays-f40bb2d9.zip)
- [Supplemental record and SHA-256](supplemental.json) · [Per-mode receipts for both operating systems](supplemental-replays-f40bb2d9.zip)
- [Syntax evidence](../syntax-diagnostics-review05/README.md)

```console
python -B tools/replay_survey.py main --engine /path/to/PyEmuera.pyz --output main-replay
python -B tools/replay_survey.py supplemental --engine /path/to/PyEmuera.pyz --output supplemental-replay
```
