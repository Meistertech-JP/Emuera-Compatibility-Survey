# Offline reproduction / オフラインでの再検証

From the repository root, regenerate the case views and verify the retained inputs and observations.
リポジトリ直下で次を実行すると、ケース別の閲覧ページを再生成し、入力と保存観測を照合できます。

```sh
python -B evidence/priority-savevar-corrupt-readback-20261124/build.py
python -I -B evidence/priority-savevar-corrupt-readback-20261124/validate.py
python -I -B evidence/priority-savevar-corrupt-readback-20261124/test_caseviews.py
```

The package manifest lists every file except itself. Each case can be opened from the [priority index](../priority-182-readback-20261120/index.html).
パッケージのmanifestにはmanifest自身を除く全ファイルを収録しています。[優先182件の索引](../priority-182-readback-20261120/index.html)から個別のケースを開けます。
