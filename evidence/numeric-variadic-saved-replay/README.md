# Recheck and replay numeric strings and variadic arguments

[日本語](README.ja.md)

The verifier uses the original configuration, ERB, and ERH for 17 numeric string cases and 12 normal variadic argument cases. It compares numeric results, RESULT, RESULTS, and helper call order for numeric strings. For variadic arguments it compares helper order, intermediate state, and results.

Run from the extracted survey package.

```text
python -B tools/verify_numeric_variadic.py
python -B tools/verify_numeric_variadic.py --pyz <PyEmuera-3.0.0.pyz>
```

The first command validates the saved Native and PyEmuera observations. The second checks the public PyEmuera 3.0.0 SHA-256, runs the original inputs in two separate directories, and compares the results with saved observations of that release. The [replay index](index.json) records the saved Native observations, the saved and replayed observations of the public release, and the development-engine replay separately.

The Native GUI and variadic error cases are outside the scope of this procedure.
