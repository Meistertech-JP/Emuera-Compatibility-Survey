# 構文・補助試験の本家観測

[English](README.md)

Emuera 1.824+v24で、同じ入力条件の本家原票が未収録だった構文96件・補助53モードを実行しました。UTF-16ファイルは本家の出力原本です。索引からケースID、入力条件を示すキー、起動記録、原票のSHA-256を確認できます。

Windowsの隔離デスクトップで、登録済みのfixtureと設定を使いました。ランチャーは入力を送らず、観測時間の経過後に自分が起動したプロセスを終了しました。自然終了や出力されていない状態は未確認です。保存された出力行と実行時の停止位置を照合します。診断理由と警告は、索引に記載した行番号から原文を確認できます。

再観測はSurveyのルートで実行します。本家の実行体とケースIDは対象に合わせて指定してください。補助モードの場合は `syntax` を `supplemental` に置き換えます。

```console
python -B tools/replay_survey.py syntax --mode native --native ../Emuera1824+v24.exe --lock-dir ../locks --case GFR_Y_ORDER_TRACE --output ../native-readback --timeout 4
```

[構文の索引](syntax/index.json)・[補助試験の索引](supplemental/index.json)
