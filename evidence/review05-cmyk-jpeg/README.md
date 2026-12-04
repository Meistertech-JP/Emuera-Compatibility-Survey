# CMYK JPEG pixel readback / CMYK JPEG の画素読み戻し

## English

Emuera 1.824+v24 returned 1 from `GCREATEFROMFILE` for each of three independently generated JPEG images. The first `GGETCOLOR` results in unsigned ARGB hexadecimal were `FF4B3B24` at (4, 4) in the chart, `FF4B5439` at (0, 0) in the CMYK texture, and `FF24425C` at (0, 0) in the YCCK texture. All 1,092 sampled values are available in execution order. [Native observations](native-samples.json) · [Original OUTPUTLOG](native-outputlog.bin)

To reproduce the observation, extract the [fixture](fixture.zip) into a fresh game folder and launch the Survey's pinned Windows reference engine there. The title routine loads the three images, prints the rows, writes `JPEG_COLOR_WITNESS_DONE` and saves the log. For the 128×128 chart, the ERB reads the center of each 8×8 tile. For the 23×19 and 19×21 textures, it reads every pixel. The `DIMS` lines give the sampling grid written in the fixture. The recorded harness closed the isolated desktop after the complete log had been saved.

PyEmuera 3.2.0 build `7daef62c` returned the same three load results and all 1,092 ARGB values in four runs. The receipts identify the engine, input and captured output for each run. [Windows GDI+](windows-windows-receipt.json) · [Windows portable decoder](windows-portable-receipt.json) · [Alpine CPython](linux-cpython-receipt.json) · [Alpine PyPy](linux-pypy-receipt.json) · [Product observations](product-values.json)

## 日本語

本家 Emuera 1.824+v24 は、自作した JPEG 3枚のいずれでも `GCREATEFROMFILE` が 1 を返しました。`GGETCOLOR` の最初の戻り値を符号なし ARGB の16進数で表すと、校正チャートの (4, 4) は `FF4B3B24`、CMYK テクスチャの (0, 0) は `FF4B5439`、YCCK テクスチャの (0, 0) は `FF24425C` です。採取した全1,092点を実行順に確認できます。[本家の観測値](native-samples.json)・[元の OUTPUTLOG](native-outputlog.bin)

再現するには、[fixture](fixture.zip) を新しいゲームフォルダーに展開し、Survey 指定の Windows 版本家をそのフォルダーで起動します。タイトル処理が3枚を順に読み込み、各行の画素と完了マーカー `JPEG_COLOR_WITNESS_DONE` を出力してログを保存します。128×128 の校正チャートでは 8×8 タイルの中心を256点、23×19 と 19×21 のテクスチャでは全画素を読みました。ログの `DIMS` は ERB に記述した採取点の列数と行数です。検証ハーネスは、完了マーカーを含むログの保存後に本家のプロセスを終了し、隔離デスクトップを閉じました。

PyEmuera 3.2.0 のビルド `7daef62c` でも、4回の実行すべてで3枚の読み込み結果と1,092点の ARGB が本家と一致しました。各実行記録から、使用したエンジン・入力・出力の SHA-256 を確認できます。[Windows GDI+](windows-windows-receipt.json)・[Windows ポータブル復号](windows-portable-receipt.json)・[Alpine CPython](linux-cpython-receipt.json)・[Alpine PyPy](linux-pypy-receipt.json)・[PyEmuera の観測値](product-values.json)
