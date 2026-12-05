# 補助24モードの本家ログ

Emuera 1.824+v24の同じexeと既存fixtureを使い、前処理・マクロ・デバッグの24モードを隔離デスクトップで実行しました。解析23モードは `Analysis.log`、通常デバッグ1モードは `emuera.log` を採取しました。プロセスの終了はこの比較の範囲外です。

[原票のSHA-256・起動条件](native-inputs.jsonl) と [比較用ログZIP](observations.zip) は同じケースIDで照合できます。比較用ログは本家のUTF-16をUTF-8に変換し、解析時の読み込みと警告のファイルパスをfixtureからの相対パスに揃えています。保存した行末と本文は維持し、比較器がCRLFをLFへ変換します。

修正版のPyEmueraはWindowsとAlpine Linuxの両方で24モードの保存ログに一致しました。このうち8モードは初期のreview-05候補で本家と異なる診断を返していました。補助83モード全体では本家との観測範囲一致24、未確認59です。両OSの集計、エンジンとソースのSHA-256、修正前のログ、未確認の条件は [実行記録](replays.json) にあります。

Windowsで本家を再観測する場合は、Surveyを展開した先で本家exeと検証専用フォルダーを指定します。

```console
python -B tools/replay_survey.py supplemental --mode native --native ../Emuera1824+v24.exe --lock-dir ../locks --case SUP_MACRO_SINGLE_IDENTIFIER_ANALYSIS_20261115 --output ../native-analysis
```
