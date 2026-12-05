# Placeable WMFの寸法と矩形描画

[English](README.md)

本家Emuera 1.824+v24のWindows実機で、placeableヘッダーの論理単位、ウィンドウ座標、矩形クリッピングを変えた19条件を実行しました。PyEmueraでは、同じERBと画像をWindowsとLinuxのCPython・PyPyでそれぞれ読み込みました。ERBの `GCREATEFROMFILE`、`GWIDTH`、`GHEIGHT`、`GGETCOLOR` で得た値を比較しています。

| 条件 | Win・Linuxの結果 |
| --- | --- |
| [単位値7条件](units-observations.json) | 読み込み戻り値、寸法、3,603画素が本家と一致 |
| [丸め・クリッピングなど12条件](boundaries-observations.json) | 読み込み戻り値と寸法が本家と一致。読み込めた11条件で3,057画素が一致し、幅が0画素になる入力はどの環境でも戻り値0 |

修正前のLinuxでは単位値7条件を読み込めませんでした。修正後は寸法がちょうど半画素になる入力、1/16画素を経由する矩形座標、1画素に縮む矩形、非ゼロ原点、クリッピングを同じ条件で確認しました。対象は単色の矩形と矩形クリップです。追加の縮尺で線、多角形、文字を描く場合の比較は別途必要です。[入力のSHA-256と実行条件](summary.json)

両方のZIPに、描画対象のWMFと実行に必要なERB・設定を収録しています。本家では各ZIPを別の作業フォルダーへ展開して実行し、`OUTPUTLOG` が書いたログを確認します。比較用の元ログと各環境のログ、実行物の識別情報は [readbacks.zip](readbacks.zip) にあります。

対応するPyEmueraのソース配布物から `tests` を含むルートを展開し、検証用に用意したpyzと `readbacks.zip` の本家ログを指定します。空いている出力フォルダー名を使用してください。

```console
python -I -B replay_rectangles.py PyEmuera.pyz units.zip units/native-outputlog.bin /path/to/PyEmuera/tests replay-units
python -I -B replay_rectangles.py PyEmuera.pyz boundaries.zip boundaries/native-outputlog.bin /path/to/PyEmuera/tests replay-boundaries
```
