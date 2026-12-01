# Recheck saved operator and compound-assignment observations

[日本語](README.ja.md)

Review 33 OPCONT268 follow-up cases and 10 compound-assignment cases. They use shared ERB, ERH, configuration, and saved Native and released PyEmuera output. The checks recover values, helper call order, cells that should remain unchanged, and completion markers from the recorded comparison scope.

Run from the extracted package root.

```text
python -B tools/verify_operator_batches.py
python -B tools/verify_operator_batches.py --pyz <PyEmuera-3.0.0.pyz>
```

The first command validates the retained evidence offline. The second runs the released Windows PyEmuera 3.0.0 with the original launch options and checks the saved stdout and stderr SHA-256 and exit status. Byte comparisons depend on the original output encoding.

The initial OPCONT262 and OPISOLATED263 cases retain their historical verdicts. The [follow-up cross-reference](../../results/related-case-observations.json) identifies the corrected observer runs. Verification reads the saved Native logs and does not launch the Native GUI.
