# 演算子と複合代入の保存観測を照合する

[English](README.md)

後続のOPCONT268の33ケースと複合代入10ケースについて、共有のERB・ERH・設定と、当時の本家および公開PyEmueraのログを確認できます。値、補助関数の呼び出し順、対象外の格納位置の保持、完了マーカーは、元の比較条件に従って読み取ります。

展開したパッケージのルートで実行します。

```text
python -B tools/verify_operator_batches.py
python -B tools/verify_operator_batches.py --pyz <PyEmuera-3.0.0.pyz>
```

最初のコマンドは保存証拠をオフライン照合します。2番目はWindows上の元の起動オプションで公開3.0.0を再実行し、記録済みの標準出力・標準エラーのSHA-256と終了コードを照合します。元の環境と出力エンコーディングが異なると、原バイト比較は失敗します。

OPCONT262・OPISOLATED263の初期試行は当時の判定を維持しています。後続試行との関係は、[観測方法を修正した後続試行の索引](../../results/related-case-observations.json)で確認できます。今回の保存ログ照合では本家GUIを再起動しません。
