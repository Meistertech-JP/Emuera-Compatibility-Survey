# WMFペンの拡大縮小

[English](README.md)

本家Emuera 1.824+v24のERBで、拡大したWMFの線、多角形、矩形を7条件で読み込みました。比較対象は画像の寸法と `GGETCOLOR` で得た全画素です。PyEmueraではWindowsのGDI+画像キャンバスと、両OSのポータブルデコーダーをCPython・PyPyで確認しました。[入力と実行物のSHA-256](summary.json)

| 処理 | ポータブル経路の結果 |
| --- | --- |
| 幅0の線、多角形、矩形 | 3条件で本家と全画素が一致 |
| 2倍に拡大した論理幅1の矩形 | 本家と全画素が一致。修正前には48画素の差 |
| 拡大した論理幅1の線と多角形 | 2条件で太い輪郭の描画が未対応 |
| 小数幅に拡大した論理幅1の異方性矩形 | 1条件でデコードが未対応。修正前には40画素の差 |

WindowsのGDI+経路では7条件すべての画素が本家と一致しました。以前の矩形19条件は、新しいpyzでもWindows・LinuxのJSONL v2経路で読み込み結果・寸法・画素が一致しました。[本家の実行ログと比較原票](readbacks.zip)

本家の再観測には、[fixture.zip](fixture.zip) を展開し、同梱のERBを実行します。PyEmueraとの比較には `readbacks.zip` 内の `native-outputlog.bin` を指定します。

```console
python -B compare_scaled_pens.py PyEmuera.pyz fixture.zip native-outputlog.bin comparison.json
```
