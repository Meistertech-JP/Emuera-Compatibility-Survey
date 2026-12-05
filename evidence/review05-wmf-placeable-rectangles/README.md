# Placeable WMF dimensions and rectangles

[日本語](README.ja.md)

We ran 19 placeable WMF conditions on Emuera 1.824+v24 on Windows. The fixtures vary the header units per inch, window coordinates, and rectangular clipping. PyEmuera ran the same ERB and images on CPython and PyPy on both Windows and Linux. The comparison uses values returned to ERB by `GCREATEFROMFILE`, `GWIDTH`, `GHEIGHT`, and `GGETCOLOR`.

| Conditions | Windows and Linux results |
| --- | --- |
| [Seven units-per-inch conditions](units-observations.json) | Load returns, dimensions, and all 3,603 pixels matched Emuera |
| [Twelve rounding and clipping boundary conditions](boundaries-observations.json) | Load returns and dimensions matched Emuera. All 3,057 pixels of the 11 loaded images matched. Every host returned 0 for the image whose width rounded to zero |

The earlier Linux build rejected all seven units-per-inch conditions. The updated build was checked at half-pixel dimension boundaries, 1/16-pixel rectangle coordinate boundaries, a rectangle that collapses to one pixel, a nonzero origin, and a rectangular clip. These fixtures exercise solid-color rectangles and rectangular clips. Lines, polygons, and text under the added scale settings require separate comparisons. [Input hashes and run conditions](summary.json)

Each fixture ZIP contains its WMF images, ERB and configuration. To reobserve Emuera, extract each ZIP to its own work directory, run it, and read the log written by `OUTPUTLOG`. The original Native and PyEmuera logs, execution receipts, and engine hashes are in [readbacks.zip](readbacks.zip).

Extract the matching PyEmuera source archive with its `tests` directory. Use the fixture ZIP, engine zipapp, and the Native log from `readbacks.zip`. Choose an unused output directory name for each run.

```console
python -I -B replay_rectangles.py PyEmuera.pyz units.zip units/native-outputlog.bin /path/to/PyEmuera/tests replay-units
python -I -B replay_rectangles.py PyEmuera.pyz boundaries.zip boundaries/native-outputlog.bin /path/to/PyEmuera/tests replay-boundaries
```
