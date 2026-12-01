# 本家の背景操作における結果変数

[English](README.md) · [実行記録と要件ID](index.json)

背景操作8種を式形式・命令形式で本家Emueraの各2走で確認しました。観測用ERBは元の操作順、引数、リソースの準備を保ちます。各操作直前に `RESULT` を701、`RESULTS` を操作固有の番兵文字列に設定し、元の結果行の後に文字列も出力します。式形式は値1を返し、`RESULT` を701に保持しました。命令形式では `RESULT` が1になりました。両形式とも番兵文字列を保持しました。

公開PyEmuera 3.0.0側の診断は、対象を直接呼び出す別の固定入力から取得したものです。本家の観測範囲は結果変数と `DONE236` までの継続です。その後はハーネスでプロセスを終了しました。描画、入力操作、自然終了はこの観測の対象外です。

保存証拠の検証はリポジトリ直下で実行します。

```text
python -I -B evidence/uiquery236-native-lifecycle/result-guards/check.py
```

本家で追試する場合は[同梱原本](../../../vendor/emuera/Emuera1824-v24-with-notices.zip)の実行体をSHA-256で照合し、新規ディレクトリに索引の `emuera.config`、空の `csv`、観測用ERBを `ERB/SEARCHBOUND01.ERB` として配置します。[隔離実行手順](../../../harness/README.ja.md)に従い、保存された `emuera.log` を索引の行と照合してください。公開3.0.0側に使った入力は[従来の型別比較資料](../../graphics-typed-results/README.ja.md)を参照してください。
