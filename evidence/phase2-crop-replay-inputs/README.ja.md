# フェーズ2のCLI再実行

[English](README.md)

本家の出力クロップが保存されている12ケースについて、Windowsで公開版PyEmuera 3.0.0の結果を再実行できます。実行体・fixture・入力・保存出力のSHA-256を照合し、標準出力の原バイト、標準エラーのSHA-256、終了コードを比較します。

リポジトリの直下で実行します。

```powershell
python -B harness/replay_phase2_crops.py --pyz <公開版PyEmuera-3.0.0.pyzのパス>
```

`--case CHARASTATE01` を付けると1件に絞れます。本家の結果は保存した[出力クロップ](../phase2-crop-comparisons/index.json)を参照してください。この再実行で起動するのはPyEmueraです。
