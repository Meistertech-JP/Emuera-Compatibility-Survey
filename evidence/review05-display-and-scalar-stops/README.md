# Display and UTF-16 diagnostics in review-05

[日本語](README.ja.md)

The tests use real Tk on Windows and Linux, with the original ERB files, configuration and saved Native logs. The [observation index](summary.json) identifies the engine build and checked fields.

- For 18 CBG cases involving backgrounds or button maps, the retained output matched the Native logs byte for byte on both hosts. The comparison covers the state values and operation order recorded in those logs.
- Both `PRINT_PALAM` cases matched the Native display rows byte for byte on Windows. Twenty-five spaces measured 100 px on Linux and 225 px on Windows. The measured column and field widths account for the removed leading padding on Linux. The comparison records retain the physical rows, spaces and font measurements.
- The `ENCODETOUNI` expression and statement cases matched the Native stop heading, diagnostic text and parameter name for a low surrogate on both hosts. A separate fixture confirmed the same fields for an unpaired high surrogate. The product diagnostic code is `E_ARGUMENT`.

The terminal playlist adds nine comparisons. Five check function results before any input is consumed, two check logical `PRINT_PALAM` display text, and two check UTF-16 stop diagnostics. The CBG observations are registered under the real Tk conditions.

[Raw Tk captures](tk-readbacks.zip) · [Replay fixtures](fixtures.zip) · [Dual-host terminal comparisons](../native-v24/playlist-replays-review05/main-displays-and-scalars-7c93d0a3.zip)

## Replay

Extract the product source ZIP and run this command in an environment with Tk.

```console
python -B ../review05-graphics-original-tk/probe_graphics_original_tk.py /path/to/product-source /path/to/PyEmuera.pyz fixtures.zip result
```

The `font.measure` and `host.reply` pairs in `wire.jsonl` show the field and column widths. CLR stack frames and the Native exit code are outside this comparison scope.
