# 保全入力から公開版を再実行する

MATHINVOKE、METHODNUMORDER、SPRITEABSENTの23ケースが対象です。14ケースは2つの共有実行に含まれ、残る9ケースは個別に実行されました。[英語の手順](README.md)

[索引](index.json)から本家の保存出力、観測範囲、実行票、入力と出力を参照できます。過去の公開版の実行票には入力ハッシュがありません。本家側の実行記録に紐付くERBと設定で、公開PyEmuera 3.0.0を改めて実行し、保存版の標準出力・標準エラー・終了コードを再現しました。

調査ZIPの展開先のルートで実行します。Python 3.10以上が必要です。

```text
python -B evidence/archived-launch-inputs-readback/verify.py
```

公開版を再実行する場合はWindowsで同じコマンドに `--pyz` を指定します。`--case` を省くと全11バッチを実行します。[公開PyEmuera 3.0.0の配布先](https://github.com/Meistertech-JP/PyEmuera/releases/tag/v3.0.0)

```text
python -B evidence/archived-launch-inputs-readback/verify.py --pyz path/to/PyEmuera-3.0.0.pyz --case METHODNUMORDER_ABS
```

本家の実行は保存原票で確認します。この手順で新たに起動するエンジンは公開PyEmuera 3.0.0です。
