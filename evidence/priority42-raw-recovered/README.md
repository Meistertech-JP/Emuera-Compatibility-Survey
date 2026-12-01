# 優先差異42件の原ログと保存した再実行出力

[ケース別の入力条件と比較結果](index.json)

本家の保存表示履歴と公開PyEmuera 3.0.0の生出力を参照できます。3.1.0開発版の先行実行（806a53a8）のstdoutとstderrは、収録済みの同一バイトを参照するか、保存テキストから復元して当時のSHA-256と照合しました。復元した20ストリームを含みます。

42件のうち11件では停止までの出力、停止行、診断本文が本家と先行実行で一致しました。31件では本家の保存履歴の範囲で出力順と内容が一致し、CLIを終了するための観測器側の後続行があります。本家の自然終了は比較していません。最新の候補で行う回帰試験と区別してください。

# Raw evidence and archived replay output for 42 priority differences

[Case-level inputs and comparisons](index.json)

This collection links the saved Native display histories and raw stdout/stderr from public PyEmuera 3.0.0. The earlier 3.1.0 development replay used 806a53a8. Its streams either link to identical existing bytes or were reconstructed from preserved text and verified against the recorded SHA-256. This includes 20 recovered streams.

Eleven cases agree on output before the stop, stop line and diagnostic body. Thirty-one agree on the saved Native history prefix. Extra CLI lines finish the observation fixture. Native natural exit is outside this comparison. The records describe the earlier replay.

~~~sh
python -I -B evidence/priority42-raw-recovered/check_priority42.py SURVEY.zip
~~~

