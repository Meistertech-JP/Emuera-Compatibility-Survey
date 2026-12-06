# WMF solid strokes with unequal horizontal and vertical scales

[日本語](README.ja.md)

Emuera 1.824+v24 loaded each WMF with `GCREATEFROMFILE`. The records include the return value, dimensions and all pixels read by `GGETCOLOR`. Three cases cover ordinary lines. Four cover a thin pen, endpoints that map to one pixel, and reversals in a polyline and a polygon. The evidence includes the original images, ERB, configuration and logs. [Line fixtures and results](line/summary.json) · [Boundary fixtures and results](joins/summary.json)

PyEmuera 3.2.0 at `33617ca` read the seven images in sequence with the same configuration. Return values, dimensions and all 3,222 pixels matched Native in each of CPython and PyPy on Windows and Linux. [Line readbacks](line/readbacks.zip) · [Boundary readbacks](joins/readbacks.zip)
