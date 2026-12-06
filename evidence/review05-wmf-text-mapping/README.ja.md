# 拡大縮小したWMFの文字描画

[English](README.md)

本家Emuera 1.824+v24で、文字の背景・クリップ・出力後の現在位置を調べました。7条件・4,886画素は、Windows・LinuxのCPythonとPyPyで、読み込み結果・寸法を含めて一致しました。96以外の単位、符号付きの原点、縦横で異なる倍率、左寄せ・右寄せ・中央寄せの現在位置、45度に回転した文字出力の後に引く線を含みます。[実測と識別情報](summary.json)

WMFの座標と原点は各軸で別々に1/16画素へ丸め、それから差を取ります。文字出力で現在位置を更新する場合は端数を保持し、続く線の描画で使います。回転した文字の送り量は、デバイス上の角度を保ったまま倍率を適用します。

実際に文字を描いた条件では、空文字の対照画像を使い、指定色の字形がクリップ内に描かれ、外側の画素と後続描画が一致することを確認しました。本家とPyEmueraのWindows経路では字形が32画素、Linux経路では30画素でした。両OSの実Tkウィンドウで2画像を表示し、GUIから送った値23がERBに返りました。字形の画素配置は各環境の原票で確認できます。[文字の比較票](glyphs-native.json)

本家では [幾何の入力](geometry.zip) または [文字の入力](glyphs.zip) を検証用フォルダーに展開し、同梱ERBの `OUTPUTLOG` を採取します。[原票ZIP](readbacks.zip) の本家ログは、各経路の完了マーカーまで含みます。本家の自然終了は観測対象外です。

PyEmueraで照合するには、原票ZIPを展開し、ソース配布の `tests` を指定します。先に寸法と背景をそろえてから文字の色・クリップを比較し、字形そのものの完全一致は条件に含めません。

```console
python -I -B ../review05-wmf-placeable-rectangles/replay_rectangles.py PyEmuera.pyz geometry.zip geometry/native/outputlog.bin /path/to/PyEmuera/tests replay-geometry
python -I -B replay_mapped_glyphs.py PyEmuera.pyz glyphs.zip glyphs/native/outputlog.bin /path/to/PyEmuera/tests replay-glyphs
```
