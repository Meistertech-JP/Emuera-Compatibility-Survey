# Held-key observations in the actual GUI

[日本語](README.ja.md)

The GUI follow-up covers the two remaining held-key cases, `KEY_RUNTIME10_WARM_GETKEY_EXPRESSION` and `KEY_RUNTIME10_WARM_GETKEYTRIGGERED_EXPRESSION`, from the frozen set of 222. The two retained Emuera 1.824+v24 logs are byte-identical. PyEmuera used the same ERB and settings, with Shift+A pressed and released in isolated Tk windows on Windows and Alpine Linux. [Original fixture and Native logs](../role-and-key-archived-observations/warm-key/) · [Earlier results for the 222 cases](../version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)

| Observation | Native | Four runs per PyEmuera build |
| --- | --- | --- |
| `ISACTIVE()` before focus | 0 | 0 |
| Stable held state, four ordered reads | `1,0,1,0` | `1,0,1,0` |
| Stable released state, four ordered reads | `0,0,0,0` | `0,0,0,0` |
| Argument evaluations | Four per block | Four per block |
| `ONEINPUTS`, `RESULT:0`, and `RESULT:1` | `A`, `701`, `861116` | `A`, `701`, `861116` |

Native recorded 19 stable held samples. PyEmuera `1855d82e` recorded 16 and 20 on Windows and 5 and 4 on Linux. PyEmuera `b786d4dd` recorded 17 and 19 on Windows and 5 and 4 on Linux. These counts depend on hold duration and are outside the comparison in the table. [Earlier runs](summary.json) · [Later runs](final-b786d4dd/comparison.json)

The Linux per-read key records show three blocks with a release during the four reads. PyPy on the earlier build returned `1,0,0,0` after release following the first read. CPython on both builds recorded a release after the third read and returned the same `1,0,1,0` as in a stable hold. Native's saved logs show the release between blocks. [Per-read comparison and sources](queue-observation.json)

Native calls Windows `GetKeyState`, whose returned key state changes as the calling thread reads keyboard messages from its queue. The original ERB evaluates all four expressions in succession and uses `AWAIT` between blocks, where Native processes queued messages. Release within a block remains unverified. The fixed set of 222 records matches for the observed stable held and released states. [GetKeyState documentation](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getkeystate) · [Dispositions for the fixed set](../version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)
