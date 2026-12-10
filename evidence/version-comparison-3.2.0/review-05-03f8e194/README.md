# Windows and Linux replay of 3.2.0 review-05

[日本語](README.ja.md) · [Summary and run identities](summary.json) · [Bilingual case browser](../../../docs/survey-browser.html)

The tests ran the PyEmuera zipapp `0259df50…` on Windows 10 and Alpine Linux. The main, grammar and supplemental playlists used saved Emuera 1.824+v24 observations under matching conditions as their reference.

| Playlist | Cases | Native comparison on each OS |
| --- | ---: | --- |
| [Main scenarios](main.jsonl) | 2,898 | 347 matched within the observed scope, 2,551 unverified |
| [Grammar](syntax.jsonl) | 114 | 4 matched within the observed scope, 110 unverified |
| [Supplemental modes](supplemental.jsonl) | 83 | 83 unverified |

Unverified cases include observations that cannot be tied to the replay inputs and missing diagnostics, post-execution state or GUI interaction observations. Each ledger's `conditions` records what was compared and what was missing. Platform comparisons cover the same observation points.

The fixed 222-case follow-up is separate from the 2,898 replay judgments above. We preserved the [222 individual records](m3-case-review.jsonl) and added machine-readable links to their evidence in [the M3 evidence supplement](m3-case-review-evidence.json). The reader verifies each evidence SHA-256 and JSON Pointer without changing M3 or platform verdicts. The supplement stores `condition_delta` in English and Japanese; each displayed evidence reference explicitly sets `display_value: true` and supplies a JSON Pointer. The reader resolves only those marked values into each run's `observed` field.

For the five operator cases and clock case P37, the supplement links both the earlier executions (engine SHA `8604852a…`) and the four final b786d4dd environments. All four final runs identify the PyEmuera archive by SHA-256 `ddd26405d09404313fde42609b26e1d9477763cd5b41e73a6a7be99aa7cd93ea`. The operator fixtures correct the observer and explicitly call the previously uncalled body; P37 adds OUTPUTLOG after GETTIME. These are derived conditions and do not replace the original inputs or verdicts. [Four-environment JSON and raw output](../../../evidence/review05-reached-operators-and-classic/final-b786d4dd/README.md)

The two key cases retain the earlier real-GUI records and now also link four final b786d4dd runs: Windows held240/held285 and Linux CPython/PyPy. Each run identifies the final product by SHA `ddd26405d09404313fde42609b26e1d9477763cd5b41e73a6a7be99aa7cd93ea` and links its host JSON, raw log and comparison JSON. The run's `observed` values include selected key results, sample counts and configured/measured timing. The archived ERB and configuration hashes are unchanged. Sample counts vary with measured duration; physical key hold duration was not measured. M3 and the original 2,898-case verdicts remain unchanged. [Final four-run comparison evidence](../../../evidence/review05-warm-key-real-gui/final-b786d4dd/comparison.json) · [Earlier real-GUI evidence](../../../evidence/review05-warm-key-real-gui/README.md)

The [formal product regression suite](regression.jsonl) is a separate playlist. Windows recorded 4,176 PASS and 11 SKIP. Linux recorded 4,162 PASS and 25 SKIP. Both recorded zero FAIL and ERROR. The test skipped in both suites ran in a [separate Windows trial with Native re-observation](regression-native-opt-in.json). [Results for the earlier candidate](../review-05-current/README.md)
