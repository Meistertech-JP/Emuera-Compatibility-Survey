# Unicode extraction and result variables

[日本語](README.ja.md)

This is an additional observation for `UNICODE_UNIT_REGEX_OBSERVER_INVALID_STRLENU_20261116`. The historical observer stopped on its length expression. Here, each of the four original extraction expressions runs with distinct values in RESULT and RESULTS:0. A marker reads both variables immediately after extraction and before the corrected length observer (STRLENFORMU) writes RESULT.

Emuera1824+v24, PyEmuera 3.0.0 and the pinned 3.1.0.dev1 candidate all retained 771–774 and SENTINEL1–SENTINEL4, respectively. All reported length 1, detected the expected high or low UTF-16 surrogate and completed the observer. Native natural exit was outside the recorded scope.

[Comparison and hashes](readback.json) · [Fixture](native/ERB/MAIN.ERB) · [Native output](native/emuera.log) · [3.0.0 output](public/stdout.bin) · [3.1.0.dev1 output](candidate/stdout.bin)

On Windows, invoke the following from the repository root. The command uses the existing isolated Native harness. It sends no input. The PyEmuera observer compares ASCII markers in raw console streams so the console code page does not affect the comparison.

```text
python -B evidence/unicode-result-preservation-20261201/replay.py . <lock-dir> <new-output-dir> <native-exe> <public-pyz> <candidate-pyz>
```
