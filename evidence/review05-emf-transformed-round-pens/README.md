# Transformed round solid pens in EMF

[日本語](README.ja.md)

Emuera 1.824+v24 imported six EMFs. `GCREATEFROMFILE` returned 1 for each 25×17 image. The pens are round in device space under transforms including fractional translation and rotation. The expected results use 2,550 pixels recorded by `GGETCOLOR`. [ERB and images](fixture.zip) · [Receipts and mappings](summary.json)

PyEmuera build `d2b51eeb` reproduced the Native output-log bytes on Windows and Alpine Linux, with CPython and PyPy on both. An actual Tk window displayed all six images on each environment, their transferred RGBA matched, and the ERB received integer 23 through the reference GUI input handler. [Original receipts](readbacks.zip)

A separate direct comparison with Windows GDI+ matched pixels in 1,404 conditions. Transforms that make the pen elliptical in device space, such as unequal horizontal and vertical scaling, require separate qualification.
