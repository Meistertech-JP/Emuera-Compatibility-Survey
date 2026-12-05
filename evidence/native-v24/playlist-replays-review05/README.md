# Native-based playlist replays

[日本語](README.ja.md)

Windows and Linux ran the same PyEmuera 3.2.0 artifact against saved Emuera 1.824+v24 observations. Every case had the same condition keys and verdict on both operating systems.

| Playlist | Cases or modes | Match in observed scope | Difference | Unverified |
|---|---:|---:|---:|---:|
| Main scenarios | 2,898 | 676 | 0 | 2,222 |
| Syntax | 114 | 114 | 0 | 0 |
| Supplemental modes | 83 | 83 | 0 | 0 |

The main playlist verified 130 more cases than the preceding Windows run. The 89 PRINTKD cases compare the entire shared `OUTPUTLOG`, including state markers. The 41 CSV numeric cases use the original ERB, CSV and configuration and compare selected output, argument evaluation order, stop locations and diagnostics recorded in two Native runs. Four additional CSV numeric cases gained checks for their observed output and stop but remain unverified because the original setup did not reach all intended conditions. [PRINTKD evidence](../../printkd212-replay/shared-run.json) · [CSV numeric evidence](../../csvnum-original-results/index.json)

The 2,222 unverified cases reflect the evidence this replay driver can bind to exact execution conditions across the main playlist. The targeted review of 222 cases also uses individual procedures and saved evidence for GUI, clocks and side effects before a stop.

- [Main scenario record and SHA-256](main.json) · [Per-case receipts for both operating systems](main-replays-f40bb2d9.zip)
- [Supplemental record and SHA-256](supplemental.json) · [Per-mode receipts for both operating systems](supplemental-replays-f40bb2d9.zip)
- [Syntax evidence](../syntax-diagnostics-review05/README.md)

```console
python -B tools/replay_survey.py main --engine /path/to/PyEmuera.pyz --output main-replay
python -B tools/replay_survey.py supplemental --engine /path/to/PyEmuera.pyz --output supplemental-replay
```
