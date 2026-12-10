# Uncompressed RGB8 TIFF strips

[日本語](README.ja.md)

Thirteen inputs exercise `GCREATEFROMFILE` and `GGETCOLOR` in Emuera 1.824+v24. Ten inputs loaded and three returned zero. We captured 1,168 pixels and displayed the ten accepted images in actual Tk windows on Windows and Alpine Linux under CPython and PyPy. All four runs reproduced the original Emuera output log bytes.

The decoder uses the image dimensions for a single strip. Incomplete strips appear opaque black. Offsets outside the file cause the import to fail. The previous portable build differed in nine conditions. The isolated runner stopped Emuera after the completion marker had been written.

[ERB and inputs](fixture.zip) · [Comparison index](summary.json) · [Receipts](readbacks.zip)

To replay the ERB, place `fixture.zip`, the tested `PyEmuera.pyz`, and
`readbacks.zip`'s `native/outputlog.bin` in a fresh `run/input/`. Name the
log `native.bin`. Set `PYTHONPATH` to the tested PyEmuera source's `tests/`
and run the existing TIFF replay from the Survey root.

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json --family TIFF
```
