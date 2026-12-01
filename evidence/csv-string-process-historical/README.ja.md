# 文字列CSVの原プロセス出力

[English](README.md)

PyEmuera 3.0.0の原stdoutとstderrを、ケースごとにCP932で収録しています。保存されたOUTPUTLOGは命令実行中のスナップショットで、停止前の後続マーカーを含まない場合があります。プロセス出力で、CSVアクセス時の補助関数の呼び出し順序、結果値、停止行または完了マーカーまで追跡できます。

実際の入力と本家の原ログは[既存のケース索引](../csv-string-historical/index.json)にあります。[この索引](index.json)には、比較対象のマーカーと原バイトのSHA-256を記録しています。異常停止後の内部状態と本家の自然終了は観測範囲外です。

候補のルートから次のコマンドを実行すると、収録済みの原ログを照合できます。

```text
python -I -B evidence/csv-string-process-historical/verify.py
```
