# Background operations and display rows in real Tk

[日本語](README.ja.md)

PyEmuera build `657d600e` ran in real Tk on Windows and Alpine Linux using the archived Native filenames, ERB bytes, and settings. Each window was mapped. The harness collected the saved log and JSONL records without sending input. [Fixtures](fixtures.zip) · [Raw logs and JSONL](readbacks.zip) · [Case references and SHA-256](summary.json)

- All eight `UIQUERY236` logs matched Native byte for byte on both platforms, including the BOM and line endings. This covers the saved output. Natural exit was unobserved in the Native records. The terminal playlist retains its original verdict.
- `DISPLAYLINES202` cases 13, 14, 15, 17 and 18 matched the Native state markers on both platforms. All display rows matched on Windows. On Linux, joining the rows reproduced the original text for cases 15 and 17. Cases 13, 14 and 18 also differed in the generated separator lengths. Each case records the state, physical rows, and joined text verdicts separately.

The drawing area was 757 pixels wide. Tk measured a hyphen at 9 pixels on Windows and 6 on Linux. The 84-character and 126-character `DRAWLINE` separators both measured 756 pixels. The `ab` separators of 84 characters on Windows and 72 on Linux also measured 756 pixels. The raw evidence contains the measurement requests, their responses, and the saved output rows.

Use the supplied fixtures with the existing Tk harness. Verify the product source and pyz hashes against the release records before running it. [Replay harness](../review05-graphics-original-tk/probe_graphics_original_tk.py)

```console
python -B probe_graphics_original_tk.py /path/to/product-source /path/to/PyEmuera.pyz fixtures.zip result
```
