# WMF and EMF lines and polygons

The [stroke cases](strokes/conditions.json) and [clipping and fill cases](clipping-and-fill/conditions.json)
compare 69 original inputs at unit scale. The load result, dimensions and all
7,590 ARGB pixel values match the Native Emuera logs on Windows and Alpine Linux
under both CPython and PyPy. The cases include current-point changes, diagonal
strokes, clipping, solid and null pens and brushes, and default alternate polygon
fill. They include thin, explicitly closed, self-intersecting and collinear
polygons. Text, paths, compound polygons and general transforms are outside the
observed range.

# WMF・EMFの直線と多角形

[直線など44条件](strokes/conditions.json)と[クリップ・塗りなど25条件](clipping-and-fill/conditions.json)
について、読み込みの結果、寸法、全7,590画素を本家と照合しました。
Windows・Alpine LinuxでCPythonとPyPyを使い、全条件で一致しました。
等倍での現在位置の更新、斜めの直線、矩形クリップ、単色とヌルのペン・ブラシ、
既定の交互塗りを試しています。細い多角形、始点で閉じた多角形、自己交差と同一直線上の
頂点を含む多角形も収録しています。文字、パス、複合多角形、一般の座標変換は観測範囲外です。

## Replay / 再生

Each of the two directories linked above contains `fixture.zip` and
`native.bin`. Place the pair and the tested `PyEmuera.pyz` in a fresh
`run/input/`. Set `PYTHONPATH` to the corresponding PyEmuera source's
`tests/` directory.

上の各フォルダーにある `fixture.zip` と `native.bin` を、対象の `PyEmuera.pyz` と
一緒に新しい `run/input/` に置きます。対応するPyEmueraのソースにある `tests/` を
`PYTHONPATH` に指定します。

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json --family METAFILE-VECTOR
```
