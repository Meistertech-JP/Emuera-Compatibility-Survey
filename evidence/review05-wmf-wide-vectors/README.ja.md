# WMFの太線と多角形の輪郭

[English](README.md)

両軸の太さが等しい2〜6画素のペンで、線7条件と多角形6条件を描きました。本家Emuera 1.824+v24のERBで読み込み戻り値、寸法、`GGETCOLOR` の全画素を採取し、同じ入力をPyEmueraのWindows・Linux各CPython／PyPyで照合しました。各環境で13条件と3,820画素が一致しました。[実行物と原票の識別情報](summary.json)

- [線の入力](wide-lines.zip) は傾きの境界、同じ始点・終点、クリッピングを扱います。
- [多角形の入力](wide-polygons.zip) は角の方向、重複頂点、自己交差、クリッピングを扱います。
- [原票](readbacks.zip) には、本家の完了マーカーまでのログ、PyEmueraのログ、実行条件を収録しています。

[前回のペン7条件](../review05-wmf-scaled-pens/README.ja.md) も再確認しました。このビルドでは、拡大時の線・多角形を含む6条件がポータブル経路で一致しました。小数幅に拡大する異方性矩形は後続ビルドで一致しました。[7条件の再照合](../review05-wmf-fractional-rectangles/README.ja.md)

本家は各fixtureを専用フォルダーへ展開し、`ERB/TITLE.ERB` が書いた `OUTPUTLOG` を確認します。PyEmueraでは、ソース配布の `tests` ディレクトリと [再生スクリプト](../review05-wmf-placeable-rectangles/replay_rectangles.py) を使い、原票ZIPから取り出した本家ログを照合します。

```console
python -I -B replay_rectangles.py PyEmuera.pyz wide-lines.zip wide-lines/native-outputlog.bin /path/to/PyEmuera/tests replay-wide-lines
python -I -B replay_rectangles.py PyEmuera.pyz wide-polygons.zip wide-polygons/native-outputlog.bin /path/to/PyEmuera/tests replay-wide-polygons
```
