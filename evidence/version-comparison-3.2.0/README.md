# PyEmuera 3.1.0 and 3.2.0 candidate comparison


[Native exit confirmation comparison](exit-confirmation/README.md)
[日本語](README.ja.md)

[Four playlist runs and performance measurements for the optimized candidate `e5f26ade…`](gui-performance/README.md)

On December 3, 2026, the released 3.1.0 zipapp and the 3.2.0 GUI click-input candidate were run on Windows with 64-bit CPython 3.12.10. All 2,898 main scenario IDs from survey v1.1.0 are linked to observed executions. The main replay produced no unexplained change in captured CLI output, diagnostics, written files or exit status. The [case-level coverage](coverage.jsonl) identifies which observation points have additional evidence. This comparison uses stored Native Emuera evidence for the historical reference.

| Zipapp | SHA-256 |
| --- | --- |
| Released 3.1.0 | `0774be7754c861ad67930548a8cbb3746b7a41dfa7b12a362f9928b770ac9d1c` |
| 3.2.0 candidate | `2e06e83a32eb12425c58f04f552d41ec2a02de3eb7ada7079168f59616d32bca` |

## Main scenarios

Some scenarios share a driver, and some have multiple input configurations. There were 2,301 distinct pairs and six additional controlled pairs, or 4,614 processes. Both sides used the same working path, restored before the second run. The [assignments](cases.jsonl) distinguish recovered command lines from reconstructed launches. The [summary](summary.json) counts distinct conditions and process exits.

| Initial paired result | Pairs |
| --- | ---: |
| Matching standard streams, exit, file contents, names and layout | 568 |
| Only timestamp-derived OUTPUTLOG names and their manifest references differed, with matching content, size and order | 1,723 |
| Only the version banner in static-check output differed | 4 |
| Live clock values, or save-file RNG state and date, differed | 6 |

All six controls agreed after fixing the clock, the RNG seed or both. The original differences are preserved in the [clock and RNG comparison](time-and-rng.json). Both versions returned exit code 0 for 1,186 pairs, 1 for 1,111 and 2 for four. These counts include intentional faults and EOF at an input prompt. A matching saved stdout is evidence at stream level. A matching scenario-specific line establishes that line. Shared drivers can stop before a later branch.

Three case IDs cover execution up to a documented historical stop. Downstream observations are unavailable for `VARSAVE207_UNREACHED_PLAN`, `REFCOMMAND210_UNREACHED_REBIND` and `CASE289_ABORT_DEC_NONLVALUE_RAW_TEXT_SERIALIZATION`.

The main playlist ran from a relocated copy against the saved 3.1.0 observations. Both engines also ran all 114 grammar cases and all 83 supplemental modes, including their expected diagnostic stops. [Offline playlists](../../harness/playlists/README.md) · [Replay results](playlist-replay.json)

## Product regression tests

Both version-specific release suites ran in full. Version 3.1.0 recorded 3,918 passes and seven skips. The 3.2.0 candidate recorded 4,063 passes and eight skips. Both runs finished with zero failures or errors, and all 3,925 shared IDs had the same outcome. [3.1.0 results by ID](product-regression/formal/full-release/3.1.0.json) · [3.2.0 results by ID](product-regression/formal/full-release/3.2.0.json)

The additional skip in 3.2.0 covers an opt-in test that launches the original Emuera executable. It passed separately with both rendering modes. [Native test result](product-regression/formal/native-opt-in/3.2.0.json)

Of 312 survey-linked tests, 311 passed on each build on the first run. One child process exited abnormally for `UNICODE_D800_EXPR` on 3.1.0 and another for `TRAINLIFE220_dot-eventtrain` on 3.2.0. Both tests passed in two isolated serial repetitions on each build. The original cause remains unknown. All 40 save/load executions and eight width-analysis checks passed on both builds. [Initial and focused results](product-regression/focused.json)

## Case-specific evidence and separate suites

The main runs yielded a case-linked line for 638 cases, matching archived stdout for 886 others and a documented stop-prefix for three. Of the remaining 1,371, a second readback linked archived lines to both builds for 732, including 260 with only a diagnostic or a pre-operation line. A further 248 have a case-linked product regression witness. [Archived line readback](marker-readback/manifest.json)

For the remaining 391 IDs, fixture source and fresh output linked 163 cases to target-site output and 6 to a case label. The other 222 include 84 historical observation boundaries. Both engines ran the assigned fixtures. The evidence does not establish downstream values for every case. [Source and output locations](fixture-readback/cases.md)

| Separate suite | Fresh results |
| --- | --- |
| [Independent followups and bundled harnesses](independent-sets/README.md) | Both builds ran 129 additional paired conditions, including 15 array and ColorMatrix fixtures and four other December 1 collections. Another 18 conditions use main-run receipts. All 15 array pairs agreed on observed values, streams and diagnostics including stop location. Eight stopped at the graphics-host boundary. |
| [114 grammar cases](syntax/summary.json) | All 114 agreed on streams, diagnostics and exits. 31 completed with case output, 71 produced a diagnostic after case output and 12 produced a diagnostic before it. Seventeen used a retained main ERB and 97 used reconstructed ERBs verified against the original SHA-256. |
| [16 supplementary items](supplement/items.json) | All 83 registered modes ran on both builds. Raw output agreed in 64 modes. In 19 analysis modes it agreed after substituting the fixture root path. Four items have no independent execution mode. |
| [Nine GUI cases](supplement/gui-cases.jsonl) | The 3.2.0 reference GUI produced observations. CLI controls ran on both builds. Version 3.1.0 rejected the JSONL v2 option before game execution, so there is no like-for-like comparison of this GUI. |

The background clear order, three sprite positions and the five mouse-event values at the same coordinates matched the stored Native Emuera observations. After removing the button map, 3.2.0 showed 7,000 green pixels and the native capture showed 6,434. [GUI captures and scope](supplement/README.md)

A further 129 paired executions and 18 reused main conditions cover the standalone follow-ups, including all 15 array-reference and ColorMatrix fixtures. [Separate follow-up results](independent-sets/README.md)

The version history contains 538 fresh runs and 269 comparisons for the 269 cases bound to a unique historical execution condition. The case coverage file covers all 2,898 IDs. Survey tooling recorded 296 passes and seven platform-dependent skips out of 303 tests. All 12 harness tests passed. [Case history](../../compatibility/case-history.html)

## Inspect or replay

From the survey root, the following commands verify the original bytes, source fixtures and case membership, and print the output of one case.

```console
python -B evidence/version-comparison-3.2.0/verify_record.py
python -B -X utf8 evidence/version-comparison-3.2.0/verify_record.py ABS01 --output
```

The [execution archive](executions.zip) contains input recipes, SHA-256 keyed original bytes and the individual receipts for both engines. Extract `recipes.json` to a temporary directory, use the exact zipapps above and choose an empty output directory.

```console
python -B evidence/version-comparison-3.2.0/run_pairs.py . path/to/recipes.json path/to/3.1.0.pyz path/to/3.2.0.pyz path/to/new-results --workers 4 --timeout 24
```

