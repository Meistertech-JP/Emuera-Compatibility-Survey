# 数値文字列と可変引数の保存観測・再実行

[English](README.md)

元の設定とERB・ERHを使い、数値文字列17ケースと可変引数の正常系12ケースを確認します。数値文字列では変換結果・RESULT・RESULTS・補助関数の呼び出し順を、可変引数では呼び出し順・途中の状態・結果を比較します。

展開した調査パッケージのルートで実行します。

```text
python -B tools/verify_numeric_variadic.py
python -B tools/verify_numeric_variadic.py --pyz <PyEmuera-3.0.0.pyz>
```

前者は保存済みの本家・PyEmuera出力を照合します。後者は公開PyEmuera 3.0.0のSHA-256を検査し、同じ入力を2つの独立した作業フォルダーで実行して、公開版の保存観測と比較します。[再実行結果](index.json)には、本家の保存観測、公開版の保存観測と再実行、開発版の再実行を個別に収録しています。

本家GUIの起動と可変引数の異常系は、この手順の範囲外です。
