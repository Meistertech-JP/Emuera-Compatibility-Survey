# GETCHARA の正常系

SPキャラ互換をオフ・オンにした本家の正常系2件を収録しています。[入出力索引](index.json)からERB、CSV、設定、本家とPyEmuera 3.0.0の履歴を参照できます。当時の比較判定はこれらの履歴に基づきます。

指定のPyEmueraのpyzを用意し、調査リポジトリのルートで実行してください。

```text
python -X utf8 evidence/chara-lookup-normal-session-readback/replay.py --release /path/to/PyEmuera-3.0.0.pyz --candidate /path/to/PyEmuera-3.1.0.dev1.pyz
```

3.0.0の実行は保存済みの3.0.0の履歴と、開発候補の実行は保存済みの本家の履歴と照合します。本家の原観測はGUI上の実行で得たものです。
