# emuera-rs v0.2.2

[日本語](README.ja.md)

| Candidate | Matching observations | Differences | Unverified | Execution or observation unavailable |
| --- | ---: | ---: | ---: | ---: |
| emuera-rs v0.2.2, official Linux x64 CLI | 2,515 | 416 | 81 | 83 |

The [case ledger](case-results.csv) covers 3,095 Survey IDs: 2,898 main, 114 syntax and 83 supplemental. The reference is Windows Emuera 1.824+v24 without EM/EE. The measurement used the frozen Survey input revision `70520264a5099e5fd83a71cf0f4aca5db7a636cd`. It is not a measurement of the public 1.3.0 checkout or a claim about any later 1.5.0 snapshot. This comparison does not release the frozen Survey checkout.

## Comparison rules

Cases are keyed by suite and ID; an ID can require several conditions. Bind the ERB/CSV/configuration, input sequence and observation scope before comparing an output to the Native reference. An adapter can deliver the same inputs and expose comparable output channels. It must not rewrite the fixture, synthesize unobserved state or turn a missing observation into an agreement.

- **Matching:** All applicable conditions match the required observations. This is not an exhaustive claim about the command.
- **Different:** A comparable observation under at least one condition differs. The total includes differences in diagnostics, display and CLI input handling as well as differences in ERB behavior.
- **Unverified:** A required observation is missing, not comparable or not bound to the same condition.
- **Execution or observation unavailable:** The recorded Linux CLI route could not execute or expose the required observations for the case. This is separate from an observed difference. It does not characterize other frontends.

The CLI JSON, genuine `emuera.log` and diagnostics are separate channels. Preserve whitespace and line order; normalize transport line endings where the Survey rule allows it. Only use a logical join for a case whose recorded predicate explicitly permits it. Do not substitute CLI state printed before a stop for a variable inspected at the stop, or virtual wait for a wall-clock measurement. Mode- or fixture-changing control trials stay separate.

## Reproduction

1. Obtain the official Linux x64 archive from the [v0.2.2 release](https://github.com/shihou1115/emuera-rs/releases/tag/v0.2.2). Its SHA-256 is `4306ebbec6e5d8fde7777c6afcb1ff2d1e8d829f55763c7bfa2c1b2dc8a200cd`. Extract it and keep the original `emuera-cli`. The scripts verify its executable SHA-256 against [run-conditions.json](run-conditions.json).
2. For engine replay, supply the exact frozen Survey tree as `SURVEY`. This directory does not include the unreleased fixtures, source or full Native recordings. The scripts reject a different comparator or expectation set. In the absence of the frozen tree, the published CSV, hashes and [representative observations](examples.json) can be inspected now; the exact engine replay cannot be run from the public checkout alone.
3. Run the following from this directory. Use a fresh output path for each run; Linux CPython 3.12 was used for the recorded automated runs.

```sh
python3 verify-results.py

E=/absolute/path/to/emuera-cli
SURVEY=/absolute/path/to/frozen-survey
python3 -B replay-examples.py --rust "$E" --survey "$SURVEY" --out /tmp/rs-v022-examples
for suite in main syntax supplemental; do
  python3 -B run-survey.py "$suite" --initial --rust "$E" --survey "$SURVEY" --out "/tmp/rs-v022-initial-$suite"
  python3 -B run-survey.py "$suite" --rust "$E" --survey "$SURVEY" --out "/tmp/rs-v022-observed-$suite"
done
```

`replay-examples.py` checks the exact condition and file hashes, sends the recorded inputs, and verifies CLI output and diagnostics against the stored representative observations. It does not rerun Native Emuera. To replay one case with the frozen comparator, add `--case ID` to `run-survey.py`. The initial channel set was used first; the second mode also captures actual saved logs and separates diagnostic message from position. Both keep the candidate output. The published CSV adds scoped follow-up adjudications (for example, verified Windows input events and Native diagnostics) to the automated replay. One invocation of the adapter does not regenerate the final tally.

The [Windows GUI notes](windows-gui.csv) are ten separate conditions and are excluded from the counts above. In the timed one-character numeric retry case, both Native and the emuera-rs GUI accept `7` after `x`; the emuera-rs Linux CLI stops on `x`.
