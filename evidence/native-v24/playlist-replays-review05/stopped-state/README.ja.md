# 診断停止時の変数比較

[English](README.md)

GETCONFIG・GETCONFIGSの8件ではRESULTとRESULTS、STRJOINの4件ではこれらに加えてローカル配列JJの4要素を照合します。引数を評価した順序、診断の位置と理由も比較対象です。[本家の参照元と入力のSHA-256](source.json)

本家の期待値は、デバッガーで読み取った値を保存した調査台帳に基づきます。参照元には、保存台帳と元の読み取り原票の公開可用性を記載しています。本家の自然終了は未観測です。

PyEmuera用アダプターは通常のCLIを起動し、対象の例外が発生した時点で指定された値を読み取ります。ERB、設定、入力を変更せず、例外は通常どおりCLIへ伝わります。両OSの比較票と出力原票は [主シナリオ集計](../main.json) から参照できます。個別のケースを再確認するには、Surveyのルートから次を実行します。

```console
python -B -X utf8 tools/replay_survey.py main --engine ../PyEmuera.pyz --case STRJOIN_METHOD_STOP_STRJOIN_NEGATIVE_COUNT_20261116 --output ../strjoin-stop
```
