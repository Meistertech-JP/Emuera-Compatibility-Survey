# Windows and Linux replay of 3.2.0 review-05

[日本語](README.ja.md) · [Summary and identities](summary.json) · [Bilingual case browser](../../../docs/survey-browser.html)

This record covers the `4c612285…` zipapp on Windows 10 and Alpine Linux. Each playlist records the build and comparison conditions.

| Playlist | Cases | Results on each OS |
| --- | ---: | --- |
| [Main scenarios](main.jsonl) | 2,898 | 347 matched within the stated scope, 2,551 unverified |
| [Grammar](syntax.jsonl) | 114 | 4 matched within the stated scope, 110 unverified |
| [Supplemental modes](supplemental.jsonl) | 83 | 2 differences, 81 unverified |

Unverified cases include fixture conditions without a bound Native record and cases that still lack required observations, such as the reason for a stop or the state after execution. The platform comparison covers the recorded values on both systems. Missing observations on both systems cannot establish compatibility with Native Emuera.

For 222 main scenarios, the additional observation records include the historical verdict, the scope of the follow-up and references to its cases or original logs. Fields beginning with `previous_` describe the scope before the follow-up. A successor observed under different conditions has its own result.

The [formal regression suite](regression.jsonl) is a separate product playlist. Windows recorded 4,140 PASS and 11 SKIP. Linux recorded 4,126 PASS and 25 SKIP. Both recorded zero FAIL and ERROR. These results are separate from the Native compatibility counts. [Results for the earlier candidate](../review-05/README.md)
