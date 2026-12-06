# WMF wide lines and polygon outlines

[日本語](README.ja.md)

We drew seven lines and six polygons with equal horizontal and vertical pen widths of two to six pixels. We captured the load return, dimensions, and every `GGETCOLOR` pixel using ERB on Emuera 1.824+v24. PyEmuera produced the same results for all 13 conditions and 3,820 pixels on both Windows and Linux with CPython and PyPy. [Run and artifact identifiers](summary.json)

- [Line fixtures](wide-lines.zip) cover slope boundaries, a zero-length line, and clipping.
- [Polygon fixtures](wide-polygons.zip) cover corner directions, repeated vertices, crossings, and clipping.
- [Readbacks](readbacks.zip) contain the Native log through its completion marker, the PyEmuera logs, and execution receipts.

This build matched six of the [seven earlier pen conditions](../review05-wmf-scaled-pens/README.md) on the portable path, including the wide line and polygon. A later build also matched the rectangle with fractional anisotropic pen scaling. [Replay of all seven conditions](../review05-wmf-fractional-rectangles/README.md)

To reobserve Emuera, extract each fixture into its own work directory and read `OUTPUTLOG` from the included `ERB/TITLE.ERB`. To compare PyEmuera, use its source archive's `tests` directory, the [replay script](../review05-wmf-placeable-rectangles/replay_rectangles.py), and the Native logs from the readback ZIP.

```console
python -I -B replay_rectangles.py PyEmuera.pyz wide-lines.zip wide-lines/native-outputlog.bin /path/to/PyEmuera/tests replay-wide-lines
python -I -B replay_rectangles.py PyEmuera.pyz wide-polygons.zip wide-polygons/native-outputlog.bin /path/to/PyEmuera/tests replay-wide-polygons
```
