# Joins of one-pixel EMF polygon outlines

[日本語](README.ja.md)

Emuera 1.824+v24 loaded six 21×21 images of polygons with affine transforms that included shear. The fixture recorded the `GCREATEFROMFILE` return value and dimensions, then read all 2,646 pixels with `GGETCOLOR`. The previous portable implementation differed at one pixel near a vertex of each image.

PyEmuera `b93b2123` was rebuilt from its source archive. Its JSONL v2 return values, dimensions and pixels matched Native on CPython and PyPy on both Windows and Linux. A mapped Tk window on each platform displayed the six images, exposed matching RGBA assets, and accepted input 23. The existing three controls also matched all 3,564 pixels.

A separate diagnostic compared 8,197 conditions with Windows GDI+. There were 907 newly exact matches and no regressions among the previously exact matches. At that point, 808 conditions still differed. The diagnostic includes reflections, self-intersections, repeated vertices and clipping. The direct Native comparison covers the six join fixtures and three existing controls.

A later run of the same corpus isolated the last four differing pixels on a triangle edge. Native ERB confirmed those values. After the half-pixel correction, the Windows and Linux portable renderers matched GDI+ in all 8,197 conditions. [Follow-up and Native readbacks](../review05-emf-half-pixel-stroke/README.md)

- [Fixture](joins-fixture.zip)
- [Engine and observation digests, with the Tk results](summary.json)
- [Native and cross-platform readbacks and diagnostic results](readbacks.zip)
