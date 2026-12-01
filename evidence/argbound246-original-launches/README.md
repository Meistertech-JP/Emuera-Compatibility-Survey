# ARGBOUND246 当時の実行条件と比較

[ケース別記録](index.json)

本家2走と公開PyEmuera 3.0.0の同一ERB・設定を当時の起動票で照合しました。公開版は末尾カンマのCOPYCHARA・ABS・MAXで9行目に停止し、選択状態の出力に到達しません。本家はこれら3条件でも結果と完了マーカーを出力しました。4対照条件に加え、末尾カンマを文字データとして扱う命令STRLENの条件は双方の結果が一致します。表示している状態は各原票に定義された値の範囲です。本家は観測を終えた後に所有プロセスを終了しました。

# Historical ARGBOUND246 launch conditions and comparison

[Case records](index.json)

The original receipts pin the same ERB and configuration for two Native runs and public PyEmuera 3.0.0. With trailing commas on COPYCHARA, ABS and MAX, the public CLI stopped on line 9 before emitting the selected state. Native emitted the result and completion marker. The four controls and the STRLEN instruction case, where the comma is part of raw text, match on the recorded state. The Native processes were closed after observation. The cited evidence covers only the selected fixture and state in each case.


照合コマンド / Verify archived evidence

~~~sh
python -I -B evidence/argbound246-original-launches/check_stored.py SURVEY.zip
~~~
