# 長押し中のキー状態の実GUI比較

[English](README.md)

凍結222件のうち、実GUIでの長押し確認が残っていた `KEY_RUNTIME10_WARM_GETKEY_EXPRESSION` と `KEY_RUNTIME10_WARM_GETKEYTRIGGERED_EXPRESSION` を追試しました。本家Emuera 1.824+v24の保存ログ2本は原バイトで一致します。本家と同じERB・設定を使い、WindowsとAlpine Linuxの検証用TkウィンドウにShift+Aの押下・解放を送りました。[元のfixtureと本家ログ](../role-and-key-archived-observations/warm-key/) · [凍結222件の先行判定](../version-comparison-3.2.0/review-05-03f8e194/m3-case-review.jsonl)

| 観測 | 本家 | PyEmueraの4走行 |
| --- | --- | --- |
| 前面化前の `ISACTIVE()` | 0 | 0 |
| 安定した押下中の4回の戻り値 | `1,0,1,0` | `1,0,1,0` |
| 安定した解放後の4回の戻り値 | `0,0,0,0` | `0,0,0,0` |
| 引数の評価回数 | 各ブロック4回 | 各ブロック4回 |
| `ONEINPUTS` と `RESULT:0`・`RESULT:1` | `A`, `701`, `861116` | `A`, `701`, `861116` |

押下中の採取回数は本家19、Windows 16・20、Linux 5・4です。Linux PyPyでは、4回の読み取りの途中に解放が入り `1,0,0,0` となったブロックを1回観測しました。ワイヤー記録の実入力とホスト状態応答から、その順序も確認しました。本家保存ログには同じ途中解放がありません。各走行の時間依存の観測を保存し、上表の状態・戻り値・評価回数を一致の範囲としました。

今回の追試で、凍結222件の対象処理後または診断停止までの観測補完は全件そろいました。元の台帳と過去の判定は元ケースから参照できます。[走行別結果とエンジンSHA-256](summary.json)
