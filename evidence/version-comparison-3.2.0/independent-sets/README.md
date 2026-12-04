# Independent followups and bundled harness comparisons

[日本語](README.ja.md) · [Version comparison](../README.md)

On Windows, PyEmuera 3.1.0 and the 3.2.0 candidate ran 129 new paired conditions in 258 processes. Another 18 conditions use existing main-run receipts. The 157 source references resolve to 147 distinct conditions. All 4,082 entries in the v1.1.0 historical run index refer to 1,324 of the 2,898 main scenario IDs. Some followups below have their own identifiers, use different command lines or read state directly from the VM. [Counts and both engine hashes](summary.json) · [Per-condition inputs, observations and receipt keys](conditions.jsonl)

| Additional measurements | Pairs | Observed on both builds |
| --- | ---: | --- |
| Bundled harnesses and boundary fixtures | 99 | 80 graphics CLI conditions, eight requirement boundaries, seven local input or stop cases, three expression batches or individual inputs, and one CSV condition. Three expression IDs outside the catalog returned −1 for the STRFIND and STRFINDU empty-at-end probes, and `-0015` for TOSTR. |
| Arrays and ColorMatrix | 15 | The scalar and whole-array controls returned 77 and 31. Uncreated images yielded 0 and −1. Two ordinary array reads stopped at line 5. Two matrix probes stopped with `E_INDEX`. Eight stopped with `E_UNSUPPORTED` before a pixel could be read. |
| CONVERT post-fatal and Unicode result preservation | 2 | After `E_ARGUMENT` at line 11, the VM exposed A=1, B=2, RESULT=777 and RESULTS=SENTINEL. The Unicode observer emitted all nine archived lines across four extracts and completion. |
| GSETPEN | 4 | Expression and command forms both stopped at line 21 with `E_UNSUPPORTED` for two arguments, and line 9 with `E_ARGUMENT` for three. The resulting pen state was unobserved. |
| CHARQUERY226 | 5 | One registry process per build checked five CHKCHARADATA and six FIND_CHARADATA source lines. Both names were registered as commands. The standalone probe and control initially stopped with `E_NO_CSV` under the documented directory layout. Adding an empty CSV directory allowed both fixtures to reach `D02=0\|1226\|-2226`, `S02=S0\|S1\|S2\|S3` and `DONE226`. One existing main receipt covers the original shared ERB for all 11 conditions. |
| Earlier successor CLI conditions | 4 | Ran the CONVERT and Unicode successors and the SAVEVAR and LOADVAR stopping boundaries with `--renderer stream --no-wait`. Post-command save observations remain unavailable. |

Ten new pairs agreed on exit, streams and generated files. In 104 pairs, only timestamped OUTPUTLOG names and the corresponding index entries differed. Content, sequence and size agreed. All 15 array pairs agreed on stdout and stderr bytes, exit, completion, observed values and diagnostic code, text, file and line. The session reports retain each build's own version, timestamps and RNG state. [Original array fixtures and archived Native observations](../../array-and-colormatrix-20261201/README.md)

Historical outcomes can differ from both tested builds. For example, the two malformed REQ1539 saves returned check value 4 and completed, with a different diagnostic message from the archived build. Of the 94 graphics references across historical builds, 50 had a different exit status from both tested builds. The table covers the listed executable conditions. No new Native GUI or pixel capture was performed.

Each record provides the source collection and condition in `labels`, its executable inputs in `recipe`, and its observations in `readbacks`. Retrieve new outputs and generated inputs from `bytes/<SHA-256>` in the additional archive. Existing fixture paths are relative to the survey root. Look up main-run keys in the parent archive's `pairs.jsonl`. The additional archive includes the Python observer used for VM and registry queries. [Additional archive](executions.zip) · [Main archive](../executions.zip)

From the survey root, verify the inputs, raw receipts, comparison fields and selected observations with the following command.

```console
python -B -S evidence/version-comparison-3.2.0/independent-sets/verify.py
```
