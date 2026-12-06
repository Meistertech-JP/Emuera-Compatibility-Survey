# 構文試験114件の本家照合

[English](README.md)

候補 `d1ee5355` では、Windows・Linuxの両方で114件の照合対象がすべて本家と一致しました。[現行候補の集計](latest-replay.json) · [両OSのケース別原票](syntax-replays-d1ee5355.zip) · [先行候補 `5422d81f` の集計](latest-replay-5422d81f.json)

候補 `f40bb2d9` は、WindowsとLinuxの両方で、構文114件の照合対象すべてが本家と一致しました。直前候補に残っていた29件は公開版3.1.0でも本家との差がありました。公開版3.1.0との比較では42件が両版で一致し、72件が一致へ改善しました。直前候補 `94ed24b` では、別枠の `RAND` の境界4件も、停止前の出力・停止位置・診断理由が両OSで一致しました。[集計](latest-replay-f40bb2d9.json) · [ケース別の両OS原票](syntax-replays-f40bb2d9.zip) · [RANDの入力と本家観測](rand-boundaries.zip) · [両OSの照合票](rand-boundaries-results.json)

候補0cf51aaでは、FORMの三連記号と基数接頭辞直後の符号を本家に合わせました。Windows・Linuxとも本家と一致85件、差異29件でした。公開版3.1.0の保存出力と同じ本家基準で比較すると、一致へ改善43件、両版で一致42件、両版で差異29件です。[当時のケース別の両OS原票](syntax-replays-0cf51aa.zip)

候補4590b77の再生では、Windows・Linuxとも本家と一致76件、差異38件でした。デバッグコメント、隣接する式トークンの診断、添字が多い場合の診断の計9件が前候補から改善しました。[両OSの114件と追加6条件の照合票](windows-linux-comments-arity-4590b77.json)

追加6条件は通常・デバッグ、FORM内のコメント、隣接値の診断、文字列代入のセミコロンを含みます。4条件で本家の保存ログと同一バイト、診断停止2条件で停止前の出力・位置・診断本文が一致しました。[本家観測と入力](comment-boundaries.zip) · [再生スクリプト](replay_comment_boundaries.py)

WindowsのCPython 3.12.10で実行したPyEmuera候補の出力を、Emuera 1.824+v24の保存観測と照合しました。比較範囲で一致65件、差異49件です。エンジンと期待値のSHA-256は[集計](windows-syntax-summary.json)にあります。この集計の対象はWindowsで実行した候補 `ab9034a4` です。

114件の入力は3.2.0以前の凍結記録に由来します。同じ入力・設定・引数で保存した公開版3.1.0の出力に今回の本家期待値を適用しました。両版とも本家との差がある49件、両版とも一致42件、3.2.0候補で一致へ改善23件、退行0件です。判定はケースごとの観測範囲に限ります。[版間の本家比較](windows-version-comparison.json) · [3.1.0の原票](../../version-comparison-3.2.0/syntax/README.ja.md)

候補 `4ad370a2` で単独の `=` の診断と、符号付き16進・2進文字列を渡した `TOINT` の値を修正しました。修正後の同じpyzで、Windows・Linuxとも114件のケース別判定が一致し、本家と一致67件、差異47件でした。公開版3.1.0の保存出力と比較して、一致へ改善25件、退行0件です。[両OSの比較票](windows-linux-toint-equals-4ad370a2.json)

判定が未確定だった6件の詳細は[照合票](windows-six-comparisons.jsonl)で確認できます。二次元配列の添字省略は、単一 `PRINTFORML` の折り返しを元の空白のまま連結し、停止前の値を含めて一致しました。同じ方法で数値表記の試験を照合した結果、符号付きの16進・2進文字列を `TOINT` に渡した際の値に差がありました。`0x-` と `0b-` は停止位置が一致し、診断理由が異なります。

単独の `=` とデバッグ付きコメントは、保存されたfixtureで本家を再実行しました。単独の `=` は停止位置が一致し、診断理由が異なります。デバッグ付きコメントは式の値と通過する行が異なります。本家は隔離デスクトップで起動し、キー入力を送らず、ログ取得後に検証プロセスを終了しました。自然終了、出力していない状態、.NET内部のスタックフレームは比較範囲外です。

- [単独の `=` の本家ログ](assignment.utf16.bin)・[実行記録](assignment.utf16.bin.receipt.json)
- [デバッグ付きコメントの本家ログ](debug.utf16.bin)・[実行記録](debug.utf16.bin.receipt.json)

```console
python tools/replay_survey.py syntax --engine /path/to/PyEmuera.pyz --output syntax-comparison
python evidence/native-v24/syntax-diagnostics-review05/replay_comment_boundaries.py . /path/to/PyEmuera.pyz evidence/native-v24/syntax-diagnostics-review05/comment-boundaries.zip syntax-boundaries
```
