# 構文試験114件の本家照合

[English](README.md)

WindowsのCPython 3.12.10で実行したPyEmuera候補の出力を、Emuera 1.824+v24の保存観測と照合しました。比較範囲で一致65件、差異49件です。エンジンと期待値のSHA-256は[集計](windows-syntax-summary.json)にあります。この集計の対象はWindowsで実行した候補 `ab9034a4` です。

114件の入力は3.2.0以前の凍結記録に由来します。同じ入力・設定・引数で保存した公開版3.1.0の出力に今回の本家期待値を適用しました。両版とも本家との差がある49件、両版とも一致42件、3.2.0候補で一致へ改善23件、退行0件です。判定はケースごとの観測範囲に限ります。[版間の本家比較](windows-version-comparison.json) · [3.1.0の原票](../../version-comparison-3.2.0/syntax/README.ja.md)

候補 `4ad370a2` で単独の `=` の診断と、符号付き16進・2進文字列を渡した `TOINT` の値を修正しました。修正後の同じpyzで、Windows・Linuxとも114件のケース別判定が一致し、本家と一致67件、差異47件でした。公開版3.1.0の保存出力と比較して、一致へ改善25件、退行0件です。[両OSの比較票](windows-linux-toint-equals-4ad370a2.json)

判定が未確定だった6件の詳細は[照合票](windows-six-comparisons.jsonl)で確認できます。二次元配列の添字省略は、単一 `PRINTFORML` の折り返しを元の空白のまま連結し、停止前の値を含めて一致しました。同じ方法で数値表記の試験を照合した結果、符号付きの16進・2進文字列を `TOINT` に渡した際の値に差がありました。`0x-` と `0b-` は停止位置が一致し、診断理由が異なります。

単独の `=` とデバッグ付きコメントは、保存されたfixtureで本家を再実行しました。単独の `=` は停止位置が一致し、診断理由が異なります。デバッグ付きコメントは式の値と通過する行が異なります。本家は隔離デスクトップで起動し、キー入力を送らず、ログ取得後に検証プロセスを終了しました。自然終了、出力していない状態、.NET内部のスタックフレームは比較範囲外です。

- [単独の `=` の本家ログ](assignment.utf16.bin)・[実行記録](assignment.utf16.bin.receipt.json)
- [デバッグ付きコメントの本家ログ](debug.utf16.bin)・[実行記録](debug.utf16.bin.receipt.json)

```console
python tools/replay_survey.py syntax --engine /path/to/PyEmuera.pyz --output syntax-comparison
```
