# CONVERT state after invalid radix

[日本語](README.ja.md)

Follow-up to `CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116`. The historical verdict remains `blocked`. This run adds a pre-error marker and one `WAIT` to the [corrected fixture](../paired-launch-replays-20261127/verified-followups/CONVERT_EXPLORATORY_OUTPUTLOG_GATE_20261116/ERB/SLICE_RADIX.ERB). All engines stopped at line 11. The controlled input is one Enter. Native used twice-read debugger variables on an isolated Windows desktop. The PyEmuera probes read VM state after catching the runtime error.

| Engine | A:0 | B:0 | RESULT:0 | RESULTS:0 |
|---|---:|---:|---:|---|
| Emuera1824+v24 | 1 | 2 | 777 | SENTINEL |
| PyEmuera 3.0.0 | 2 | 12 | 777 | SENTINEL |
| PyEmuera 3.1.0.dev1 (7163b50d) | 1 | 2 | 777 | SENTINEL |

[Comparison with file hashes](readback.json) · [Fixture](native/game/ERB/SLICE_RADIX.ERB) · [Native query 1](native/debugger-query-1.txt) · [Native query 2](native/debugger-query-2.txt) · [3.0.0 receipt](public/result.json) · [3.1.0 receipt](candidate/result.json)

The Native launcher returned successfully after capture, but the caller read the wrong receipt level before serialization. The two raw debugger outputs were checked independently. Native natural exit is outside this observation. Supply the exact engine files; their SHA-256 pins are checked by the replay script. The Native arm uses the existing Windows harness.

```text
python -B evidence/convert-postfatal-followup-20261201/replay.py public <3.0.0.pyz> <new-output-directory>
python -B evidence/convert-postfatal-followup-20261201/replay.py candidate <3.1.0.dev1.pyz> <new-output-directory>
python -B evidence/convert-postfatal-followup-20261201/replay.py native <Emuera1824+v24.exe> <new-output-directory> --lock-dir <existing-shared-lock-directory>
```
