# 本家Emueraの画像ボタンとアニメーション

[English](README.md) · [実測索引](index.json) · [入力ERB・設定](../graphics-gui-observations-20261117/README.ja.md)

Emuera1824+v24で保存済みの3条件を、元のERBと設定で各2回再実行しました。別のデスクトップに分離した本家プロセスの描画領域をクロップし、クリックはそのプロセスの描画ウィンドウに直接送りました。

| 条件 | 観測結果 | 代表画像と原ログ |
| --- | --- | --- |
| アニメーション | 入力待ちの間にシアン、黄色の順に交互表示。両試行とも25枚のクロップで、同じ色の並びを確認。 | [シアン](assets/84161daa894893d502d0756700ad8e6721e290df8fade363431323c7782e2684.bmp) · [黄色](assets/567603d229f9c55d88b8fc5dabe0598242a27fb1fa143ad7408233680e096e7f.bmp) · [ログ](assets/38699884cd3262c9832c87ad9ef4bd9e5751affe382a6794b4540536e511161f.bin) |
| 画像ボタンと `INPUT` | 緑からマゼンタに変化。クリック後の3秒間は待機が続き、後続行に到達しませんでした。 | [移動前](assets/10619d4af3d82fecb27c422db2ebf632b9fbc2eda629c720f2d3da1d98db00c4.bmp) · [移動後](assets/ad79e5888efa55acfc37701ae0a80c1fb57dde639fc7f600be8ee67339d0d3b8.bmp) · [ログ](assets/2f74652a11ec3bbcb6c585f93e06ffb2866c76ddd6bc359a495e932616eb19b5.bin) |
| 画像ボタンと `INPUTMOUSEKEY` | 緑からマゼンタに変化。左クリックで `RESULT:0` から `RESULT:4` に `1,1048576,69,-176,7` が入り、後続行まで到達しました。 | [移動前](assets/3ceeceb8f34f44ca91953b7a4a670ab9862827f2724953b8f5cf6a1a0eeb1aa1.bmp) · [移動後](assets/044bd6c7277cffe7dd1bbccffa49e8eb87b0edd90b6607ad1d3d34675c387b7a.bmp) · [ログ](assets/bd88b9655888f2ef56cdb029aa3bf1c26a6a67cb23f72dd8210eb4914734cada.bin) |

原ログはBOM付きUTF-16です。索引から全時点の画像、画素数、取得の時間幅、環境と入力のSHA-256を参照できます。同じバイト列の画像は共有しています。

アニメーションの正確な切替時刻と、ID `7` 一色のボタンマップでの境界挙動は未確認です。観測後に検証プロセスを終了しました。3条件は本家GUIの補助観測であり、[旧38件](../graphics-38-cases-20261117/README.ja.md)の判定は維持しています。[権利表示](../../LICENSES/README.ja.md)

## 同じ入力待ちでの対照

`gui-button-01` の原ERBと設定で、画像ボタンID 7に対するクリック後も履歴が変わらず、`INPUT` の待機が続くことを3秒間確認しました。続けて同じプロセスの入力欄に `23` とEnterを送り、`BUTTON_RESULT=23` と `BUTTON_AFTER_CLICK` を観測しました。操作は隔離デスクトップ上の所有ウィンドウへのメッセージ送信で行いました。

本家ソースでは、`EmueraConsole.cs` の `MoveMouse` が画像ボタンを選択色にし、テキストボタンの `selectingButton` をクリアします。通常の入力待ちでクリックを数値入力に変換する `MainWindow.cs` の `mainPicBox_MouseDown` は、そのテキストボタンから `SelectedString` を受け取ります。画像マップのIDは `INPUTMOUSEKEY` の経路で返ります。

[対照の実行票](input-control.json) · [数値入力後の原ログ](input-control.log)

[画像ボタンのマップ除去と消去](../graphics-gui-phases-20261125/README.ja.md#画像ボタンのマップ除去と消去)

## 再実行

Windowsで、リポジトリのルートから実行します。共有ロックディレクトリは既存のものを指定し、各試行の結果は新規ディレクトリに保存します。基準実行体のSHA-256はスクリプトが照合します。

```text
python -B harness/replay_native_animation.py <共有ロックディレクトリ> <Emuera1824+v24.exe> <新規出力先>
python -B harness/replay_native_image_button.py gui-button-01 <共有ロックディレクトリ> <Emuera1824+v24.exe> <新規出力先>
python -B harness/replay_native_image_button.py gui-button-01 <共有ロックディレクトリ> <Emuera1824+v24.exe> <新規出力先> --numeric-control
python -B harness/replay_native_image_button.py gui-button-mousekey-01 <共有ロックディレクトリ> <Emuera1824+v24.exe> <新規出力先>
```
