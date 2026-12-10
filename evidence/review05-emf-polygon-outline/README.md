# Outlines of sheared EMF polygons

[日本語](README.ja.md)

Emuera 1.824+v24 provided the `GCREATEFROMFILE` and `GGETCOLOR` observations for polygons drawn with realized one-pixel pens. Windows and Linux, on CPython and PyPy, matched all 7,569 pixels across seven images. These include the original 21 by 21 image that differed, reflected and opposite shears, thin axes, and near-circular rotation. Mapped Tk windows loaded all seven images and passed the image-button selection of 23 back to the engine. Replaying five earlier images with the same inputs also matched every pixel in all four environments.

In a separate set of 3,397 direct GDI+ diagnostic conditions, exact images increased from 2,405 to 2,562. The number of differing pixels did not increase in any condition, and 835 conditions differed in that build. Those probes cover thin axes, diagonal support, wider pens, and outline joins. In a later replay of the same three groups (97, 1,500 and 1,800 conditions), the Windows and Linux portable renderers matched GDI+ throughout. [Follow-up results](../review05-emf-half-pixel-stroke/README.md)

- [Sheared fixtures](shears-fixture.zip) and [Native observations](shears-native.json)
- [Control fixtures](controls-fixture.zip) and [Native observations](controls-native.json)
- [Comparison summary and SHA-256](summary.json) and [run logs and build record](readbacks.zip)
