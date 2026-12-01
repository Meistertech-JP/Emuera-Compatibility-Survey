# 描画系38要件の保存観測

18件の本家ケース・76条件の戻り値と後続マーカーを、各入力の命令行に結び付けています。公開PyEmuera 3.0.0の対応状況は、対象自体を呼ぶ別の固定入力と、該当行の診断で確認しました。背景関連の条件には、RESULTSの番兵・動的引数の副作用・画面描画の観測はありません。

[条件別観測と証拠のSHA-256](observations.json)

展開先のルートで次のコマンドを実行すると、同梱ログと入力を読み直して掲載内容を照合できます。WindowsのGUI起動は不要です。

~~~text
python -I -B evidence/graphics-typed-results/verify.py SURVEY_ZIP --verify-published
~~~

## 追加44要件

[追加の条件別観測](remaining-observations.json)に、42要件の本家結果・継続と公開3.0.0の対象行の拒否を収録しました。欠損スプライトの入力から確認できる範囲は欠損条件に限ります。MOUSEXとMOUSEYは、取得した座標を試行ごとに収録しています。

SPRITECREATEDの式・命令2要件は、リソースなしでの0と継続、リソース宣言ありでの本家の1と公開3.0.0のE_UNSUPPORTEDを別ケースとして収録しました。

~~~text
python -I -B evidence/graphics-typed-results/verify.py SURVEY_ZIP --verify-remaining
~~~
