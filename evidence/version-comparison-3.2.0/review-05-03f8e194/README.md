# Windows and Linux replay of 3.2.0 review-05

[日本語](README.ja.md) · [Summary and run identities](summary.json) · [Bilingual case browser](../../../docs/survey-browser.html)

The tests ran the PyEmuera zipapp `0259df50…` on Windows 10 and Alpine Linux. The main, grammar and supplemental playlists used saved Emuera 1.824+v24 observations under matching conditions as their reference.

| Playlist | Cases | Native comparison on each OS |
| --- | ---: | --- |
| [Main scenarios](main.jsonl) | 2,898 | 347 matched within the observed scope, 2,551 unverified |
| [Grammar](syntax.jsonl) | 114 | 4 matched within the observed scope, 110 unverified |
| [Supplemental modes](supplemental.jsonl) | 83 | 83 unverified |

Unverified cases include observations that cannot be tied to the replay inputs and missing diagnostics, post-execution state or GUI interaction observations. Each ledger's `conditions` records what was compared and what was missing. Platform comparisons cover the same observation points.

For the 222 fixed follow-ups, 135 cases matched after the target under the original conditions, 32 matched through the intended stop and preceding effects, 47 matched after a correction and 6 matched under derived conditions. For the last two cases, the stable key values observed with real Linux Tk matched the saved Native observations. Holding the key with real Windows Tk still needs verification. The historical verdict and follow-up remain available per case. [222 case records](m3-case-review.jsonl)

The [formal product regression suite](regression.jsonl) is a separate playlist. Windows recorded 4,176 PASS and 11 SKIP. Linux recorded 4,162 PASS and 25 SKIP. Both recorded zero FAIL and ERROR. The test skipped in both suites ran in a [separate Windows trial with Native re-observation](regression-native-opt-in.json). [Results for the earlier candidate](../review-05-current/README.md)
