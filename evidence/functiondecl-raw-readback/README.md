# 関数宣言12件の保存ログと診断

[ケース別記録](index.json)

本家の保存履歴、公開3.0.0の保存出力と同じ生出力、および先行開発版806a53a8の生出力を収録しました。本家の起動票については、原票のSHA-256と照合に使った項目を記録しています。10件では、本家2走と先行実行の出力履歴が原バイト一致します。関数内でOUTPUTLOGを使う2件は、停止前の出力・11行目・診断本文が一致しています。互換設定と厳格設定は別に記録し、厳格設定で起きた停止の履歴も確認できます。過去の公開3.0.0の起動引数は記録されていません。本家は観測後の所有プロセス終了までが記録されています。

# Archived histories and diagnostics for 12 function-declaration cases

[Case records](index.json)

Each case links the saved Native history and raw CLI streams for public 3.0.0 and the earlier development replay 806a53a8. The index records the SHA-256 and selected fields of each Native launch receipt. The original launch files are held in the source archive. Ten cases have byte-identical exported histories for both Native repeats and the replay. Two OUTPUTLOG-in-function cases agree on output prior to the stop and the diagnostic text at line 11. Strict-configuration Native results remain distinct from compatibility-configuration runs. The original public 3.0.0 arguments were unrecorded. Native runs were closed after observation.

~~~sh
python -I -B evidence/functiondecl-raw-readback/check_functiondecl.py SURVEY.zip
~~~

