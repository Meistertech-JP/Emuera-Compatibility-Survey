# 配列・文字列検索の保存観測

式形式と命令形式を分け、8要件・52条件を記録しています。[比較結果と入力](observations.json)から、呼出し行、保存出力、使用したPyEmueraのSHA-256を確認できます。本家のログは共有実行で採取されたため、各条件の後に同じ実行内で出た `DONE` を表示しています。

展開したルートで次を実行すると、ZIP内の入力・保存出力と要件カードの値を照合できます。

~~~text
python -I -B evidence/search-range-requirements/verify.py SURVEY_ZIP
~~~

[English](README.md)
