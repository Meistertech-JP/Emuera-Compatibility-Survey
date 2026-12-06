# EMF world transforms and drawing

[日本語](README.ja.md)

Emuera 1.824+v24 provided observations for transformed EMF shapes, clipping, and text. The load results, dimensions, and all 4,296 pixels matched across seven conditions on Windows and Linux with CPython and PyPy. These conditions cover left and right composition, reset, sheared rectangles and polygons, and the current position. [Conditions and results](summary.json)

The transformed clipping region still applies to shapes drawn after the transform is reset. Drawing a line after explicitly spaced blank text also shows how text output affects the current position.

For each graphics mode, we compared rendered text with a corresponding blank control. The requested color, slanted clip, control image, and subsequent drawing outside the clip agreed in all environments. Native Emuera and the Windows backend drew 46 and 34 glyph pixels. The Linux backend drew 40 and 31. Each mapped Tk window displayed four images and returned the value 23 from the GUI to ERB. [Text observations and comparison](glyphs-native.json)

The comparison covers the documented transforms, shapes, and text conditions. Compatibility for other EMF records, including saved device contexts, paths, raster transfers, and extended pens, remains unverified.

To reobserve Emuera, extract the [geometry fixture](geometry.zip) or [text fixture](glyphs.zip) in a work directory and capture the included ERB's `OUTPUTLOG`. The [readback archive](readbacks.zip) contains Native logs through the completion marker and results from each test environment. Native process exit was outside the observation scope.

To compare PyEmuera, extract the readback archive and supply the `tests` directory from the PyEmuera source archive.

```console
python -I -B ../review05-wmf-placeable-rectangles/replay_rectangles.py PyEmuera.pyz geometry.zip geometry/native/outputlog.bin /path/to/PyEmuera/tests replay-emf-geometry
python -I -B replay_affine_glyphs.py PyEmuera.pyz glyphs.zip glyphs/native/outputlog.bin /path/to/PyEmuera/tests replay-emf-glyphs
```
