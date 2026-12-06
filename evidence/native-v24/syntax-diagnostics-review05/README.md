# Native comparison of 114 syntax cases

[日本語](README.ja.md)

Candidate `d1ee5355` matched the Native observations for all 114 syntax cases on both Windows and Linux. [Current results](latest-replay.json) · [Per-case receipts for both operating systems](syntax-replays-d1ee5355.zip) · [Earlier results for `5422d81f`](latest-replay-5422d81f.json)

Candidate `f40bb2d9` matched Native Emuera at every checked point in all 114 syntax cases on Windows and Linux. The 29 cases that still differed in the preceding candidate also differed from Native in public PyEmuera 3.1.0. Compared with 3.1.0, 42 cases matched in both versions and 72 improved to a match. On the preceding candidate `94ed24b`, four supplemental `RAND` boundary cases also matched the pre-stop output, stop location and diagnostic reason on both operating systems. [Summary](latest-replay-f40bb2d9.json) · [Windows and Linux case receipts](syntax-replays-f40bb2d9.zip) · [RAND inputs and Native observations](rand-boundaries.zip) · [Windows and Linux comparison](rand-boundaries-results.json)

Candidate 0cf51aa matched Native FORM triple symbols and signs after a radix prefix. Both Windows and Linux matched 85 cases and differed in 29. With the same Native expectations applied to the saved public 3.1.0 output, 43 improved to a match, 42 matched in both versions, and 29 differed in both versions. [Windows and Linux case receipts for that candidate](syntax-replays-0cf51aa.zip)

Candidate 4590b77 matched 76 cases and differed in 38 on both Windows and Linux. Nine cases improved from the prior candidate, covering debug comments, diagnostics for adjacent expression tokens, and excess array indices. [Results for all 114 cases and six focused probes on both systems](windows-linux-comments-arity-4590b77.json)

The six probes cover normal and debug execution, comments inside FORM fields, the adjacent-value error, and semicolons in raw string assignments. Four probes reproduced the Native log bytes. For the two diagnostic stops, prior output, stop location, and diagnostic reason matched. [Native observations and input fixtures](comment-boundaries.zip) · [Replay script](replay_comment_boundaries.py)

The PyEmuera candidate ran on Windows with CPython 3.12.10. Its output was compared with saved observations from Emuera 1.824+v24. In the observed scope, 65 cases matched and 49 differed. The [summary](windows-syntax-summary.json) identifies the engine and expectation SHA-256 digests. These counts apply to candidate `ab9034a4` on Windows.

The 114 inputs come from the frozen survey predating 3.2.0. The same Native expectations were applied to saved output from the published 3.1.0 build using identical inputs, configuration, and arguments. Both builds differed in 49 cases and matched in 42; 23 improved to a match with the 3.2.0 candidate, with zero regressions in the observed scope. [Native comparison by version](windows-version-comparison.json) · [Saved 3.1.0 observations](../../version-comparison-3.2.0/syntax/README.ja.md)

Candidate `4ad370a2` corrected the diagnostic for a lone equals sign and the value returned by `TOINT` for signed hexadecimal and binary strings. The same pyz produced the same per-case verdicts across Windows and Linux, with 67 matches and 47 differences. Compared with saved 3.1.0 output, 25 improved to a match and zero regressed. [Windows and Linux case results](windows-linux-toint-equals-4ad370a2.json)

The [case comparisons](windows-six-comparisons.jsonl) cover the six previously unclassified cases. In the omitted two-dimensional index case, the Native display rows from one `PRINTFORML` were joined with their original spaces, and the pre-stop values matched. Applying the same procedure to numeric notation exposed a difference in `TOINT` for signed hexadecimal and binary strings. The `0x-` and `0b-` cases matched at the stop location and differed in the diagnostic reason.

Native Emuera was rerun with the catalog fixtures for the lone equals sign and the debug comment case. The equals sign case matched at the stop location and differed in the diagnostic reason. The debug comment case differed in expression values and the lines reached. Runs used an isolated desktop, sent no keyboard input, and ended the owned process after collecting the log. Natural process exit, unprinted state, and internal .NET stack frames are outside the comparison scope.

- [Native log for the lone equals sign](assignment.utf16.bin) and [run receipt](assignment.utf16.bin.receipt.json)
- [Native log for the debug comment case](debug.utf16.bin) and [run receipt](debug.utf16.bin.receipt.json)

```console
python tools/replay_survey.py syntax --engine /path/to/PyEmuera.pyz --output syntax-comparison
python evidence/native-v24/syntax-diagnostics-review05/replay_comment_boundaries.py . /path/to/PyEmuera.pyz evidence/native-v24/syntax-diagnostics-review05/comment-boundaries.zip syntax-boundaries
```
