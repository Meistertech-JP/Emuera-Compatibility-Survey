# Held-key observations in the actual GUI

[日本語](README.ja.md)

The GUI follow-up covers the two remaining held-key cases, `KEY_RUNTIME10_WARM_GETKEY_EXPRESSION` and `KEY_RUNTIME10_WARM_GETKEYTRIGGERED_EXPRESSION`, from the frozen set of 222. The two retained Emuera 1.824+v24 logs are byte-identical. PyEmuera used the same ERB and settings, with Shift+A pressed and released in isolated Tk windows on Windows and Alpine Linux. [Original fixture and Native logs](../role-and-key-archived-observations/warm-key/) · [Earlier results for the 222 cases](../version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)

| Observation | Native | Four PyEmuera runs |
| --- | --- | --- |
| `ISACTIVE()` before focus | 0 | 0 |
| Stable held state, four ordered reads | `1,0,1,0` | `1,0,1,0` |
| Stable released state, four ordered reads | `0,0,0,0` | `0,0,0,0` |
| Argument evaluations | Four per block | Four per block |
| `ONEINPUTS`, `RESULT:0`, and `RESULT:1` | `A`, `701`, `861116` | `A`, `701`, `861116` |

The number of stable held samples was 19 on Native, 16 and 20 on Windows, and 5 and 4 on Linux. One Linux PyPy block returned `1,0,0,0` when the key was released during the four reads. The input events and host-state replies in the wire trace confirmed that order. The Native logs show the release between blocks. Timing-dependent observations remain in the run records. The comparison scope is the states, return values, and evaluation counts in the table.

This follow-up completes the frozen group of 222 observations through the target operation or its diagnostic stop. The original cases still link to the historical findings. [Run results and engine SHA-256](summary.json)
