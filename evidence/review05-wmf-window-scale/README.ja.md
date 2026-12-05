# WMFのウィンドウ縮尺

[English](README.md)

Emuera 1.824+v24とPyEmuera 3.2.0候補で、線、矩形、多角形を描くWMF 9件を比較しました。横のみ、縦のみ、両方向の1/2縮尺、原点移動、描画範囲の端、最初の始点を指定しない線を含みます。

本家、WindowsのCPythonとPyPy、Alpine LinuxのCPythonとPyPyで、読み込みの戻り値1、11×10の寸法、`GGETCOLOR` の全990画素が一致しました。5実行の保存ログは同一バイトです。WindowsはGDI+、Linuxは標準ライブラリのポータブル経路です。

[WMFとERBの入力](fixture.zip) · [保存ログ](outputlog.bin) · [環境とSHA-256](observations.json)

別の[文字描画条件](text-boundary.json)では、本家とWindows GDI+でArialを使うWMFの全384画素が一致しました。ポータブル経路はフォント作成レコードを拒否しました。[文字描画に使ったWMF](wmf-text-arial.wmf)

フォント名だけを変えた本家の追試では、4画像とも読み込みに成功しました。Arialから変化した画素は全384画素中、Tahomaで89、Consolasで104、存在しないフォント名で137でした。非指定・代替フォントの選択と、選択後の画素生成はポータブル経路の検証対象です。[集計](wmf-text-font-selection.json) · [入力と本家の画素ログ](wmf-text-font-selection.zip)

照合記録のpyzと、対応するソースZIPから展開した `tests` を使って再生できます。最後の引数は新しい結果ディレクトリーです。

```console
python -I -B replay_wmf_jsonl.py PyEmuera.pyz fixture.zip /path/to/source/tests wmf-replay
```
