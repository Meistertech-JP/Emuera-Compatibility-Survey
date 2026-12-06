# EMF glyph-index text

[日本語](README.ja.md)

In Emuera 1.824+v24 with Arial, the Unicode and glyph-index records produced identical images. An index outside the font’s range produced the same image as glyph zero. [Fixtures](fixture.zip) · [Native results](native.json)

PyEmuera 3.2.0 at `58a6fb0` matched the full Native images for all four cases under CPython and PyPy on Windows. The Linux host used Noto Sans CJK JP, whose glyph numbers for A and B differ from Arial’s. A control with the substitute font’s glyph numbers matched the Unicode rendering on Linux. For the original four cases, the cross-platform checks compare return values, dimensions, the presence of the specified text color, and the equivalence of an out-of-range index and glyph zero. [Readbacks and controls](readbacks.zip) · [Recorded SHA-256 digests](summary.json)
