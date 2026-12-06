# EMFの座標変換と描画

[English](README.md)

本家Emuera 1.824+v24で、EMFの座標変換を使う図形・クリップ・文字描画を調べました。変換の左合成・右合成、解除、せん断した矩形・多角形、現在位置の保持など7条件の読み込み結果・寸法・4,296画素が、WindowsとLinuxのCPython・PyPyすべてで一致しました。[条件と実行結果](summary.json)

変換後のクリップは、変換を解除してから描いた図形にも残ります。空白文字を明示的な間隔で描いてから線を引き、文字出力が後続描画の現在位置に与える影響も確認しました。

2つのグラフィックスモードでは、各モードにつき空文字対照と文字描画を照合しました。指定色、斜めのクリップ、対照画像、クリップ外の後続描画が全環境で一致しました。字形は本家とWindowsで46・34画素、Linuxでは40・31画素でした。実Tkウィンドウには4画像が表示され、GUIから送った値23がERBに返りました。[文字の原票と比較](glyphs-native.json)

この観測は記載の変換・図形・フォント条件を対象としています。任意の保存DC、パス、ラスター転送、拡張ペンを含むEMF全体の互換性は未確認です。

本家の再観測では [幾何の入力](geometry.zip) または [文字の入力](glyphs.zip) を検証用フォルダーに展開し、同梱ERBの `OUTPUTLOG` を取得します。[原票ZIP](readbacks.zip) には、本家が完了マーカーを書いたところまでのログと各環境の結果を収録しました。本家の自然終了はこの観測に含みません。

PyEmueraとの照合には、原票ZIPを展開し、ソース配布の `tests` ディレクトリを指定します。

```console
python -I -B ../review05-wmf-placeable-rectangles/replay_rectangles.py PyEmuera.pyz geometry.zip geometry/native/outputlog.bin /path/to/PyEmuera/tests replay-emf-geometry
python -I -B replay_affine_glyphs.py PyEmuera.pyz glyphs.zip glyphs/native/outputlog.bin /path/to/PyEmuera/tests replay-emf-glyphs
```
