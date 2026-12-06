# EMF frame placement during bitmap import

[日本語](README.ja.md)

Emuera 1.824+v24 was used to record the return value of `GCREATEFROMFILE`, the bitmap dimensions, and every pixel returned by `GGETCOLOR`. The ten conditions cover 1/32-pixel boundaries, different frame widths, negative origins, the vertical axis, and one-pixel-wide frames. All 485 pixels across nine images and the one load rejection matched in CPython and PyPy on Windows and Linux. This includes the 19 by 5 image whose 95 pixels previously differed on the Linux portable path.

Mapped Tk windows on both operating systems displayed all nine accepted images and passed the selection back to the engine. The Linux portable path still differs by one pixel on a separate sheared-polygon fixture.

The tests used a `PyEmuera.pyz` rebuilt from the recorded product commit. The zipapp stored in that commit and the rebuilt test zipapp have distinct SHA-256 digests. The build record gives the commands, source files checked, and SHA-256 for each distribution archive.

- [Fixture](new-native-fixture.zip)
- [Native observations](new-native-native.json)
- [Comparison summary and SHA-256](summary.json)
- [Build record for the product commit](build-origin.json)
- [Run logs, comparisons, and GUI receipts](readbacks.zip)
