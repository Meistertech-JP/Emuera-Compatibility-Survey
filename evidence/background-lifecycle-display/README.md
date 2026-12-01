# 背景レイヤーの表示・範囲解除・全解除 / Background layer visibility and removal

## 日本語

式形式と命令形式の元ケースを基に、80×60の赤いビットマップ、レイヤーを見分ける座標、待機中の3か所の観測境界を追加した本家実機追試です。各待機は隔離した本家の入力欄へ 0 を入力して解除しました。元ケースと派生fixture、各画像、各境界のログは [索引](index.json) からたどれます。

両形式で、表示直後の赤画素マスクは一致しました。範囲解除の後にはボタンの矩形に赤が残り、式形式と命令形式で74画素の差がありました。画素差の原因は未確定です。全解除の後は両形式とも赤画素0でした。追試では物理クリックやポインター状態を測っていません。

各PNGは本家の観測画像から同じ座標で切り出しています。PNGには観測箇所のみを収録します。各PNGに残した赤画素数が切り出し前と一致することを検証しました。

## English

This Native follow-up uses a derived fixture for each original expression and command case. It adds an 80×60 red bitmap, positions that distinguish the layers, and three capture checkpoints. Each pause was released by sending 0 to the engine's owned input control on an isolated desktop. The [index](index.json) links the original case, derived fixture, crops and phase logs.

The initial red-pixel masks matched. After removing the range, red pixels remained in the button rectangle and the two masks differed by 74 pixels. The cause of the pixel difference remains unverified. The final clear left zero red pixels in both captures. This follow-up did not exercise physical clicks or pointer state.

All PNGs use the same crop rectangle. The check confirms each crop preserves the red-pixel count of its source capture.

## 保存データの検証 / Stored-evidence check

展開先のルートで実行します。コマンドの引数に配布ZIPを指定してください。入力、ログ、クロップのSHA-256と画像寸法を検証します。

Run from the extracted root and pass the distribution ZIP as the argument. The check validates input, log and crop hashes as well as image dimensions.

```text
python -I -B evidence/background-lifecycle-display/check_stored.py SURVEY_ZIP
```
