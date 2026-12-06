# Unit-scale solid pens in EMF

[日本語](README.ja.md)

Emuera 1.824+v24 imported five EMFs with solid pen widths from 2 through 6. `GCREATEFROMFILE` returned 1 for each 25×17 image. The fixture recorded 2,125 pixels with `GGETCOLOR` across rectangles, rectangles with a zero dimension, lines, polygons, clipping, and drawing after a different pen is selected. [ERB and images](fixture.zip) · [Native observations](native.json)

Build `e97b1bcf` produced the same output-log bytes on Windows and Alpine Linux with both CPython and PyPy. Actual Tk windows displayed all five images, their transferred RGBA matched the recorded values, and the ERB received integer 23 through the reference GUI's input handler. Both Linux interpreters also reproduced the Native log for the original four-case fixture that had stopped at width 2. [Comparison inputs and totals](summary.json) · [Original receipts](readbacks.zip)

A separate check compared 340 unit-scale cases with direct Windows GDI+ output. Scaled or sheared wide strokes and other pen styles are outside this comparison's scope.
