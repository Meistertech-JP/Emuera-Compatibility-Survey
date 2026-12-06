# DISPLAYLINES widths and wrapping

[日本語](README.ja.md)

The archived Native run supplied the unchanged `ERB/SEARCHBOUND01.ERB` and `emuera.config`. The PyEmuera 3.2.0 reference Tk GUI used the same effective width of 757 pixels, based on the configured 760-pixel window and the three-pixel TEXTRENDERER margin. We compared each case's `OUTPUTLOG` rows between its start and end markers. Both operating systems matched the state rows and `LINECOUNT`. Windows also matched all five sequences of display rows.

Linux Tk selected Noto Sans CJK HK for the requested MS Gothic. For example, the measured advance of `-` was 9 pixels on Windows and 6 on Linux. Both hosts measured the final fitting character at or below 757 pixels and the next character above the limit, for both rule generation and wrapping. These measured font advances account for the five Linux display-row differences. The CLI uses terminal cells, so these GUI observations leave its five playlist conditions unverified.

| Case | Native and Windows rule row lengths | Linux rule row lengths |
|---|---:|---:|
| C202_13 | 84 | 126 |
| C202_14 | 84 · 2 | 124 · 4 |
| C202_15 | 84 · 2 | 83 · 3 |
| C202_17 | 84 · 2 | 83 · 3 |
| C202_18 | 84 | 72 |

The C202_14, C202_15 and C202_17 lengths include the pending `P>` prefix. The Native baseline comes from the archived display history under its original Windows font settings.

[Native launch and input records](../shared-original-launches/index.json) · [Windows result](windows.json) · [Linux result](linux.json) · [Logs and measurement replies](readbacks.zip)

To replay, put the three pinned files from `native-01` of batch `multi-group-second-72-20261117/0` into a ZIP as `ERB/SEARCHBOUND01.ERB`, `emuera.config` and `native.bin` (saved Native display history). Pass the extracted product source containing `tools/reference_gui` and the product pyz as the first and second arguments. On Linux, configure a display that supports Tk.

```console
python -B probe_displaylines_tk.py /path/to/source /path/to/PyEmuera.pyz fixture.zip result
```
