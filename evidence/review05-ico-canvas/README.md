# ICO canvas pixel readback

[Thirteen synthetic inputs](fixture.zip) exercise `GCREATEFROMFILE`, the
canvas dimensions and `GGETCOLOR`. The [Emuera 1.824+v24 log](native.bin)
contains the load result and every pixel from the images that loaded.
All results matched on Windows and Alpine Linux with CPython and PyPy.
Three inputs reported a load failure in Emuera and in each replay.

The fixtures cover single and doubled DIB heights, paletted AND masks
including one that overlaps bitmap data, and the order of PNG and DIB
entries. The draw operation uses the first matching entry when two images
have the same selected dimensions. A test with an incorrect directory
width checks that the physical PNG dimensions control the outcome.

[Conditions and SHA-256 values](conditions.json) identify the fixtures,
the tested PyEmuera zipapp and the four playback environments. The tested
PyEmuera source commit is `486d1f48fb0b7318fa03702f77c7dcfc54676dfb`.

## ICOキャンバスの画素読み戻し

[13件の合成入力](fixture.zip)で `GCREATEFROMFILE` の戻り値、
キャンバスの寸法、`GGETCOLOR` で取得した全画素を比較しました。
WindowsとAlpine LinuxそれぞれのCPython・PyPyで、すべての結果が
[Emuera 1.824+v24のログ](native.bin)と一致しました。13件中3件は両エンジンで
読み込みに失敗しました。

DIBヘッダーの高さ、パレット画像のANDマスク、PNGとDIBの並び順を切り替えています。
マスクが画素データと重なる場合も含めました。同寸法の画像が複数ある場合、
描画では最初の該当画像が使われます。ディレクトリ幅を変えた試験では実際のPNG幅で
結果が決まりました。[条件・入力と実行物のSHA-256](conditions.json)から照合範囲を追跡できます。

## Replay / 再生

Place the fixture ZIP, Native log and tested zipapp in a fresh `run/input/`
as `fixture.zip`, `native.bin` and `PyEmuera.pyz`. Set `PYTHONPATH` to the
tested PyEmuera source's `tests/` directory. The replay uses its JSONL
client to collect the ERB log.

新しい `run/input/` に `fixture.zip`、`native.bin`、照合する `PyEmuera.pyz`
を置き、対象のPyEmueraソースの `tests/` を `PYTHONPATH` に指定します。
再生時はJSONLクライアントでERBの出力を回収します。

```console
python -B evidence/review05-tiff-canvas/replay.py run result.json --family ICO
```
