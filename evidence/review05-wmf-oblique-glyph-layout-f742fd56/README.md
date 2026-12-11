# Oblique text placement in standard WMF

[日本語](README.ja.md)

This comparison measures the baseline positions of `A` and `B` in five oblique Arial frames. It reads each glyph outline from GDI+ playback and measures its translation from the outline of a single glyph drawn near the center of the same frame. All ten baselines agree with the PyEmuera positions rounded to device pixels.

Compositing the separately drawn glyphs at those positions reproduces every RGBA value in the saved Emuera 1.824+v24 `GGETCOLOR` readbacks. In `04.wmf` and `16.wmf`, substituting the glyph masks while retaining PyEmuera's original fractional positions and compositor also reproduces every pixel. The remaining unmodified pixel differences in these two fixtures arise from glyph rasterization.

The first glyph in `22.wmf` has a baseline on a horizontal half-pixel boundary. Passing a device-space mask through PyEmuera's compositor at the original fractional position produced 28 differing pixels. The frame composed at the baseline measured from the glyph outlines matched every pixel. The original comparison `REVIEW05_WMF_TRANSPARENT_ARIAL_RASTER` retains the unmodified rendering observations and verdicts.

## Reproduce the comparison

Use Windows with Arial available and the `PyEmuera.pyz` built from product commit `f742fd56`. CPython and PyPy produced the same results.

```console
python -B -X utf8 verify.py PyEmuera.pyz glyph-layout-output
```

`inputs.json` identifies the original WMFs, the split-glyph and centered-glyph EMFs, and the saved Native readbacks. The comparison uses the installed Windows font.
