# SAVEVARの引数検査10件

[ケース別記録](index.json)

各ケースのERB・ヘッダー・設定を凍結原票と照合しました。保存された本家の履歴、公開PyEmuera 3.0.0の生出力、新候補cb96d06fの再実行出力を収録します。10件とも本家と新候補で、停止前のマーカーと3行目の診断本文が一致しました。エラーで停止する条件なので、保存先の作成や書き込みはこの比較の対象外です。公開3.0.0時点の判定はそのまま保存しています。

# Ten SAVEVAR argument-check cases

[Case records](index.json)

The fixture, header and configuration were checked against the frozen inputs. The case entries link the saved Native history, public PyEmuera 3.0.0 streams and a replay with cb96d06f. In all ten cases the marker before the stop and the diagnostic body at line 3 agree between Native and cb96d06f. File creation and writes are outside these stop conditions. The historical verdict is preserved.

~~~sh
python -I -B evidence/savevar-parser-final-replay/check_savevar.py SURVEY.zip
~~~

