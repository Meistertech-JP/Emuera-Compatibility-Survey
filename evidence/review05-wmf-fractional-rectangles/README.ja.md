# 小数倍率で描くWMF矩形の枠

[English](README.md)

本家Emuera 1.824+v24で、縦横のペン径が異なる矩形の読み込み結果・寸法・全画素を採取しました。追加した7条件・4,901画素と、[既存のペン7条件](../review05-wmf-scaled-pens/README.ja.md)・3,294画素は、WindowsとLinuxのCPython・PyPyでそれぞれ本家と一致しました。既存の7条件には、前のビルドで未対応だった小数倍率の矩形が含まれます。[入力条件](conditions.json) · [実行物と結果](summary.json)

枠の太さは両軸で同じ丸めになりません。小さな円形ペンの切り替わり、縦に細いペンと太いペン、クリッピング、中抜きの矩形を選んで比較しました。両OSの参照GUIでは、追加7画像の描画後に入力値23がERBへ返ることも確認しました。線や多角形の任意倍率、一部の極端な枠幅や1画素に潰れる矩形は、この比較の範囲外です。

[実行原票](readbacks.zip) には、本家の完了マーカーまでのログと各環境の実行結果を収録しています。本家は全画素を書き出した後、隔離デスクトップの検証プロセスを終了しました。自然終了の判定はこの試験に含みません。

本家の再観測では [fixture.zip](fixture.zip) を展開し、同梱ERBの `OUTPUTLOG` を取得します。PyEmueraで照合する場合は、原票ZIPの `native/outputlog.bin` と、ソース配布の `tests` ディレクトリを [再生スクリプト](../review05-wmf-placeable-rectangles/replay_rectangles.py) に指定します。

```console
python -I -B replay_rectangles.py PyEmuera.pyz fixture.zip native/outputlog.bin /path/to/PyEmuera/tests replay-fractional-rectangles
```
