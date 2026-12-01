# Readback for 264 shared-input cases

Open a scenario’s evidence section to reach its case in the [index](index.json). The index identifies the receipt, its case pointer, the historical verdict and the observation scope.

- For 237 cases, archived receipts bind the inputs and the replay matches the original PyEmuera 3.0.0 exit code, stdout and stderr.
- Four character-array cases reproduce the archived exit code and streams. The archived CLI invocation has no engine or input hashes.
- For 23 cases, the archived invocation gives arguments but has no engine or input hashes.
- The two TRY cases use a shared TRYCCALL parser-guard observation. Their respective spellings were not run separately in this fixture.

Run from the extracted survey root with Python 3.10 or later.

```console
python -B evidence/shared-run-readback-20261127/verify.py
python -B evidence/shared-run-readback-20261127/verify.py --case INITRAND260_negative_index
```

The tool validates and shows saved case receipts. See the associated receipt for the input and output hashes, arguments and observed conditions.

## New observations for the 23 cases with invocation-only provenance

The [new evidence](invocation-reobservations.json) records 11 CLI runs each on 3.0.0 and the 3.1.0 candidate. All 3.0.0 runs reproduce the archived exit status and byte streams. The 3.1.0 candidate matches the saved Native numerical markers in 14 cases and the missing-sprite return value and continuation in nine. Run IDs, timestamps, and engine hashes apply to these new observations.

### CLI standard output and error

Look up any of the 92 cases in the [replay index](cli-streams.json). Each ID in a case’s `runs` list leads to inputs, arguments, exit codes, stdout and stderr for both PyEmuera versions. Paths are relative to the ZIP root. The output uses CP932. The 14 added files were captured from the pinned PyEmuera builds and match the saved output hashes. See each case’s comparison record for the Native observation and historical verdict.

The same index links the inputs, CLI streams from both builds, and archived Native logs for 64 string-array search conditions.

For 25 more paired cases, the index links the saved Native log and the CLI inputs, exit codes, streams and available internal logs. Each output record specifies its encoding.

Four string comparisons include both CLI outputs and references to the saved Native screen and configuration.

Two corrupt-save cases include 3.1.0.dev1 runs with Native text and PyEmuera JSON seeds, compared against the corresponding archived Native and 3.0.0 logs.
