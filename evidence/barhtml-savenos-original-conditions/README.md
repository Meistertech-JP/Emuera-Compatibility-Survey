# BAR／HTMLとSAVENOSの起動条件

[ケース別記録](index.json)

BAR／HTML 14件とSAVENOS 1件について、当時の起動票から、各条件で本家2走と公開版3.0.0のERB・設定が同じだったことを確認しました。当時の公開版の標準出力・標準エラーのSHA-256は、同梱する後続実行の生ストリームと一致します。本家の保存履歴と比較マーカー、入力、起動票から抽出した項目をケース画面から開けます。SAVENOSでは、設定した表示スロット数37が指定先のD:2に入り、添字式が1回評価され、D:3・RESULT・RESULTSが保持されたことを比較します。本家の終了は観測後のプロセス終了までを記録しています。

# Original launch conditions for BAR, HTML and SAVENOS

[Case records](index.json)

For 14 BAR or HTML cases and one SAVENOS case, the archived launch records report identical ERB and configuration bytes for both Native runs and the public 3.0.0 invocation. The recorded hashes of the original public stdout and stderr match the bundled raw streams from the later replay. Each case links its Native history, inputs and selected launch metadata. The SAVENOS case checks that the configured display-slot count of 37 reaches D:2, the index expression runs once, and D:3, RESULT and RESULTS retain their original values. The Native process was closed after observation.

~~~sh
python -I -B evidence/barhtml-savenos-original-conditions/check_barhtml_savenos.py SURVEY.zip
~~~
