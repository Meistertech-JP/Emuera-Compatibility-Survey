# Emuera1824+v24の背景削除とスプライト移動

[English](README.md) · [実測索引](index.json)

[保存済みGUI試験](../graphics-gui-observations-20261117/README.ja.md)の2つのfixtureを同じバイト列で再実行しました。各段階のマーカーが出力されてから、隔離デスクトップ上の描画領域をクロップし、その後の入力欄に整数 `0` を送りました。取得前後の時刻、原ログと画像のSHA-256を索引に記録しています。2回ずつ実行し、段階ごとのログとクロップが原バイトで一致しました。

| 段階 | 背景の削除 | スプライトの水平位置 |
| --- | --- | --- |
| 1 | 赤4,800画素、緑4,792画素。[画像](gui-background-clear-01/gui_phase_1.bmp) | クロップ左端から20画素。[画像](gui-sprite-position-01/position_phase_1.bmp) |
| 2 | 赤0画素、緑4,800画素。[画像](gui-background-clear-01/gui_phase_2.bmp) | `SPRITEMOVE` 後に50画素。[画像](gui-sprite-position-01/position_phase_2.bmp) |
| 3 | 赤・緑ともに0画素。[画像](gui-background-clear-01/gui_phase_3.bmp) | `SPRITESETPOS` 後に25画素。[画像](gui-sprite-position-01/position_phase_3.bmp) |

自然終了は未観測です。観測後に今回の実行プロセスを終了しました。対象は本家のGUI表示で、[歴史的38ケース](../graphics-38-cases-20261117/README.ja.md)の元判定はそのままです。

Windowsから、固定したEmuera実行ファイルを指定して再実行できます。[再実行手順](../../harness/README.ja.md)

## 画像ボタンのマップ除去と消去

`gui-button-clear-01` の元のERBと設定を、別々の隔離デスクトップで2回実行しました。マップを除去する前は緑が7,000画素、`CBGREMOVEBMAP()` が1を返した後は6,434画素で、緑の外接矩形は同じでした。`CBGCLEARBUTTON()` が1を返した後は緑が0画素になりました。各段階のクロップと履歴は2回で原バイト一致しました。[クロップ・原ログ・実行票](gui-button-clear-01.zip)

```text
python -B harness/replay_native_button_clear.py LOCK_DIRECTORY EMUERA_EXE NEW_OUTPUT_DIRECTORY
```
