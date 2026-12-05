# WMF window scaling

[日本語](README.ja.md)

In a Native follow-up, only the font face name changed. All four WMFs loaded. Of 384 pixels, 89 changed with Tahoma, 104 with Consolas, and 137 with an unavailable face name compared with Arial. Face selection and glyph rasterization remain part of portable playback acceptance. [Counts and hashes](wmf-text-font-selection.json) · [Inputs and Native pixel log](wmf-text-font-selection.zip)

Emuera 1.824+v24 and the PyEmuera 3.2.0 candidate loaded nine WMFs containing lines, rectangles and polygons. The fixtures cover half scaling on either or both axes, a shifted origin, strokes at the canvas boundary, and a line starting at the default position.

Native Emuera, Windows CPython and PyPy, and Alpine Linux CPython and PyPy agreed on the load result of 1, the 11×10 dimensions and all 990 pixels returned by `GGETCOLOR`. All five saved logs are byte-identical. Windows uses GDI+. Linux uses the standard-library portable renderer.

[WMF and ERB fixtures](fixture.zip) · [Saved output log](outputlog.bin) · [Environments and SHA-256](observations.json)

In a separate [text rendering condition](text-boundary.json), Native Emuera and Windows GDI+ matched all 384 pixels in a WMF that uses Arial. The portable renderer rejected the font creation record. [WMF text fixture](wmf-text-arial.wmf)

Use the zipapp identified in the observations and the `tests` directory from its source archive. The last argument names a new output directory.

```console
python -I -B replay_wmf_jsonl.py PyEmuera.pyz fixture.zip /path/to/source/tests wmf-replay
```
