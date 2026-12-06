# Transformed solid pens in EMF

[日本語](README.ja.md)

Emuera 1.824+v24 imported 10 images whose transforms make the pen elliptical or cosmetic in device space. The tests cover rectangles, collapsed rectangles, a point, lines, polylines and polygons. The readback includes a return of 1 from `GCREATEFROMFILE`, the 25×17 dimensions, and 4,250 `GGETCOLOR` pixels. [ERB and images](fixture.zip) · [Conditions and receipts](summary.json)

PyEmuera `0d22fcfc` reproduced Native's output-log bytes on Windows and Alpine Linux, using CPython and PyPy on both. The actual Tk windows displayed the images, the transferred RGBA matched, and the ERB received integer 23 through the reference GUI input handler. [Original receipts](readbacks.zip)

A separate direct comparison with Windows GDI+ matched 1,000 conditions with widths 2 through 6. The result covers the specified shapes, transforms, and solid pens.
