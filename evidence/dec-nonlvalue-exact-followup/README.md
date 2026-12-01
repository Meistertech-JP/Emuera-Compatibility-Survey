# CASE289 observation after a decrement of a non-lvalue

The follow-up `CASE289_DEC_NONLVALUE_NEW_EXACT` used the original input, released WAIT on line 19, and observed the stop at `C=--(A+1)` on line 20. Both isolated Native runs read five variables twice through the debugger. The harness terminated the Native process after capture. Both PyEmuera versions read the corresponding variables from the stopped VM.

The original `CASE289_ABORT_DEC_NONLVALUE_RAW_TEXT_SERIALIZATION` stopped before WAIT was released. Its historical verdict remains `blocked`. The ERB output after the fatal line and the final OUTPUTLOG remained unreached in the follow-up.

From the root of the extracted survey, verify the saved fixture, logs and comparison offline.

```text
python -I -B evidence/dec-nonlvalue-exact-followup/replay.py
```

To replay Native under Windows, supply the pinned Emuera1824+v24 executable, the directory for the shared lock, and a new output path. GUI input runs on an isolated desktop. Use `--public` or `--candidate` to replay the VM observation with the corresponding hash-checked PyEmuera version. The candidate option accepts the archived build `806a53a8…`.

```text
python -I -B evidence/dec-nonlvalue-exact-followup/replay.py --native EMUERA.exe --lock-dir SHARED_LOCK --out NEW_NATIVE_OUTPUT
python -I -B evidence/dec-nonlvalue-exact-followup/replay.py --public PYEMUERA_3_0_0.pyz --out NEW_PYEMUERA_OUTPUT
```
