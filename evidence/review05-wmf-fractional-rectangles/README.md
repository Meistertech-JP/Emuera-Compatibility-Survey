# WMF rectangle borders at fractional scales

[日本語](README.ja.md)

Emuera 1.824+v24 recorded load results, dimensions, and every pixel for rectangles with differently scaled horizontal and vertical pens. All 4,901 pixels from the seven new conditions and all 3,294 pixels from the [seven earlier pen conditions](../review05-wmf-scaled-pens/README.md) matched on Windows and Linux with CPython and PyPy. The earlier set includes a fractionally scaled rectangle that the previous build could not decode. [Input conditions](conditions.json) · [Builds and results](summary.json)

The two axes round pen widths differently. The fixtures exercise small round pens near a transition, short and tall vertical pen diameters, clipping, and hollow rectangles. On both operating systems, the reference GUI displayed the seven new images and returned input value 23 to ERB. Arbitrary scaling of lines and polygons, some extreme border widths, and rectangles that collapse to a one-pixel edge fall outside these comparisons.

The [raw evidence](readbacks.zip) contains the Native log through its completion marker and the results from each environment. The isolated Native test process was stopped after it wrote the complete readback. Natural exit was outside the test scope.

To reobserve Emuera, extract [fixture.zip](fixture.zip) in a work directory and capture `OUTPUTLOG` from the included ERB. To compare PyEmuera, pass `native/outputlog.bin` from the readback ZIP and the `tests` directory from the source archive to the [replay script](../review05-wmf-placeable-rectangles/replay_rectangles.py).

```console
python -I -B replay_rectangles.py PyEmuera.pyz fixture.zip native/outputlog.bin /path/to/PyEmuera/tests replay-fractional-rectangles
```
