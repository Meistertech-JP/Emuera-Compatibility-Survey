# 保存比較486件と優先差異182件 / 486 saved comparisons and 182 priority differences

[ケース別索引 / Case index](index.json)

優先差異182件は保存比較486件に含まれます。各行には利用可能な両エンジンの保存出力への参照、利用可能な入力、保存観測への参照を掲載しています。優先差異については、観測範囲を限定した比較票と関連記録への参照も掲載しています。保存出力には、同じケースの複数実行や、共有実行からケースに対応付けた出力が含まれます。

確認できる範囲は、各参照先に残された観測です。索引の入力分類には、ケースとの対応が確認された入力、共有入力、原バイトの一致だけを確認した入力が含まれます。後続実行の比較は元の判定と併記しています。

The 182 priority differences are part of the 486 saved comparisons. Each entry links available output references for both engines, available inputs, and archived observations. Priority entries also link scoped comparison records and related evidence. Case-associated output can include multiple runs or observations assigned to a case from a shared run.

The references establish the scope of the saved observations. Input classifications distinguish case-associated inputs, shared inputs, and files verified only by byte equality. The historical verdict is retained alongside any later comparisons.

```sh
python -I -B evidence/saved-comparisons-486/check_stored.py
```

ケースに紐付く生出力は両側 392 件、片側 21 件、両側とも未紐付け 73 件です。SHA一致だけの参照はこの件数に含めません。

Case-attributed raw output is linked on both sides for 392 cases, on one side for 21, and on neither side for 73. This count excludes references matched by SHA-256 alone.

[回収した原ログ12ファイル / 12 recovered output files](recovered-output/index.json)。凍結目録で確認した出力と32か所の抜粋の対応を収録する。

The browser shows the case-linked GUI crops for `CHARAFLAG01` and `CHARASPFLAG01`. Their historical verdicts and the frozen source records are preserved.
