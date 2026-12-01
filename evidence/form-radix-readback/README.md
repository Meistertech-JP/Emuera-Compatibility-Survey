# 動的呼出しと基数エラーの実測 / Dynamic-call and invalid-radix readback

同梱の比較、ERB、ログを照合できます。展開した調査ZIPのルートから次を実行してください。

    python -I -B evidence/form-radix-readback/verify.py

動的呼出しでは、元のERBをPyEmueraで起動し、本家では同梱の計測用ERBで実行後のログを取得します。CALLFORM02には停止時の原ログがあります。基数エラーのケースでは、全エンジンで計測用ERBを使います。使った設定とエンジンのSHA-256は該当ケースの比較票で確認できます。

Run the command above from the extracted survey root to check the saved comparisons, fixtures and logs. For a live dynamic-call replay, run the original ERB in PyEmuera and the logging ERB in Native Emuera. CALLFORM02 has an archived Native error log. For invalid-radix replays, use the instrumented fixture in all engines. The comparison entries identify the configuration and engine hashes.
