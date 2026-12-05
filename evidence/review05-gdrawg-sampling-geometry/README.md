# GDRAWGの補間座標と強い縮小

Emuera 1.824+v24で合成画像を描画し、ERBから199点の `GGETCOLOR` と4件の `GDRAWG` 戻り値を取得しました。採取地点には描画先のクリップ、反転、外側の未描画部分を含みます。生ログと座標付きの観測値を収録しています。

| 条件 | 採取画素 | 修正前ポータブル経路と本家の差 | 修正後と本家の差 |
| --- | ---: | ---: | ---: |
| 描画位置を移した横拡大 | 20 | 0 | 0 |
| 縦方向にクリップした拡大 | 35 | 4 | 0 |
| 反転と切り出し | 72 | 0 | 0 |
| 480→38の縦縮小 | 72 | 72 | 0 |

修正後の同じpyzでWindowsのGDI+経路とポータブル経路、Alpine Linuxのポータブル経路を照合しました。各OSのCPythonとPyPyで4件の戻り値も一致しました。比較範囲は収録した4条件です。[本家のログ](native-outputlog.bin)・[採取条件](native.json)・[ERB](game/ERB/SCALE.ERB)・[設定](game/emuera.config)

## GDRAWG sampling positions and strong minification

Emuera 1.824+v24 drew synthetic bitmaps in four fixed conditions. The ERB fixture read 199 pixels through `GGETCOLOR` and recorded four `GDRAWG` return values. Sample coordinates include clipping, reflection, and undrawn destination pixels.

The earlier portable backend differed on 4 of 35 samples in the vertically clipped draw and on 72 of 72 samples in the 480-to-38 vertical reduction. The corrected build matches all sampled pixels and all four returns on Windows GDI+, Windows portable, and Alpine Linux portable with CPython and PyPy.

Copy the [fixture](game/) into a new writable directory and create an empty `CSV` subdirectory. Run the following command with the supplied candidate engine. On Windows, omit `--portable` to use the GDI+ backend.

```console
python -B replay_checked.py /path/to/PyEmuera.pyz /path/to/game result.json --portable
```

The replay calls the graphics-enabled VM and saves both the selected values and its original output. To collect a new Native run, use the pinned Emuera executable and the same fixture in a private working copy. The saved Native log contains the completion marker and output values. The process was then stopped by the owned desktop harness.
