# Text in scaled WMF images

[日本語](README.ja.md)

Emuera 1.824+v24 recorded text backgrounds, clipping and the current position after text output. The load results, dimensions and all 4,886 pixels matched across seven conditions on Windows and Linux with CPython and PyPy. The conditions cover units other than 96 per inch, signed origins, unequal axis scales, left, right and center alignment, and a line drawn after 45-degree text output. [Build identifiers and results](summary.json)

Each WMF coordinate and its origin snap independently to a sixteenth of a device pixel before subtraction. Updating the current position preserves subpixels for subsequent drawing. Rotated text advances retain the angle in device space under unequal scaling.

For visible text, an empty-text control verifies that the requested ink color appears within the clip and that pixels outside it and subsequent drawing agree. Native Emuera and the PyEmuera Windows backend drew 32 ink pixels, while the Linux backend drew 30. A mapped Tk window on each OS displayed both images and returned input value 23 from the GUI to ERB. The raw observations retain each environment's glyph pixels. [Text comparison record](glyphs-native.json)

To reobserve Native Emuera, extract the [geometry fixture](geometry.zip) or [text fixture](glyphs.zip) in a work directory and capture the included ERB's `OUTPUTLOG`. The [readback archive](readbacks.zip) contains each Native log through its completion marker. Natural exit was outside the observation scope.

To replay the PyEmuera comparison, extract the readback archive and supply the `tests` directory from the PyEmuera source archive. The text comparison checks dimensions, background, clipping and color. Font-specific glyph pixels can vary.

```console
python -I -B ../review05-wmf-placeable-rectangles/replay_rectangles.py PyEmuera.pyz geometry.zip geometry/native/outputlog.bin /path/to/PyEmuera/tests replay-geometry
python -I -B replay_mapped_glyphs.py PyEmuera.pyz glyphs.zip glyphs/native/outputlog.bin /path/to/PyEmuera/tests replay-glyphs
```
