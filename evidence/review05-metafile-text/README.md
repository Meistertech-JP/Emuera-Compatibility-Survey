# WMF and EMF text drawing

[日本語](README.ja.md)

Emuera 1.824+v24 ran nine WMF and EMF conditions in its usual Windows font environment. The fixed PyEmuera build ran the same image inputs and ERB through GDI+ on Windows and portable playback on Alpine Linux. The reference GUI displayed all nine images and advanced after input value 23 on both CPython and PyPy on both operating systems. [Conditions and environments](summary.json) · [Inputs](fixture.zip) · [Execution records](readbacks.zip)

| Observation | Result |
|---|---|
| `GCREATEFROMFILE`, `GWIDTH`, `GHEIGHT` | Native return values and dimensions matched in all nine conditions |
| All `GGETCOLOR` pixels | 11,862 pixels matched Native on Windows |
| Opaque rectangular fills without glyphs | 3,570 WMF and EMF pixels matched Native on both operating systems |
| Text drawing | Both systems reproduced the checked colors, clipping, overpainting, subsequent vector drawing, rotation direction, and background modes |
| Japanese text | Both systems rendered the fixture's Japanese text using available fonts |

Typeface selection, glyph metrics and rasterization can affect individual text pixels. The records retain the raw observations and the comparison checks the specified colors, clipping, order, position and background behavior. Differences unrelated to fonts are implementation differences. The nine conditions cover a bounded set of operations. Arbitrary world transforms and glyph-indexed text are outside this test set.

For a Native observation, extract `fixture.zip` into a test copy and record the `OUTPUTLOG` from `ERB/TITLE.ERB` with the pinned Native engine. To compare the reference GUI, extract the matching PyEmuera source ZIP and use its pyz. Extract `native/observed.json` from `readbacks.zip`.

```console
python -I -B replay_metafile_text.py /path/to/source /path/to/PyEmuera.pyz fixture.zip conditions.json native/observed.json replay --gui
```
