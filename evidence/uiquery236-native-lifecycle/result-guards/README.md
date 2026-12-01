# Result variables in Native background operations

[日本語](README.ja.md) · [Run records and requirement IDs](index.json)

These observations cover eight CBG operations in both expression and command form. Native Emuera ran each form twice. The observation fixtures preserve the original operation order, arguments and resource setup. They set `RESULT` to 701 and `RESULTS` to a unique string immediately before each call, then print the string sentinel after the existing result line. In expression form the return was 1 and `RESULT` remained 701. In command form `RESULT` became 1. The string sentinel survived all calls.

The paired public PyEmuera 3.0.0 diagnostics come from separate fixtures that invoke each target directly. The Native measurements cover the recorded values and continuation through `DONE236`. The process was closed afterward by the harness. Rendering, input handling and natural exit are outside this observation scope.

Run this from the repository root to verify the saved evidence:

```text
python -I -B evidence/uiquery236-native-lifecycle/result-guards/check.py
```

For a new Native run, use the pinned executable from [the vendor bundle](../../../vendor/emuera/Emuera1824-v24-with-notices.zip). Use a clean working directory with the indexed configuration as `emuera.config`, an empty `csv` directory, and the observation fixture as `ERB/SEARCHBOUND01.ERB`. Follow the [isolated execution procedure](../../../harness/README.md) and compare the saved `emuera.log` to the indexed rows. The [earlier graphics comparisons](../../graphics-typed-results/README.md) document the distinct public 3.0.0 inputs.
