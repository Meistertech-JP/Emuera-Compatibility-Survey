# INRANGECARRAY character-slice comparison

[日本語](README.ja.md)

REQ1739 (expression) and REQ2514 (statement) use four characters with CFLAG values `[1,2,1,0]`. The same four cases per invocation form ran on Emuera1824+v24, PyEmuera 3.0.0, and PyEmuera 3.1.0.dev1 on Windows, for 24 runs. The lower and upper value arguments were 1 and 2.

| Index interval | Emuera1824+v24 | PyEmuera 3.0.0 | PyEmuera 3.1.0.dev1 |
| --- | --- | --- | --- |
| Empty `[2,2)` | 0 and continues | 0 and continues | 0 and continues |
| Reversed `[3,1)` | 0 and continues | Stops at line 14 | 0 and continues |
| Negative start `[-1,4)` | Stops at line 14 | Stops at line 14 | Stops at line 14 |
| Past the end `[0,5)` | Stops at line 14 | Stops at line 14 | Stops at line 14 |

On continuation, the expression preserved RESULT at 777 and the statement stored 0 in RESULT. Both preserved the RESULTS sentinel. Diagnostics established the stop location. The scope covers execution through the last logged observation. The harness launched Native on a separate desktop, sent no input, and terminated its own process after capturing the log. Historical verdicts are preserved.

From the parent directory, verify the saved evidence offline.

```text
python -I -B replay-inrangecarray-size4.py inrangecarray-size4-replay-02 --verify
```

For a new run on Windows, supply a new output directory, the pinned survey and Native ZIPs, the pinned public and development pyz files, and the lock directory shared by test operators on that machine.

```text
python -I -B replay-inrangecarray-size4.py NEW_OUTPUT --survey SURVEY_ZIP --native-archive NATIVE_ZIP --public PUBLIC_PYZ --candidate CANDIDATE_PYZ --lock-dir LOCK_DIR
```

[Engine hashes and case results](readback.json)
