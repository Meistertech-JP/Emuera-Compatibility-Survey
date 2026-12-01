# 中断した試行の原入力

DEC、CONVERT、Unicodeの3ケースで当時使われた入力です。元の実行先でのファイル名、実行モード、SHA-256を[索引](index.json)に記録しています。オフライン閲覧画面の各ケースの入力欄からも読めます。

これらは当時の試行を追跡するための入力です。対象の結果は既存の有効な比較記録や後続観測を参照してください。

[元試行の停止記録](original-observer-stops.json)には、CONVERTとUnicodeの完了した5走について、元入力に対応する原出力、観測行、停止位置を収録しています。[後続比較](../successor-boundary-followups/README.ja.md)では観測用コードを修正し、元の停止より先の基数エラーと文字列切り出しを検証しています。

```console
python -I -B -X utf8 evidence/successor-boundary-followups/verify.py
```
