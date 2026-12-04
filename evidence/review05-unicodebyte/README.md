# UNICODEBYTE result and helper order

The [source map](source.json) links each case to its archived Emuera 1.824+v24
log, input hashes and physical line numbers. Both archived repeats had
identical output bytes. The comparison covers two inputs (あ and 😀) and
two ways of invoking UNICODEBYTE. Windows and Alpine Linux each replayed
two distinct fixtures. The [replay report](batch-summary.json) retains
the engine identity and output hashes.

The comparison checks the returned code point, RESULT and RESULTS,
argument evaluation, the string retained by the fixture, and the final marker.
The projection rejoins only the physical lines listed in the archived
numeric readback. Each of those lines comes from one PRINTFORML with
single-line numeric fields. The raw string observations and the argument
trace require exact text. The archived receipt establishes that the final
marker was observed.

## UNICODEBYTEの戻り値と補助関数の呼出順

[出典一覧](source.json)から、Emuera 1.824+v24の元ログ、入力のSHA-256、観測行をたどれます。
保全された2回の本家ログは原バイトで一致しています。入力は「あ」と「😀」の2種類で、
式と命令の両方を確認しました。WindowsとAlpine Linuxで、それぞれ2つのfixtureを再生しました。
[実行記録](batch-summary.json)にはエンジンと出力のSHA-256を掲載しています。

コードポイント、RESULT・RESULTS、引数評価の順序、保持された文字列、完了行を照合しました。
数値行に限り、元の観測記録で指定されていた画面上の折り返しをつなぎ直しました。
対象行は、改行を含まない数値を1回のPRINTFORMLで出力しています。
文字列の表示と引数の記録はそのまま照合しています。本家の保存記録で確認した範囲は完了行までです。
