# WMF and EMF canvas readback

[Six synthetic inputs](fixture.zip) exercise `GCREATEFROMFILE`,
`GWIDTH`, `GHEIGHT`, and every `GGETCOLOR` pixel. The recorded [Emuera
output](native.bin) matched Windows and Alpine Linux under CPython
and PyPy. The fixtures cover rectangles, rectangular intersection
clips, solid and null pens and brushes, and object selection and reuse.

The [condition record](conditions.json) gives the fixture and engine
SHA-256 values. The tested PyEmuera source commit is
`1aded590e555a7874deb3100f1f5dd4d45005aed`.
Portable coverage is limited to the listed playback operations and
tested coordinate mapping. Text and fonts, paths, bitmap transfers,
complex transforms, and EMF+ remain outside that coverage.

## WMF・EMFのキャンバス読み戻し

[合成した6入力](fixture.zip)について、`GCREATEFROMFILE` の戻り値、
画像寸法、`GGETCOLOR` で読み出した全画素が[本家の記録](native.bin)と一致しました。
WindowsとAlpine Linuxそれぞれで、CPythonとPyPyを使っています。
矩形、矩形クリップ、単色・ヌルのペンとブラシ、描画オブジェクトの選択と再利用を試しています。

[条件とSHA-256](conditions.json)から入力と実行物を確認できます。
ポータブル経路は、試験で確認した描画操作と座標変換を扱います。
文字・フォント、パス、ビットマップ転送、複雑な変換、EMF+は対応範囲に含まれていません。

## Replay / 再生

Place `fixture.zip`, `native.bin` and the tested `PyEmuera.pyz` into a
new `run/input/`. Set `PYTHONPATH` to the tested PyEmuera source's
`tests/` directory for the JSONL client used to capture ERB output.

新しい `run/input/` に `fixture.zip`、`native.bin`、照合する `PyEmuera.pyz`
を置き、対象PyEmueraソースの `tests/` を `PYTHONPATH` に指定します。

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json --family METAFILE
```
