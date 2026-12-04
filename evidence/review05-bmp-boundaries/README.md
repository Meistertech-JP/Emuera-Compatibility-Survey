# Compressed and packed BMP

[Seven BMP inputs](fixture.zip) were loaded by Emuera 1.824+v24.
Their load status, dimensions and all 134 ARGB values match PyEmuera on
Windows and Alpine Linux, with CPython and PyPy. The fixture covers RLE4
and RLE8, an RLE delta leaving unpainted pixels, negative-height RLE8,
a complete RLE8 stream without the end marker, an indexed core header,
and RGB555/RGB565. [Engine, input and observation hashes](conditions.json)
identify the runs. The [Native output](native.bin) retains the measured values.

# 圧縮BMPとビットパックされたBMP

[7種類のBMP](fixture.zip)をEmuera 1.824+v24で読み込みました。戻り値、寸法、
全134画素のARGB値がWindows・Alpine LinuxのCPython・PyPyで一致しました。
RLE4・RLE8のランとリテラル、描画を飛ばすデルタ、負の高さのRLE8、最後の行まで
データがある終端マーカーなしのRLE8、コアヘッダー、RGB555・RGB565を確認しています。
[照合条件とSHA-256](conditions.json)・[本家ログ](native.bin)

## Replay / 再生

Place `fixture.zip`, `native.bin` and the tested `PyEmuera.pyz` in a fresh
`run/input/`. Set `PYTHONPATH` to the corresponding PyEmuera source's
`tests/` directory.

新しい `run/input/` に `fixture.zip`、`native.bin`、対象の `PyEmuera.pyz` を置き、
対応するPyEmueraのソースにある `tests/` を `PYTHONPATH` に指定します。

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json --family BMP-MATRIX
```
